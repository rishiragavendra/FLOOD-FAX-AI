"""Small geodesy helpers. Distances use the haversine formula on a sphere,
which is accurate to roughly 0.3% at the scales this product works at
(sub-5 km neighbourhood windows)."""

from __future__ import annotations

import math

EARTH_RADIUS_M = 6_371_008.8


def haversine_m(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(a))


def meters_to_degrees(lat: float, meters: float) -> tuple[float, float]:
    """Return (dlat, dlng) degree offsets for a metre distance at a latitude."""
    dlat = meters / 110_574.0
    dlng = meters / (111_320.0 * max(math.cos(math.radians(lat)), 1e-6))
    return dlat, dlng


def bearing_to_compass(bearing: float) -> str:
    points = [
        "north", "north-east", "east", "south-east",
        "south", "south-west", "west", "north-west",
    ]
    index = int((bearing % 360) / 45 + 0.5) % 8
    return points[index]


def polygon_area_m2(ring: list[tuple[float, float]]) -> float:
    """Planar area of a small lat/lng ring using an equirectangular projection."""
    if len(ring) < 3:
        return 0.0
    lat0 = sum(p[0] for p in ring) / len(ring)
    k = math.cos(math.radians(lat0))
    total = 0.0
    for i in range(len(ring)):
        y1, x1 = ring[i]
        y2, x2 = ring[(i + 1) % len(ring)]
        total += (x1 * k * y2) - (x2 * k * y1)
    return abs(total) * 0.5 * (111_320.0 ** 2)


def clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return max(low, min(high, value))


def scale(value: float, low: float, high: float, *, invert: bool = False) -> float:
    """Map a value onto 0..100 with linear interpolation and clamping."""
    if high == low:
        return 50.0
    ratio = (value - low) / (high - low)
    ratio = max(0.0, min(1.0, ratio))
    return round((1 - ratio) * 100 if invert else ratio * 100, 2)
