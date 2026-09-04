"""Seasonal surface-water history from Sentinel-2, via Google Earth Engine.

For each year in the window we take every Sentinel-2 L2A scene with low cloud
cover, compute MNDWI (green vs SWIR — the standard open-water index), and
measure the share of clear observations in which the parcel neighbourhood was
classified as water. Recurring wet years are the strongest available evidence
that a place actually floods, as opposed to merely looking like it should.

Earth Engine needs a service account, so this module is optional. When it is
not configured the analysis says so plainly rather than inventing a timeline.
"""

from __future__ import annotations

import asyncio
import functools
import json
import logging
import os
from datetime import date

from app.core.config import get_settings
from app.core.schemas import (
    Availability,
    Coordinates,
    SatelliteObservation,
    SatelliteProfile,
    SourceRecord,
    utcnow,
)

logger = logging.getLogger(__name__)

BUFFER_M = 300
YEARS = 8
MNDWI_THRESHOLD = 0.0  # positive MNDWI is the conventional open-water cut
CLOUD_LIMIT = 35

_initialised = False


def _unavailable(detail: str) -> tuple[SatelliteProfile, SourceRecord]:
    return (
        SatelliteProfile(availability=Availability.UNAVAILABLE, detail=detail),
        SourceRecord(
            key="sentinel",
            name="Sentinel-2 surface water history",
            provider="Copernicus / Google Earth Engine",
            availability=Availability.UNAVAILABLE,
            detail=detail,
            licence="Copernicus Sentinel data — free, attribution required",
            url="https://developers.google.com/earth-engine/datasets/catalog/COPERNICUS_S2_SR_HARMONIZED",
            retrieved_at=utcnow(),
        ),
    )


def _initialise() -> None:
    global _initialised
    if _initialised:
        return
    import ee  # imported lazily; only required when the integration is enabled

    settings = get_settings()
    key = settings.gee_private_key_json or ""
    if os.path.isfile(key):
        with open(key, "r", encoding="utf-8") as handle:
            key = handle.read()
    json.loads(key)  # fail fast on malformed credentials
    credentials = ee.ServiceAccountCredentials(settings.gee_service_account, key_data=key)
    ee.Initialize(credentials, project=settings.gee_project)
    _initialised = True


def _run_earth_engine(lat: float, lng: float) -> list[dict[str, float]]:
    import ee

    _initialise()
    point = ee.Geometry.Point([lng, lat])
    region = point.buffer(BUFFER_M)
    last_year = date.today().year - 1
    results: list[dict[str, float]] = []

    for year in range(last_year - YEARS + 1, last_year + 1):
        collection = (
            ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
            .filterBounds(region)
            .filterDate(f"{year}-01-01", f"{year}-12-31")
            .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", CLOUD_LIMIT))
        )
        count = collection.size().getInfo()
        if not count:
            continue

        def water_mask(image):
            mndwi = image.normalizedDifference(["B3", "B11"]).rename("mndwi")
            return mndwi.gt(MNDWI_THRESHOLD).rename("water")

        water = collection.map(water_mask)
        frequency = water.mean()  # per-pixel share of scenes classified as water
        stats = frequency.reduceRegion(
            reducer=ee.Reducer.mean().combine(ee.Reducer.max(), sharedInputs=True),
            geometry=region,
            scale=10,
            maxPixels=1e8,
            bestEffort=True,
        ).getInfo()
        mean_frequency = stats.get("water_mean")
        max_frequency = stats.get("water_max")
        if mean_frequency is None:
            continue
        area_ha = (3.14159 * BUFFER_M**2 / 10_000) * float(max_frequency or 0)
        results.append(
            {
                "year": year,
                "water_frequency": round(float(mean_frequency), 4),
                "observation_count": int(count),
                "max_extent_ha": round(area_ha, 2),
            }
        )
    return results


async def analyse_satellite(coords: Coordinates) -> tuple[SatelliteProfile, SourceRecord]:
    settings = get_settings()
    if not settings.earth_engine_enabled:
        return _unavailable(
            "Earth Engine is not configured on this deployment, so no satellite "
            "water history was retrieved. Flood scoring runs on terrain, "
            "hydrology and rainfall evidence only."
        )

    try:
        raw = await asyncio.to_thread(
            functools.partial(_run_earth_engine, coords.lat, coords.lng)
        )
    except Exception as exc:  # noqa: BLE001 - provider errors are reported, not raised
        logger.exception("Earth Engine request failed")
        return _unavailable(f"Earth Engine request failed: {exc}")

    if not raw:
        return _unavailable(
            "No Sentinel-2 scenes met the cloud threshold at this location."
        )

    observations = [SatelliteObservation(**row) for row in raw]
    wet_years = sum(1 for o in observations if o.water_frequency >= 0.05)
    first_half = observations[: len(observations) // 2]
    second_half = observations[len(observations) // 2 :]
    trend = 0.0
    if first_half and second_half:
        early = sum(o.water_frequency for o in first_half) / len(first_half)
        late = sum(o.water_frequency for o in second_half) / len(second_half)
        span_years = max(observations[-1].year - observations[0].year, 1)
        trend = round((late - early) / span_years * 10, 4)

    profile = SatelliteProfile(
        availability=Availability.OK,
        detail=f"{len(observations)} years of Sentinel-2 MNDWI composites over a "
        f"{BUFFER_M} m radius.",
        collection="COPERNICUS/S2_SR_HARMONIZED",
        index="MNDWI (B3, B11)",
        observations=observations,
        recurrence_years=wet_years,
        trend_per_decade=trend,
    )
    source = SourceRecord(
        key="sentinel",
        name="Sentinel-2 surface water history",
        provider="Copernicus / Google Earth Engine",
        availability=Availability.OK,
        detail=profile.detail,
        licence="Copernicus Sentinel data — free, attribution required",
        url="https://developers.google.com/earth-engine/datasets/catalog/COPERNICUS_S2_SR_HARMONIZED",
        retrieved_at=utcnow(),
    )
    return profile, source
