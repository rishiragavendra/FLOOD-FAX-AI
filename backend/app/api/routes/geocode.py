"""Address resolution, exposed so the map can preview a pin before analysing."""

from __future__ import annotations

from fastapi import APIRouter, Query

from app.core.schemas import Location
from app.services.geocoding import resolve_location

router = APIRouter(prefix="/geocode", tags=["locations"])


@router.get("", response_model=Location, summary="Resolve an address, coordinate pair or Maps link")
async def geocode(
    q: str = Query(min_length=2, max_length=400, description="Address, 'lat,lng', or a Google Maps URL"),
) -> Location:
    return await resolve_location(q)
