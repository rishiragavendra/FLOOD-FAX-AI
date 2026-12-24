"""Hydrological context and built environment from OpenStreetMap.

Two Overpass queries run per analysis:
  * hydrology within `hydrology_radius_meters` — rivers, streams, canals,
    stormwater drains, lakes, reservoirs, wetlands;
  * the built environment within 500 m — buildings, roads, green space,
    the nearest hospital.

The built-environment query stands in for a land-cover raster: building
footprint plus road surface over the sampled disc gives an imperviousness
proxy, which is the variable that actually drives urban pluvial flooding.
"""

from __future__ import annotations

import asyncio
import logging

from app.clients.http import request_json
from app.core.config import get_settings
from app.core.errors import UpstreamUnavailable
from app.core.geo import haversine_m, polygon_area_m2
from app.core.schemas import (
    Availability,
    BuiltEnvironmentProfile,
    Coordinates,
    HydrologyProfile,
    SourceRecord,
    WaterFeature,
    utcnow,
)

logger = logging.getLogger(__name__)

BUILT_RADIUS_M = 500

WATERWAY_KINDS = {
    "river": "river",
    "stream": "stream",
    "canal": "canal",
    "drain": "stormwater drain",
    "ditch": "drainage ditch",
}


def _geometry(element: dict) -> list[tuple[float, float]]:
    if "geometry" in element:
        return [(p["lat"], p["lon"]) for p in element["geometry"]]
    if "center" in element:
        return [(element["center"]["lat"], element["center"]["lon"])]
    if "lat" in element:
        return [(element["lat"], element["lon"])]
    return []


def _distance_to(element: dict, coords: Coordinates) -> float | None:
    nearest = _nearest_point(element, coords)
    return nearest[0] if nearest else None


def _nearest_point(
    element: dict, coords: Coordinates
) -> tuple[float, float, float] | None:
    """Return (distance_m, lat, lng) for the closest vertex of an element."""
    geometry = _geometry(element)
    if not geometry:
        return None
    lat, lng = min(
        geometry, key=lambda p: haversine_m(coords.lat, coords.lng, p[0], p[1])
    )
    return haversine_m(coords.lat, coords.lng, lat, lng), lat, lng


def _classify(tags: dict[str, str]) -> str | None:
    waterway = tags.get("waterway")
    if waterway in WATERWAY_KINDS:
        return WATERWAY_KINDS[waterway]
    if tags.get("natural") == "water":
        return tags.get("water") or "waterbody"
    if tags.get("natural") == "wetland":
        return "wetland"
    if tags.get("landuse") in {"reservoir", "basin"}:
        return "reservoir"
    return None


_overpass_turn = asyncio.Semaphore(1)


async def _overpass(query: str, provider: str) -> dict:
    # The public servers allow very few requests at once, so queries take turns, and
    # a second server is tried when the first is busy.
    settings = get_settings()
    urls = [settings.overpass_url, settings.overpass_mirror_url]
    async with _overpass_turn:
        for i, url in enumerate(urls):
            try:
                return await request_json(
                    "POST",
                    url,
                    data=f"data={query}",
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                    provider=provider,
                    attempts=2,
                )
            except UpstreamUnavailable:
                if i == len(urls) - 1:
                    raise


async def analyse_hydrology(
    coords: Coordinates,
) -> tuple[HydrologyProfile, SourceRecord]:
    settings = get_settings()
    radius = settings.hydrology_radius_meters
    around = f"(around:{radius},{coords.lat:.6f},{coords.lng:.6f})"
    query = f"""
[out:json][timeout:60];
(
  way["waterway"~"^(river|stream|canal|drain|ditch)$"]{around};
  way["natural"="water"]{around};
  relation["natural"="water"]{around};
  way["natural"="wetland"]{around};
  way["landuse"~"^(reservoir|basin)$"]{around};
);
out geom 400;
""".strip()

    source = SourceRecord(
        key="osm_hydrology",
        name="Surface water network",
        provider="OpenStreetMap (Overpass API)",
        availability=Availability.OK,
        detail="",
        licence="ODbL 1.0",
        url="https://www.openstreetmap.org/copyright",
        retrieved_at=utcnow(),
    )

    try:
        payload = await _overpass(query, "Overpass hydrology")
    except UpstreamUnavailable as exc:
        detail = "Surface water network unavailable; proximity signals excluded."
        source.availability = Availability.UNAVAILABLE
        source.detail = str(exc)
        return HydrologyProfile(availability=Availability.UNAVAILABLE, detail=detail), source

    features: list[WaterFeature] = []
    for element in payload.get("elements", []):
        tags = element.get("tags", {}) or {}
        kind = _classify(tags)
        nearest = _nearest_point(element, coords)
        if kind is None or nearest is None:
            continue
        distance, lat, lng = nearest
        features.append(
            WaterFeature(
                name=tags.get("name"),
                kind=kind,
                distance_m=round(distance, 1),
                osm_id=f"{element.get('type')}/{element.get('id')}",
                lat=round(lat, 6),
                lng=round(lng, 6),
            )
        )

    features.sort(key=lambda f: f.distance_m)

    def nearest(kinds: set[str]) -> float | None:
        return next((f.distance_m for f in features if f.kind in kinds), None)

    rivers = {"river", "stream", "canal"}
    bodies = {"waterbody", "lake", "pond", "reservoir", "lagoon", "oxbow"}
    profile = HydrologyProfile(
        availability=Availability.OK if features else Availability.PARTIAL,
        detail=(
            f"{len(features)} mapped water features within {radius} m."
            if features
            else f"No water features are mapped within {radius} m. Absence in "
            "OpenStreetMap is not proof of absence on the ground."
        ),
        features=features[:40],
        nearest_river_m=nearest(rivers),
        nearest_waterbody_m=nearest(bodies),
        nearest_wetland_m=nearest({"wetland"}),
        nearest_drain_m=nearest({"stormwater drain", "drainage ditch"}),
        stormwater_drain_count=sum(
            1 for f in features if f.kind in {"stormwater drain", "drainage ditch"}
        ),
        river_count=sum(1 for f in features if f.kind in rivers),
        waterbody_count=sum(1 for f in features if f.kind in bodies),
    )
    source.detail = profile.detail
    return profile, source


