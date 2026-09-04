/** Mirrors the Pydantic schemas in backend/app/core/schemas.py. */

export type Direction = "lower_is_better" | "higher_is_better";
export type Band = "low" | "moderate" | "elevated" | "high" | "severe";
export type Availability = "ok" | "partial" | "unavailable";

export interface Coordinates {
  lat: number;
  lng: number;
}

export interface PropertyLocation {
  coordinates: Coordinates;
  label: string;
  address: string | null;
  locality: string | null;
  region: string | null;
  country: string | null;
  postcode: string | null;
  source: "coordinates" | "google_maps_url" | "geocoder";
  match_confidence: number;
}

export interface Evidence {
  label: string;
  value: string;
  source_key: string;
}

export interface Metric {
  key: string;
  label: string;
  score: number;
  direction: Direction;
  band: Band;
  headline: string;
  reasoning: string;
  evidence: Evidence[];
  confidence: number;
  availability: Availability;
}

export interface SourceRecord {
  key: string;
  name: string;
  provider: string;
  availability: Availability;
  detail: string;
  licence: string | null;
  retrieved_at: string;
  url: string | null;
}

export interface TerrainProfile {
  availability: Availability;
  detail: string;
  dataset: string | null;
  elevation_m: number | null;
  relative_elevation_m: number | null;
  min_elevation_m: number | null;
  max_elevation_m: number | null;
  slope_percent: number | null;
  slope_degrees: number | null;
  aspect_degrees: number | null;
  drainage_bearing: string | null;
  depression_index: number | null;
  ruggedness_m: number | null;
  downhill_drop_m: number | null;
  cross_section: { distance_m: number; elevation_m: number }[];
  grid_spacing_m: number | null;
}

export interface WaterFeature {
  name: string | null;
  kind: string;
  distance_m: number;
  osm_id: string | null;
  lat: number | null;
  lng: number | null;
}

export interface HydrologyProfile {
  availability: Availability;
  detail: string;
  features: WaterFeature[];
  nearest_river_m: number | null;
  nearest_waterbody_m: number | null;
  nearest_wetland_m: number | null;
  nearest_drain_m: number | null;
  stormwater_drain_count: number | null;
  river_count: number | null;
  waterbody_count: number | null;
}

export interface BuiltEnvironmentProfile {
  availability: Availability;
  detail: string;
  building_count: number | null;
  building_footprint_m2: number | null;
  impervious_fraction: number | null;
  road_length_m: number | null;
  primary_road_distance_m: number | null;
  green_area_m2: number | null;
  hospital_distance_m: number | null;
}

export interface RainfallProfile {
  availability: Availability;
  detail: string;
  years_covered: number | null;
  first_year: number | null;
  last_year: number | null;
  mean_annual_mm: number | null;
  wettest_year_mm: number | null;
  max_1day_mm: number | null;
  max_3day_mm: number | null;
  days_above_100mm_per_year: number | null;
  monsoon_share: number | null;
  annual_trend_mm_per_decade: number | null;
  extreme_trend_events_per_decade: number | null;
  annual_series: { year: number; total_mm: number; max_1day_mm: number }[];
  monthly_normals_mm: { month: number; label: string; mean_mm: number }[];
}

export interface SatelliteObservation {
  year: number;
  water_frequency: number;
  observation_count: number;
  max_extent_ha: number | null;
}

export interface SatelliteProfile {
  availability: Availability;
  detail: string;
  collection: string | null;
  index: string | null;
  observations: SatelliteObservation[];
  recurrence_years: number | null;
  trend_per_decade: number | null;
}

export interface FeatureBundle {
  location: PropertyLocation;
  terrain: TerrainProfile;
  hydrology: HydrologyProfile;
  built: BuiltEnvironmentProfile;
  rainfall: RainfallProfile;
  satellite: SatelliteProfile;
  sources: SourceRecord[];
}

export interface Recommendation {
  title: string;
  detail: string;
  priority: "critical" | "important" | "advisory";
  rationale: string;
}

export interface Narrative {
  generated_by: "openai" | "deterministic";
  model: string | null;
  executive_summary: string;
  flood_intelligence: string;
  terrain_and_drainage: string;
  climate_outlook: string;
  infrastructure: string;
  caveats: string[];
}

export interface AnalysisReport {
  id: string;
  created_at: string;
  location: PropertyLocation;
  flood_risk: Metric;
  investment_score: Metric;
  metrics: Metric[];
  narrative: Narrative;
  recommendations: Recommendation[];
  confidence: number;
  confidence_note: string;
  features: FeatureBundle;
  sources: SourceRecord[];
  verification_url: string | null;
}

export interface AnalysisSummary {
  id: string;
  created_at: string;
  label: string;
  coordinates: Coordinates;
  flood_score: number;
  flood_band: Band;
  investment_score: number;
  confidence: number;
}

export interface ProblemDetail {
  title: string;
  detail: string;
  status: number;
  hint: string | null;
}
