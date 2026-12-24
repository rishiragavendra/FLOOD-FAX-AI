"""Application settings.

Every external integration is optional at runtime. When a provider is not
configured the analysis still completes, but the affected signals are reported
as unavailable rather than guessed. This is deliberate: the product's core
promise is that a stated number is always backed by data we actually held.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # --- Service -----------------------------------------------------------
    environment: Literal["development", "staging", "production"] = "development"
    app_name: str = "FloodFax AI"
    api_prefix: str = "/api"
    public_base_url: str = "http://localhost:8000"
    log_level: str = "INFO"
    cors_origins: str = "http://localhost:3000"

    # Path to the built frontend (Next.js static export). When this directory
    # exists the backend serves the web app from the same origin, so the whole
    # product runs as one process on one port. Left unset in API-only setups.
    frontend_dir: str = "../frontend/out"

    # --- Storage -----------------------------------------------------------
    # When DATABASE_URL is set the Postgres/PostGIS store is used; otherwise
    # analyses are persisted to newline-delimited JSON on local disk.
    database_url: str | None = None
    data_dir: str = "./.data"

    # --- Upstream geospatial providers ------------------------------------
    nominatim_url: str = "https://nominatim.openstreetmap.org"
    overpass_url: str = "https://overpass-api.de/api/interpreter"
    overpass_mirror_url: str = "https://overpass.kumi.systems/api/interpreter"
    opentopodata_url: str = "https://api.opentopodata.org/v1"
    opentopodata_dataset: str = "srtm30m"
    open_meteo_archive_url: str = "https://archive-api.open-meteo.com/v1/archive"
    user_agent: str = "FloodFaxAI/1.0 (contact: engineering@floodfax.ai)"
    upstream_timeout_seconds: float = 25.0
    cache_ttl_seconds: int = 60 * 60 * 12

    # --- Google Earth Engine (optional) -----------------------------------
    gee_service_account: str | None = None
    gee_private_key_json: str | None = None  # raw JSON or absolute file path
    gee_project: str | None = None

    # --- OpenAI (optional) -------------------------------------------------
    openai_api_key: str | None = None
    openai_base_url: str = "https://api.openai.com/v1"
    # Set to whichever reasoning model your account has access to.
    openai_model: str = Field(default="gpt-5.1")
    openai_reasoning_effort: Literal["low", "medium", "high"] = "medium"
    openai_timeout_seconds: float = 90.0

    # --- Analysis tuning ---------------------------------------------------
    dem_grid_size: int = 11  # samples per axis -> 121 elevation points
    dem_radius_meters: int = 750
    hydrology_radius_meters: int = 2000
    rainfall_years: int = 30

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def earth_engine_enabled(self) -> bool:
        return bool(self.gee_service_account and self.gee_private_key_json)

    @property
    def openai_enabled(self) -> bool:
        return bool(self.openai_api_key)


@lru_cache
def get_settings() -> Settings:
    return Settings()
