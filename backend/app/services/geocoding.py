"""Turn whatever the user typed into a single point on the earth.

Four accepted inputs, in resolution order:
  1. "13.0827, 80.2707"            -> coordinates
  2. a Google Maps link             -> coordinates parsed from the URL
  3. a map click (sent as lat,lng)  -> coordinates
  4. free text                      -> Nominatim forward geocoding
Coordinates always reverse-geocode afterwards so the report can name the place,
but a failed reverse lookup never blocks the analysis.
"""

from __future__ import annotations

import logging
import re
from urllib.parse import parse_qs, unquote, urlparse

from app.clients.http import request_json
from app.core.config import get_settings
from app.core.errors import InvalidQuery, LocationNotFound, UpstreamUnavailable
from app.core.schemas import Coordinates, Location

logger = logging.getLogger(__name__)

_COORD_RE = re.compile(
    r"^\s*(-?\d{1,3}(?:\.\d+)?)\s*[,;\s]\s*(-?\d{1,3}(?:\.\d+)?)\s*$"
)
_AT_RE = re.compile(r"@(-?\d{1,3}\.\d+),(-?\d{1,3}\.\d+)")
_BANG_RE = re.compile(r"!3d(-?\d{1,3}\.\d+)!4d(-?\d{1,3}\.\d+)")
_QUERY_RE = re.compile(r"(-?\d{1,3}\.\d+),\s*(-?\d{1,3}\.\d+)")


def _valid(lat: float, lng: float) -> bool:
    return -90 <= lat <= 90 and -180 <= lng <= 180


def parse_coordinates(text: str) -> Coordinates | None:
    match = _COORD_RE.match(text)
    if not match:
        return None
    lat, lng = float(match.group(1)), float(match.group(2))
    return Coordinates(lat=lat, lng=lng) if _valid(lat, lng) else None


def parse_google_maps_url(text: str) -> Coordinates | None:
    """Handle the link shapes Maps actually produces.

    Short links (maps.app.goo.gl) are not resolvable without a network hop, so
    the caller is told to open the link and paste the expanded URL instead.
    """
    if "google." not in text and "goo.gl" not in text:
        return None

    parsed = urlparse(text if "//" in text else f"https://{text}")
    decoded = unquote(text)

    for pattern in (_BANG_RE, _AT_RE):
        match = pattern.search(decoded)
        if match:
            lat, lng = float(match.group(1)), float(match.group(2))
            if _valid(lat, lng):
                return Coordinates(lat=lat, lng=lng)

    params = parse_qs(parsed.query)
    for field in ("q", "query", "ll", "center", "destination"):
        for value in params.get(field, []):
            match = _QUERY_RE.search(unquote(value))
            if match:
                lat, lng = float(match.group(1)), float(match.group(2))
                if _valid(lat, lng):
                    return Coordinates(lat=lat, lng=lng)

    if "goo.gl" in parsed.netloc or "maps.app" in parsed.netloc:
        raise InvalidQuery(
            "Shortened Google Maps links do not carry coordinates.",
            hint="Open the link in Maps, then paste the full URL from the address bar.",
        )
    return None


def _label_from_address(address: dict[str, str]) -> str:
    ordered = [
        address.get("road") or address.get("neighbourhood") or address.get("suburb"),
        address.get("suburb") if address.get("road") else None,
        address.get("city") or address.get("town") or address.get("village")
        or address.get("county"),
        address.get("state"),
    ]
    parts = [p for p in ordered if p]
    seen: list[str] = []
    for part in parts:
        if part not in seen:
            seen.append(part)
    return ", ".join(seen[:3]) if seen else "Selected location"


async def reverse_geocode(coords: Coordinates) -> dict[str, str]:
    settings = get_settings()
    try:
        payload = await request_json(
            "GET",
            f"{settings.nominatim_url}/reverse",
            params={
                "lat": f"{coords.lat:.6f}",
                "lon": f"{coords.lng:.6f}",
                "format": "jsonv2",
                "zoom": "18",
                "addressdetails": "1",
            },
            provider="Nominatim reverse geocoder",
            attempts=2,
        )
    except UpstreamUnavailable:
        logger.info("Reverse geocoding unavailable; continuing with coordinates only")
        return {}
    return payload if isinstance(payload, dict) else {}


async def forward_geocode(query: str) -> Location:
    settings = get_settings()
    payload = await request_json(
        "GET",
        f"{settings.nominatim_url}/search",
        params={
            "q": query,
            "format": "jsonv2",
            "limit": "5",
            "addressdetails": "1",
        },
        provider="Nominatim geocoder",
    )
    if not payload:
        raise LocationNotFound(f"No place matched “{query}”.")

    best = payload[0]
    address = best.get("address", {}) or {}
    importance = float(best.get("importance") or 0.4)
    return Location(
        coordinates=Coordinates(lat=float(best["lat"]), lng=float(best["lon"])),
        label=_label_from_address(address) or best.get("name") or query,
        address=best.get("display_name"),
        locality=address.get("city") or address.get("town") or address.get("village"),
        region=address.get("state"),
        country=address.get("country"),
        postcode=address.get("postcode"),
        source="geocoder",
        match_confidence=round(min(1.0, 0.45 + importance), 2),
    )


async def resolve_location(query: str, label: str | None = None) -> Location:
    query = query.strip()
    if not query:
        raise InvalidQuery("Enter an address, coordinates, or a Google Maps link.")

    coords = parse_coordinates(query)
    source: str = "coordinates"
    if coords is None:
        coords = parse_google_maps_url(query)
        source = "google_maps_url"

    if coords is None:
        location = await forward_geocode(query)
        return location.model_copy(update={"label": label or location.label})

    address = await reverse_geocode(coords)
    detail = address.get("address", {}) if isinstance(address, dict) else {}
    return Location(
        coordinates=coords,
        label=label
        or _label_from_address(detail)
        or f"{coords.lat:.4f}, {coords.lng:.4f}",
        address=address.get("display_name"),
        locality=detail.get("city") or detail.get("town") or detail.get("village"),
        region=detail.get("state"),
        country=detail.get("country"),
        postcode=detail.get("postcode"),
        source="google_maps_url" if source == "google_maps_url" else "coordinates",
        match_confidence=1.0,
    )
