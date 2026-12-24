"""Domain models shared by the pipeline, the API and the PDF renderer."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Direction(str, Enum):
    """Which way is good for a metric."""

    LOWER_IS_BETTER = "lower_is_better"  # e.g. flood risk
    HIGHER_IS_BETTER = "higher_is_better"  # e.g. drainage quality


class Band(str, Enum):
    LOW = "low"
    MODERATE = "moderate"
    ELEVATED = "elevated"
    HIGH = "high"
    SEVERE = "severe"


class Availability(str, Enum):
    OK = "ok"
    PARTIAL = "partial"
    UNAVAILABLE = "unavailable"


class Coordinates(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)


class Location(BaseModel):
    coordinates: Coordinates
    label: str
    address: str | None = None
    locality: str | None = None
    region: str | None = None
    country: str | None = None
    postcode: str | None = None
    source: Literal["coordinates", "google_maps_url", "geocoder"] = "geocoder"
    match_confidence: float = Field(default=1.0, ge=0, le=1)


class SourceRecord(BaseModel):
    """One upstream dataset, with the exact status we got from it."""

    key: str
    name: str
    provider: str
    availability: Availability
    detail: str
    licence: str | None = None
    retrieved_at: datetime = Field(default_factory=utcnow)
    url: str | None = None


class Evidence(BaseModel):
    label: str
    value: str
    source_key: str


class Metric(BaseModel):
    key: str
    label: str
    score: float = Field(ge=0, le=100)
    direction: Direction
    band: Band
    unit: Literal["index"] = "index"
    headline: str
    reasoning: str
    evidence: list[Evidence] = Field(default_factory=list)
    confidence: float = Field(ge=0, le=1)
    availability: Availability = Availability.OK

    @field_validator("score")
    @classmethod
    def _round(cls, v: float) -> float:
        return round(v, 1)


# --- Feature extraction results ------------------------------------------


class TerrainProfile(BaseModel):
    availability: Availability
    detail: str
    dataset: str | None = None
    elevation_m: float | None = None
    mean_neighbourhood_elevation_m: float | None = None
    relative_elevation_m: float | None = None
    min_elevation_m: float | None = None
    max_elevation_m: float | None = None
    slope_percent: float | None = None
    slope_degrees: float | None = None
    aspect_degrees: float | None = None
    drainage_bearing: str | None = None
    depression_index: float | None = None  # 0..1, 1 = deep local sink
    ruggedness_m: float | None = None
    downhill_drop_m: float | None = None
    cross_section: list[dict[str, float]] = Field(default_factory=list)
    grid_spacing_m: float | None = None


class WaterFeature(BaseModel):
    name: str | None = None
    kind: str
    distance_m: float
    osm_id: str | None = None
    # Nearest vertex of the feature, so the map can draw it without a second fetch.
    lat: float | None = None
    lng: float | None = None


class HydrologyProfile(BaseModel):
    availability: Availability
    detail: str
    features: list[WaterFeature] = Field(default_factory=list)
    nearest_river_m: float | None = None
    nearest_waterbody_m: float | None = None
    nearest_wetland_m: float | None = None
    nearest_drain_m: float | None = None
    stormwater_drain_count: int | None = None
    river_count: int | None = None
    waterbody_count: int | None = None


class BuiltEnvironmentProfile(BaseModel):
    availability: Availability
    detail: str
    building_count: int | None = None
    building_footprint_m2: float | None = None
    impervious_fraction: float | None = None
    road_length_m: float | None = None
    primary_road_distance_m: float | None = None
    green_area_m2: float | None = None
    hospital_distance_m: float | None = None


class RainfallProfile(BaseModel):
    availability: Availability
    detail: str
    years_covered: int | None = None
    first_year: int | None = None
    last_year: int | None = None
    mean_annual_mm: float | None = None
    wettest_year_mm: float | None = None
    max_1day_mm: float | None = None
    max_3day_mm: float | None = None
    days_above_100mm_per_year: float | None = None
    monsoon_share: float | None = None
    annual_trend_mm_per_decade: float | None = None
    extreme_trend_events_per_decade: float | None = None
    annual_series: list[dict[str, float]] = Field(default_factory=list)
    monthly_normals_mm: list[dict[str, float | str]] = Field(default_factory=list)


class SatelliteObservation(BaseModel):
    year: int
    water_frequency: float  # share of clear observations classified as water
    observation_count: int
    max_extent_ha: float | None = None


class SatelliteProfile(BaseModel):
    availability: Availability
    detail: str
    collection: str | None = None
    index: str | None = None
    observations: list[SatelliteObservation] = Field(default_factory=list)
    recurrence_years: int | None = None
    trend_per_decade: float | None = None


class FeatureBundle(BaseModel):
    location: Location
    terrain: TerrainProfile
    hydrology: HydrologyProfile
    built: BuiltEnvironmentProfile
    rainfall: RainfallProfile
    satellite: SatelliteProfile
    sources: list[SourceRecord]


# --- Report ---------------------------------------------------------------


class Recommendation(BaseModel):
    title: str
    detail: str
    priority: Literal["critical", "important", "advisory"]
    rationale: str


class Narrative(BaseModel):
    generated_by: Literal["openai", "deterministic"]
    model: str | None = None
    executive_summary: str
    flood_intelligence: str
    terrain_and_drainage: str
    climate_outlook: str
    infrastructure: str
    caveats: list[str] = Field(default_factory=list)


class AnalysisReport(BaseModel):
    id: str
    created_at: datetime = Field(default_factory=utcnow)
    location: Location
    flood_risk: Metric
    investment_score: Metric
    metrics: list[Metric]
    narrative: Narrative
    recommendations: list[Recommendation]
    confidence: float = Field(ge=0, le=1)
    confidence_note: str
    features: FeatureBundle
    sources: list[SourceRecord]
    verification_url: str | None = None

    def metric(self, key: str) -> Metric | None:
        return next((m for m in self.metrics if m.key == key), None)


class AnalysisRequest(BaseModel):
    """Any of the four supported entry points resolves into one query string."""

    query: str = Field(min_length=2, max_length=400)
    label: str | None = None
    refresh: bool = False


class AnalysisSummary(BaseModel):
    id: str
    created_at: datetime
    label: str
    coordinates: Coordinates
    flood_score: float
    flood_band: Band
    investment_score: float
    confidence: float


class ProblemDetail(BaseModel):
    title: str
    detail: str
    status: int
    hint: str | None = None
    context: dict[str, Any] | None = None
