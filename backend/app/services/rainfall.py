"""Historical rainfall, extreme-event statistics and climate trend.

Source is the ERA5 reanalysis served by Open-Meteo's archive API: daily
precipitation totals for the last `rainfall_years` complete years at the exact
coordinates. From the daily series we derive the two things that matter for
flooding — how much water arrives at once, and whether that is changing.
"""

from __future__ import annotations

import logging
from datetime import date, timedelta

from app.clients.http import request_json
from app.core.config import get_settings
from app.core.errors import UpstreamUnavailable
from app.core.schemas import Availability, Coordinates, RainfallProfile, SourceRecord, utcnow

logger = logging.getLogger(__name__)

MONTH_LABELS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def _linear_trend(points: list[tuple[float, float]]) -> float:
    """Ordinary least squares slope, in units per x-step."""
    if len(points) < 5:
        return 0.0
    n = len(points)
    mean_x = sum(x for x, _ in points) / n
    mean_y = sum(y for _, y in points) / n
    denominator = sum((x - mean_x) ** 2 for x, _ in points)
    if denominator == 0:
        return 0.0
    numerator = sum((x - mean_x) * (y - mean_y) for x, y in points)
    return numerator / denominator


def _rolling_max(values: list[float], window: int) -> float:
    if len(values) < window:
        return sum(values)
    total = sum(values[:window])
    best = total
    for i in range(window, len(values)):
        total += values[i] - values[i - window]
        best = max(best, total)
    return best


async def analyse_rainfall(coords: Coordinates) -> tuple[RainfallProfile, SourceRecord]:
    settings = get_settings()
    # ERA5 lags real time by ~5 days; stop at the last complete year to keep
    # year-on-year comparisons honest.
    last_year = date.today().year - 1
    first_year = last_year - settings.rainfall_years + 1
    start = date(first_year, 1, 1)
    end = date(last_year, 12, 31)

    source = SourceRecord(
        key="rainfall",
        name=f"Daily rainfall {first_year}–{last_year} (ERA5 reanalysis)",
        provider="Open-Meteo Archive API",
        availability=Availability.OK,
        detail="",
        licence="CC BY 4.0 (Copernicus ERA5 via Open-Meteo)",
        url="https://open-meteo.com/en/docs/historical-weather-api",
        retrieved_at=utcnow(),
    )

    try:
        payload = await request_json(
            "GET",
            settings.open_meteo_archive_url,
            params={
                "latitude": f"{coords.lat:.4f}",
                "longitude": f"{coords.lng:.4f}",
                "start_date": start.isoformat(),
                "end_date": end.isoformat(),
                "daily": "precipitation_sum",
                "timezone": "auto",
            },
            provider="Open-Meteo rainfall archive",
        )
    except UpstreamUnavailable as exc:
        detail = "Rainfall archive unavailable; climate signals excluded from scoring."
        source.availability = Availability.UNAVAILABLE
        source.detail = str(exc)
        return RainfallProfile(availability=Availability.UNAVAILABLE, detail=detail), source

    daily = payload.get("daily", {})
    dates = daily.get("time", [])
    totals = daily.get("precipitation_sum", [])
    pairs = [
        (d, float(v))
        for d, v in zip(dates, totals)
        if v is not None
    ]
    if len(pairs) < 365 * 3:
        detail = "Rainfall record too short at this location to be dependable."
        source.availability = Availability.PARTIAL
        source.detail = detail
        return RainfallProfile(availability=Availability.PARTIAL, detail=detail), source

    by_year: dict[int, list[float]] = {}
    by_month: dict[int, list[float]] = {m: [] for m in range(1, 13)}
    for iso, value in pairs:
        day = date.fromisoformat(iso)
        by_year.setdefault(day.year, []).append(value)
        by_month[day.month].append(value)

    complete_years = {y: v for y, v in by_year.items() if len(v) >= 360}
    annual_totals = {y: round(sum(v), 1) for y, v in complete_years.items()}
    annual_series = [
        {"year": float(y), "total_mm": annual_totals[y], "max_1day_mm": round(max(complete_years[y]), 1)}
        for y in sorted(annual_totals)
    ]

    all_values = [v for _, v in pairs]
    heavy_per_year = {
        y: sum(1 for v in values if v >= 100.0) for y, values in complete_years.items()
    }

    monthly_means = [
        {
            "month": float(m),
            "label": MONTH_LABELS[m - 1],
            "mean_mm": round(sum(by_month[m]) / max(len(complete_years), 1), 1),
        }
        for m in range(1, 13)
    ]
    annual_mean = sum(annual_totals.values()) / len(annual_totals)
    # Wettest four consecutive months as a share of the year — the "monsoon
    # concentration" that determines whether drainage is sized for the peak.
    best_window = max(
        sum(monthly_means[(start_m + k) % 12]["mean_mm"] for k in range(4))
        for start_m in range(12)
    )

    profile = RainfallProfile(
        availability=Availability.OK,
        detail=f"{len(complete_years)} complete years of daily ERA5 rainfall.",
        years_covered=len(complete_years),
        first_year=min(annual_totals),
        last_year=max(annual_totals),
        mean_annual_mm=round(annual_mean, 1),
        wettest_year_mm=max(annual_totals.values()),
        max_1day_mm=round(max(all_values), 1),
        max_3day_mm=round(_rolling_max(all_values, 3), 1),
        days_above_100mm_per_year=round(
            sum(heavy_per_year.values()) / len(heavy_per_year), 2
        ),
        monsoon_share=round(best_window / max(annual_mean, 1), 3),
        annual_trend_mm_per_decade=round(
            _linear_trend([(float(y), t) for y, t in annual_totals.items()]) * 10, 1
        ),
        extreme_trend_events_per_decade=round(
            _linear_trend([(float(y), float(c)) for y, c in heavy_per_year.items()]) * 10, 2
        ),
        annual_series=annual_series,
        monthly_normals_mm=monthly_means,
    )
    source.detail = profile.detail
    return profile, source
