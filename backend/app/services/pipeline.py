"""Orchestration: query in, report out.

Feature extraction runs concurrently because the five providers are
independent and each costs seconds. Any provider that fails degrades its own
signal and nothing else — a dead Overpass mirror must not take down the report.
"""

from __future__ import annotations

import asyncio
import logging
import uuid

from app.core.config import get_settings
from app.core.schemas import (
    Availability,
    AnalysisReport,
    BuiltEnvironmentProfile,
    FeatureBundle,
    HydrologyProfile,
    Location,
    RainfallProfile,
    SatelliteProfile,
    SourceRecord,
    TerrainProfile,
    utcnow,
)
from app.services import osm, rainfall, satellite, terrain
from app.services.geocoding import resolve_location
from app.services.narrative import build_narrative
from app.services.recommendations import build_recommendations
from app.services.scoring import score_property

logger = logging.getLogger(__name__)

PROVIDER_SECONDS = 40


def _failure_source(key: str, name: str, provider: str, error: Exception) -> SourceRecord:
    return SourceRecord(
        key=key,
        name=name,
        provider=provider,
        availability=Availability.UNAVAILABLE,
        detail=f"Provider error: {error}",
        retrieved_at=utcnow(),
    )


async def _capped(work):
    """A provider that hangs is reported as unavailable instead of holding up the report."""
    try:
        return await asyncio.wait_for(work, PROVIDER_SECONDS)
    except asyncio.TimeoutError as exc:
        raise TimeoutError(f"no answer within {PROVIDER_SECONDS} seconds") from exc


async def extract_features(location: Location) -> FeatureBundle:
    coords = location.coordinates
    results = await asyncio.gather(
        _capped(terrain.analyse_terrain(coords)),
        _capped(osm.analyse_hydrology(coords)),
        _capped(osm.analyse_built_environment(coords)),
        _capped(rainfall.analyse_rainfall(coords)),
        _capped(satellite.analyse_satellite(coords)),
        return_exceptions=True,
    )

    defaults = [
        (TerrainProfile, "dem", "Digital elevation model", "OpenTopoData"),
        (HydrologyProfile, "osm_hydrology", "Surface water network", "OpenStreetMap"),
        (BuiltEnvironmentProfile, "osm_built", "Built environment", "OpenStreetMap"),
        (RainfallProfile, "rainfall", "Rainfall archive", "Open-Meteo"),
        (SatelliteProfile, "sentinel", "Sentinel-2 water history", "Google Earth Engine"),
    ]

    profiles = []
    sources: list[SourceRecord] = []
    for result, (model, key, name, provider) in zip(results, defaults):
        if isinstance(result, BaseException):
            logger.warning("Feature extraction failed for %s: %s", key, result)
            profiles.append(
                model(
                    availability=Availability.UNAVAILABLE,
                    detail=f"{name} could not be retrieved for this location.",
                )
            )
            sources.append(_failure_source(key, name, provider, result))
            continue
        profile, source = result
        profiles.append(profile)
        sources.append(source)

    sources.append(
        SourceRecord(
            key="geocoder",
            name="Place resolution",
            provider="Nominatim / OpenStreetMap",
            availability=Availability.OK,
            detail=f"Resolved via {location.source.replace('_', ' ')}.",
            licence="ODbL 1.0",
            url="https://nominatim.org/",
        )
    )

    return FeatureBundle(
        location=location,
        terrain=profiles[0],
        hydrology=profiles[1],
        built=profiles[2],
        rainfall=profiles[3],
        satellite=profiles[4],
        sources=sources,
    )


async def analyse(query: str, label: str | None = None) -> AnalysisReport:
    settings = get_settings()
    location = await resolve_location(query, label)
    bundle = await extract_features(location)

    flood, investment, metrics, confidence, confidence_note = score_property(bundle)
    narrative, recommendations = await asyncio.gather(
        build_narrative(bundle, metrics),
        asyncio.to_thread(build_recommendations, bundle, flood, metrics),
    )

    report_id = uuid.uuid4().hex[:12]
    return AnalysisReport(
        id=report_id,
        location=location,
        flood_risk=flood,
        investment_score=investment,
        metrics=metrics,
        narrative=narrative,
        recommendations=recommendations,
        confidence=confidence,
        confidence_note=confidence_note,
        features=bundle,
        sources=bundle.sources,
        verification_url=f"{settings.public_base_url.rstrip('/')}/property/{report_id}",
    )
