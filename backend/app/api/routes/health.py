"""Liveness and capability reporting."""

from __future__ import annotations

from fastapi import APIRouter

from app import __version__
from app.core.config import get_settings

router = APIRouter(tags=["system"])


@router.get("/health", summary="Service health and enabled integrations")
async def health() -> dict:
    settings = get_settings()
    return {
        "status": "ok",
        "version": __version__,
        "environment": settings.environment,
        "integrations": {
            "elevation": True,
            "hydrology": True,
            "rainfall": True,
            "satellite": settings.earth_engine_enabled,
            "ai_narrative": settings.openai_enabled,
            "postgres": bool(settings.database_url),
        },
    }
