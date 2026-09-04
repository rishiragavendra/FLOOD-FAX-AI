"""Root API router."""

from fastapi import APIRouter

from app.api.routes import analyses, geocode, health

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(geocode.router)
api_router.include_router(analyses.router)