async def analyse_built_environment(
    coords: Coordinates,
) -> tuple[BuiltEnvironmentProfile, SourceRecord]:
    around = f"(around:{BUILT_RADIUS_M},{coords.lat:.6f},{coords.lng:.6f})"
    query = f"""
[out:json][timeout:60];
(
  way["building"]{around};
  way["highway"~"^(motorway|trunk|primary|secondary|tertiary|residential|unclassified|service)$"]{around};
  way["leisure"~"^(park|garden|nature_reserve)$"]{around};
  way["landuse"~"^(forest|grass|meadow|recreation_ground)$"]{around};
  node["amenity"="hospital"]{around};
  way["amenity"="hospital"]{around};
);
out geom 3000;
""".strip()

    source = SourceRecord(
        key="osm_built",
        name="Built environment and access roads",
        provider="OpenStreetMap (Overpass API)",
        availability=Availability.OK,
        detail="",
        licence="ODbL 1.0",
        url="https://www.openstreetmap.org/copyright",
        retrieved_at=utcnow(),
    )

    try:
        payload = await _overpass(query, "Overpass built environment")
    except UpstreamUnavailable as exc:
        detail = "Built-environment data unavailable; imperviousness excluded."
        source.availability = Availability.UNAVAILABLE
        source.detail = str(exc)
        return (
            BuiltEnvironmentProfile(availability=Availability.UNAVAILABLE, detail=detail),
            source,
        )

    buildings = 0
    building_area = 0.0
    road_length = 0.0
    green_area = 0.0
    primary_road_distance: float | None = None
    hospital_distance: float | None = None

    for element in payload.get("elements", []):
        tags = element.get("tags", {}) or {}
        geometry = _geometry(element)
        if tags.get("building"):
            buildings += 1
            building_area += polygon_area_m2(geometry)
        elif tags.get("highway"):
            for a, b in zip(geometry, geometry[1:]):
                road_length += haversine_m(a[0], a[1], b[0], b[1])
            if tags["highway"] in {"motorway", "trunk", "primary", "secondary"}:
                distance = _distance_to(element, coords)
                if distance is not None:
                    primary_road_distance = (
                        distance
                        if primary_road_distance is None
                        else min(primary_road_distance, distance)
                    )
        elif tags.get("amenity") == "hospital":
            distance = _distance_to(element, coords)
            if distance is not None:
                hospital_distance = (
                    distance if hospital_distance is None else min(hospital_distance, distance)
                )
        elif tags.get("leisure") or tags.get("landuse"):
            green_area += polygon_area_m2(geometry)

    disc_area = 3.14159 * BUILT_RADIUS_M**2
    # Roads are counted at an assumed 7 m average carriageway width.
    impervious = min(1.0, (building_area + road_length * 7.0) / disc_area)

    profile = BuiltEnvironmentProfile(
        availability=Availability.OK,
        detail=(
            f"{buildings} buildings and {road_length / 1000:.1f} km of road mapped "
            f"within {BUILT_RADIUS_M} m."
        ),
        building_count=buildings,
        building_footprint_m2=round(building_area),
        impervious_fraction=round(impervious, 3),
        road_length_m=round(road_length),
        primary_road_distance_m=round(primary_road_distance, 1)
        if primary_road_distance
        else None,
        green_area_m2=round(green_area),
        hospital_distance_m=round(hospital_distance, 1) if hospital_distance else None,
    )
    source.detail = profile.detail
    return profile, source
