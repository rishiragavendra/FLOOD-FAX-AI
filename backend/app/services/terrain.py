"""Elevation, slope, drainage direction and local-sink detection.

The DEM is sampled as a square grid centred on the property (Copernicus GLO-30
by default, served through OpenTopoData). Everything downstream — the flood
score, the drainage bearing, the terrain cross-section drawn on the dashboard —
is derived from that one grid, so it is worth sampling properly rather than
asking for a single point elevation.
"""

from __future__ import annotations

import asyncio
import logging
import math
import statistics

from app.clients.http import request_json
from app.core.config import get_settings
from app.core.errors import UpstreamUnavailable
from app.core.geo import bearing_to_compass, meters_to_degrees
from app.core.schemas import Availability, Coordinates, SourceRecord, TerrainProfile, utcnow

logger = logging.getLogger(__name__)

BATCH = 100  # OpenTopoData caps locations per request


def _build_grid(coords: Coordinates, size: int, radius_m: int) -> list[tuple[float, float]]:
    dlat, dlng = meters_to_degrees(coords.lat, radius_m)
    steps = [(-1 + 2 * i / (size - 1)) for i in range(size)]
    return [
        (coords.lat + row * dlat, coords.lng + col * dlng)
        for row in steps
        for col in steps
    ]


async def _fetch_elevations(points: list[tuple[float, float]]) -> list[float | None]:
    settings = get_settings()
    values: list[float | None] = []
    for start in range(0, len(points), BATCH):
        chunk = points[start : start + BATCH]
        locations = "|".join(f"{lat:.6f},{lng:.6f}" for lat, lng in chunk)
        payload = await request_json(
            "GET",
            f"{settings.opentopodata_url}/{settings.opentopodata_dataset}",
            params={"locations": locations, "interpolation": "bilinear"},
            provider="OpenTopoData elevation",
        )
        for result in payload.get("results", []):
            elevation = result.get("elevation")
            values.append(float(elevation) if elevation is not None else None)
        if start + BATCH < len(points):
            await asyncio.sleep(1.05)  # public endpoint allows ~1 request/second
    return values


def _bilinear(grid: list[list[float]], row: float, col: float) -> float:
    size = len(grid)
    r0 = max(0, min(size - 1, int(math.floor(row))))
    c0 = max(0, min(size - 1, int(math.floor(col))))
    r1, c1 = min(size - 1, r0 + 1), min(size - 1, c0 + 1)
    fr, fc = row - r0, col - c0
    top = grid[r0][c0] * (1 - fc) + grid[r0][c1] * fc
    bottom = grid[r1][c0] * (1 - fc) + grid[r1][c1] * fc
    return top * (1 - fr) + bottom * fr


def _cross_section(
    grid: list[list[float]], spacing_m: float, bearing_deg: float, samples: int = 41
) -> list[dict[str, float]]:
    """Profile through the property along the downhill axis, in metres."""
    size = len(grid)
    centre = (size - 1) / 2
    half_span = centre  # in grid cells
    # Grid rows increase northward, columns increase eastward.
    dr = math.cos(math.radians(bearing_deg))
    dc = math.sin(math.radians(bearing_deg))
    profile: list[dict[str, float]] = []
    for i in range(samples):
        t = (-1 + 2 * i / (samples - 1)) * half_span
        row = centre + t * dr
        col = centre + t * dc
        profile.append(
            {
                "distance_m": round(t * spacing_m, 1),
                "elevation_m": round(_bilinear(grid, row, col), 2),
            }
        )
    return profile


async def analyse_terrain(coords: Coordinates) -> tuple[TerrainProfile, SourceRecord]:
    settings = get_settings()
    size = settings.dem_grid_size
    radius = settings.dem_radius_meters
    dataset = settings.opentopodata_dataset
    source = SourceRecord(
        key="dem",
        name=f"Digital elevation model ({dataset})",
        provider="OpenTopoData / Copernicus DEM",
        availability=Availability.OK,
        detail="",
        licence="Copernicus DEM — free, attribution required",
        url="https://www.opentopodata.org/datasets/copernicus/",
        retrieved_at=utcnow(),
    )

    points = _build_grid(coords, size, radius)
    try:
        raw = await _fetch_elevations(points)
    except UpstreamUnavailable as exc:
        detail = "Elevation provider unavailable; terrain signals excluded from scoring."
        source.availability = Availability.UNAVAILABLE
        source.detail = str(exc)
        return TerrainProfile(availability=Availability.UNAVAILABLE, detail=detail), source

    known = [v for v in raw if v is not None]
    if len(known) < len(raw) * 0.6:
        detail = "DEM coverage is incomplete at this location; terrain excluded."
        source.availability = Availability.UNAVAILABLE
        source.detail = detail
        return TerrainProfile(availability=Availability.UNAVAILABLE, detail=detail), source

    fill = statistics.median(known)
    flat = [v if v is not None else fill for v in raw]
    grid = [flat[r * size : (r + 1) * size] for r in range(size)]
    # Row 0 is the southern edge because latitude offsets ascend; flip so that
    # increasing row index means increasing latitude (north).
    centre_index = size // 2
    spacing_m = (2 * radius) / (size - 1)

    elevation = grid[centre_index][centre_index]
    mean_elevation = statistics.fmean(flat)
    relative = elevation - mean_elevation

    # Central differences over the DEM grid -> slope and aspect.
    dz_dy = (grid[centre_index + 1][centre_index] - grid[centre_index - 1][centre_index]) / (2 * spacing_m)
    dz_dx = (grid[centre_index][centre_index + 1] - grid[centre_index][centre_index - 1]) / (2 * spacing_m)
    slope_ratio = math.hypot(dz_dx, dz_dy)
    slope_percent = slope_ratio * 100
    slope_degrees = math.degrees(math.atan(slope_ratio))

    # Steepest descent bearing, clockwise from north.
    downhill_bearing = (math.degrees(math.atan2(-dz_dx, -dz_dy)) + 360) % 360

    ring = [
        grid[r][c]
        for r in range(size)
        for c in range(size)
        if max(abs(r - centre_index), abs(c - centre_index)) == centre_index
    ]
    higher_share = sum(1 for v in ring if v > elevation + 0.25) / max(len(ring), 1)
    drop_available = elevation - min(flat)
    # A sink is a place surrounded by higher ground with nowhere to drain to.
    depression_index = round(
        min(1.0, higher_share * (1 - min(drop_available / 6.0, 1.0)) ** 0.5), 3
    )

    profile = TerrainProfile(
        availability=Availability.OK,
        detail=f"{len(known)} of {len(raw)} DEM samples returned across a "
        f"{2 * radius} m window.",
        dataset=dataset,
        elevation_m=round(elevation, 2),
        mean_neighbourhood_elevation_m=round(mean_elevation, 2),
        relative_elevation_m=round(relative, 2),
        min_elevation_m=round(min(flat), 2),
        max_elevation_m=round(max(flat), 2),
        slope_percent=round(slope_percent, 2),
        slope_degrees=round(slope_degrees, 2),
        aspect_degrees=round(downhill_bearing, 1),
        drainage_bearing=bearing_to_compass(downhill_bearing),
        depression_index=depression_index,
        ruggedness_m=round(statistics.pstdev(flat), 2),
        downhill_drop_m=round(drop_available, 2),
        cross_section=_cross_section(grid, spacing_m, downhill_bearing),
        grid_spacing_m=round(spacing_m, 1),
    )
    source.detail = profile.detail
    return profile, source
