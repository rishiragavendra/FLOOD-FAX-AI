"""Scoring is pure, so it is tested against fixtures rather than the network.

These two fixtures are the cases the product has to get right: a low-lying,
heavily built, high-rainfall sink, and a well-drained hillside. If the engine
ever stops separating them, the product has no reason to exist.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.schemas import (  # noqa: E402
    Availability,
    Band,
    BuiltEnvironmentProfile,
    Coordinates,
    Direction,
    FeatureBundle,
    HydrologyProfile,
    Location,
    RainfallProfile,
    SatelliteProfile,
    SourceRecord,
    TerrainProfile,
    WaterFeature,
)
from app.services.geocoding import parse_coordinates, parse_google_maps_url  # noqa: E402
from app.services.recommendations import build_recommendations  # noqa: E402
from app.services.scoring import score_property  # noqa: E402


def _location() -> Location:
    return Location(
        coordinates=Coordinates(lat=13.0827, lng=80.2707),
        label="Test parcel",
        source="coordinates",
    )


def _sources() -> list[SourceRecord]:
    return [
        SourceRecord(
            key=key,
            name=key,
            provider="test",
            availability=Availability.OK,
            detail="fixture",
        )
        for key in ("dem", "osm_hydrology", "osm_built", "rainfall")
    ] + [
        SourceRecord(
            key="sentinel",
            name="Sentinel-2 surface water history",
            provider="test",
            availability=Availability.UNAVAILABLE,
            detail="not configured in this fixture",
        )
    ]


def high_risk_bundle() -> FeatureBundle:
    return FeatureBundle(
        location=_location(),
        terrain=TerrainProfile(
            availability=Availability.OK,
            detail="fixture",
            dataset="copernicus30",
            elevation_m=4.2,
            mean_neighbourhood_elevation_m=8.1,
            relative_elevation_m=-3.9,
            min_elevation_m=3.4,
            max_elevation_m=14.0,
            slope_percent=0.3,
            slope_degrees=0.17,
            aspect_degrees=180.0,
            drainage_bearing="south",
            depression_index=0.78,
            ruggedness_m=2.1,
            downhill_drop_m=0.8,
            grid_spacing_m=150.0,
        ),
        hydrology=HydrologyProfile(
            availability=Availability.OK,
            detail="fixture",
            features=[WaterFeature(name="Test canal", kind="canal", distance_m=120.0)],
            nearest_river_m=120.0,
            nearest_waterbody_m=400.0,
            stormwater_drain_count=0,
            river_count=1,
            waterbody_count=1,
        ),
        built=BuiltEnvironmentProfile(
            availability=Availability.OK,
            detail="fixture",
            building_count=940,
            building_footprint_m2=280_000,
            impervious_fraction=0.71,
            road_length_m=11_500,
            primary_road_distance_m=110.0,
            green_area_m2=4_000,
        ),
        rainfall=RainfallProfile(
            availability=Availability.OK,
            detail="fixture",
            years_covered=30,
            first_year=1995,
            last_year=2024,
            mean_annual_mm=1420.0,
            wettest_year_mm=2380.0,
            max_1day_mm=390.0,
            max_3day_mm=620.0,
            days_above_100mm_per_year=2.6,
            monsoon_share=0.71,
            annual_trend_mm_per_decade=68.0,
            extreme_trend_events_per_decade=0.42,
        ),
        satellite=SatelliteProfile(availability=Availability.UNAVAILABLE, detail="not configured"),
        sources=_sources(),
    )


def low_risk_bundle() -> FeatureBundle:
    bundle = high_risk_bundle()
    return bundle.model_copy(
        update={
            "terrain": bundle.terrain.model_copy(
                update={
                    "elevation_m": 212.0,
                    "relative_elevation_m": 6.4,
                    "slope_percent": 5.1,
                    "depression_index": 0.02,
                    "downhill_drop_m": 18.0,
                }
            ),
            "hydrology": bundle.hydrology.model_copy(
                update={
                    "features": [],
                    "nearest_river_m": 1850.0,
                    "nearest_waterbody_m": None,
                    "stormwater_drain_count": 3,
                }
            ),
            "built": bundle.built.model_copy(
                update={
                    "impervious_fraction": 0.16,
                    "building_count": 90,
                    "road_length_m": 2100,
                    "green_area_m2": 190_000,
                }
            ),
            "rainfall": bundle.rainfall.model_copy(
                update={
                    "mean_annual_mm": 780.0,
                    "max_1day_mm": 110.0,
                    "max_3day_mm": 160.0,
                    "days_above_100mm_per_year": 0.1,
                    "monsoon_share": 0.5,
                    "annual_trend_mm_per_decade": -10.0,
                    "extreme_trend_events_per_decade": -0.05,
                }
            ),
        }
    )


def test_high_risk_site_scores_above_low_risk_site() -> None:
    high_flood, high_investment, *_ = score_property(high_risk_bundle())
    low_flood, low_investment, *_ = score_property(low_risk_bundle())

    assert high_flood.score > low_flood.score + 25
    assert high_investment.score < low_investment.score
    assert high_flood.band in {Band.ELEVATED, Band.HIGH, Band.SEVERE}
    assert low_flood.band in {Band.LOW, Band.MODERATE}


def test_every_metric_carries_reasoning_and_direction() -> None:
    _, _, metrics, confidence, note = score_property(high_risk_bundle())
    assert metrics, "expected at least one metric"
    for metric in metrics:
        assert metric.reasoning.strip(), f"{metric.key} has no reasoning"
        assert metric.headline.strip(), f"{metric.key} has no headline"
        assert isinstance(metric.direction, Direction)
        assert 0 <= metric.score <= 100
        assert 0 <= metric.confidence <= 1
    assert 0 <= confidence <= 1
    assert "Sentinel-2 surface water history" in note


def test_missing_sources_reduce_confidence() -> None:
    bundle = high_risk_bundle()
    stripped = bundle.model_copy(
        update={
            "terrain": TerrainProfile(availability=Availability.UNAVAILABLE, detail="down"),
            "rainfall": RainfallProfile(availability=Availability.UNAVAILABLE, detail="down"),
        }
    )
    _, _, _, full_confidence, _ = score_property(bundle)
    _, _, _, degraded_confidence, _ = score_property(stripped)
    assert degraded_confidence < full_confidence


def test_recommendations_are_triggered_by_measurements() -> None:
    bundle = high_risk_bundle()
    flood, _, metrics, _, _ = score_property(bundle)
    recommendations = build_recommendations(bundle, flood, metrics)

    assert recommendations
    assert any(r.priority == "critical" for r in recommendations)
    for recommendation in recommendations:
        assert recommendation.rationale.strip()


def test_coordinate_parsing() -> None:
    assert parse_coordinates("13.0827, 80.2707") == Coordinates(lat=13.0827, lng=80.2707)
    assert parse_coordinates("-33.8688 151.2093") == Coordinates(lat=-33.8688, lng=151.2093)
    assert parse_coordinates("not a coordinate") is None
    assert parse_coordinates("200, 400") is None


def test_google_maps_url_parsing() -> None:
    at_link = "https://www.google.com/maps/@13.0827,80.2707,15z"
    assert parse_google_maps_url(at_link) == Coordinates(lat=13.0827, lng=80.2707)

    place_link = (
        "https://www.google.com/maps/place/Marina+Beach/@13.0500,80.2824,17z/"
        "data=!3m1!4b1!4m6!3m5!1s0x0:0x0!8m2!3d13.0499!4d80.2824"
    )
    parsed = parse_google_maps_url(place_link)
    assert parsed is not None and abs(parsed.lat - 13.0499) < 1e-6

    query_link = "https://maps.google.com/?q=12.9716,77.5946"
    assert parse_google_maps_url(query_link) == Coordinates(lat=12.9716, lng=77.5946)

    assert parse_google_maps_url("https://example.com/whatever") is None
