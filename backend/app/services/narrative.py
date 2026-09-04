"""The written half of the report.

The model is given the computed metrics and the raw measurements, and is asked
to explain them. It is not asked to score anything, and it is not given the
freedom to introduce facts: the prompt supplies the only permissible evidence,
and anything absent must be described as unavailable.

If OpenAI is not configured, or the call fails, the deterministic composer
below produces the same sections from the same evidence. The product never
degrades into silence, and it never fabricates.
"""

from __future__ import annotations

import json
import logging

from app.clients.http import request_json
from app.core.config import get_settings
from app.core.schemas import (
    Availability,
    FeatureBundle,
    Metric,
    Narrative,
)

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are the analyst who writes FloodFax property risk reports.
You are given measured geospatial evidence and pre-computed scores for one property.

Rules, in order of priority:
1. Never state a fact that is not in the evidence. If something is marked unavailable, say it is unavailable.
2. Never restate a score without explaining the mechanism behind it. The reader wants to know why.
3. Write for someone spending their savings, not for a scientist. Plain sentences, no jargon without a gloss, no hedging filler.
4. Do not recommend actions in these sections; recommendations are generated separately.
5. Never use the words "leverage", "robust", "cutting-edge", or "delve". Do not open with "This property".

Return only a JSON object with these string keys:
executive_summary (3-4 sentences), flood_intelligence (4-6 sentences),
terrain_and_drainage (3-5 sentences), climate_outlook (3-4 sentences),
infrastructure (2-4 sentences), and caveats (array of 2-4 short strings naming
what this analysis cannot see).
No markdown, no code fences, no preamble."""


def _evidence_payload(bundle: FeatureBundle, metrics: list[Metric]) -> dict:
    return {
        "location": {
            "label": bundle.location.label,
            "address": bundle.location.address,
            "coordinates": [
                round(bundle.location.coordinates.lat, 5),
                round(bundle.location.coordinates.lng, 5),
            ],
        },
        "scores": [
            {
                "key": m.key,
                "label": m.label,
                "score": m.score,
                "direction": m.direction.value,
                "band": m.band.value,
                "confidence": m.confidence,
                "computed_reasoning": m.reasoning,
            }
            for m in metrics
        ],
        "terrain": bundle.terrain.model_dump(exclude={"cross_section"}),
        "hydrology": bundle.hydrology.model_dump(),
        "built_environment": bundle.built.model_dump(),
        "rainfall": bundle.rainfall.model_dump(
            exclude={"annual_series", "monthly_normals_mm"}
        ),
        "satellite": bundle.satellite.model_dump(),
        "unavailable_sources": [
            s.name for s in bundle.sources if s.availability is Availability.UNAVAILABLE
        ],
    }


async def _call_openai(payload: dict) -> dict | None:
    settings = get_settings()
    body = {
        "model": settings.openai_model,
        "input": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": "Evidence for one property:\n"
                + json.dumps(payload, separators=(",", ":")),
            },
        ],
        "reasoning": {"effort": settings.openai_reasoning_effort},
    }
    response = await request_json(
        "POST",
        f"{settings.openai_base_url}/responses",
        data=json.dumps(body),
        headers={
            "Authorization": f"Bearer {settings.openai_api_key}",
            "Content-Type": "application/json",
        },
        provider="OpenAI Responses API",
        attempts=2,
        use_cache=False,
    )

    text = response.get("output_text")
    if not text:
        chunks: list[str] = []
        for item in response.get("output", []):
            for block in item.get("content", []) or []:
                if block.get("type") in {"output_text", "text"} and block.get("text"):
                    chunks.append(block["text"])
        text = "\n".join(chunks)
    if not text:
        return None

    cleaned = text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    return json.loads(cleaned)


def compose_deterministic(bundle: FeatureBundle, metrics: list[Metric]) -> Narrative:
    lookup = {m.key: m for m in metrics}
    flood = lookup["flood_risk"]
    terrain, hydro, built, rain, sat = (
        bundle.terrain,
        bundle.hydrology,
        bundle.built,
        bundle.rainfall,
        bundle.satellite,
    )
    place = bundle.location.label

    summary = (
        f"{place} carries a flood risk of {flood.score:.0f} out of 100 — {flood.band.value} "
        f"exposure — assessed at {flood.confidence:.0%} confidence. "
        f"{flood.headline}. "
    )
    investment = lookup.get("investment_score")
    if investment:
        summary += (
            f"Across every environmental factor measured here the site stands at "
            f"{investment.score:.0f} out of 100. "
        )
    summary += "Every figure below is traceable to a named dataset listed in the references."

    flood_text = flood.reasoning

    if terrain.availability is Availability.OK:
        terrain_text = (
            f"The parcel sits at {terrain.elevation_m:.1f} m above sea level, "
            f"{terrain.relative_elevation_m:+.1f} m against the average of the "
            f"{2 * terrain.grid_spacing_m * 5:.0f} m window sampled around it. Ground falls "
            f"{terrain.slope_percent:.1f}% toward the {terrain.drainage_bearing}, with "
            f"{terrain.downhill_drop_m:.1f} m of fall available before the local low point. "
        )
        if (terrain.depression_index or 0) > 0.4:
            terrain_text += (
                "Higher ground surrounds the site on most sides, which is the signature of a "
                "shallow basin: runoff arrives from the perimeter and leaves slowly. "
            )
    else:
        terrain_text = f"Terrain analysis is unavailable for this location. {terrain.detail} "

    if built.availability is Availability.OK:
        terrain_text += (
            f"Around {built.impervious_fraction:.0%} of the immediate neighbourhood is sealed "
            f"surface, and {hydro.stormwater_drain_count or 0} stormwater channels are mapped "
            "within 2 km."
        )

    if rain.availability is Availability.OK:
        climate_text = (
            f"Across {rain.years_covered} years of daily record ({rain.first_year}–{rain.last_year}), "
            f"the site averages {rain.mean_annual_mm:.0f} mm a year, with a wettest recorded day of "
            f"{rain.max_1day_mm:.0f} mm and a wettest three-day spell of {rain.max_3day_mm:.0f} mm. "
            f"Annual totals are trending {rain.annual_trend_mm_per_decade:+.0f} mm per decade and "
            f"days above 100 mm are trending {rain.extreme_trend_events_per_decade:+.2f} per decade. "
            "These are observed trends in the reanalysis record rather than climate projections."
        )
    else:
        climate_text = f"Rainfall history is unavailable here. {rain.detail}"

    if built.availability is Availability.OK:
        infra_text = (
            f"{built.building_count} buildings and {(built.road_length_m or 0) / 1000:.1f} km of road "
            "are mapped within 500 m"
            + (
                f", with the nearest arterial road {built.primary_road_distance_m:.0f} m away."
                if built.primary_road_distance_m
                else ", with no arterial road inside the sampling window."
            )
            + " Access during heavy rain depends on that approach as much as on the plot itself."
        )
    else:
        infra_text = f"Infrastructure data is unavailable here. {built.detail}"

    caveats = [
        "Elevation is sampled at roughly 30 m resolution and cannot see plot-level grading, "
        "kerb heights or a blocked culvert.",
        "OpenStreetMap coverage varies by region; an unmapped drain or tank is not an absent one.",
    ]
    if sat.availability is not Availability.OK:
        caveats.append("No satellite water history was retrieved for this location.")
    caveats.append(
        "Municipal flood records and resident reports are not integrated in this deployment."
    )

    return Narrative(
        generated_by="deterministic",
        model=None,
        executive_summary=summary,
        flood_intelligence=flood_text,
        terrain_and_drainage=terrain_text,
        climate_outlook=climate_text,
        infrastructure=infra_text,
        caveats=caveats,
    )


async def build_narrative(bundle: FeatureBundle, metrics: list[Metric]) -> Narrative:
    settings = get_settings()
    fallback = compose_deterministic(bundle, metrics)
    if not settings.openai_enabled:
        return fallback

    try:
        parsed = await _call_openai(_evidence_payload(bundle, metrics))
    except Exception as exc:  # noqa: BLE001 - narrative must never break the report
        logger.warning("Narrative generation failed, using deterministic composer: %s", exc)
        return fallback

    if not isinstance(parsed, dict):
        return fallback

    required = (
        "executive_summary",
        "flood_intelligence",
        "terrain_and_drainage",
        "climate_outlook",
        "infrastructure",
    )
    if any(not isinstance(parsed.get(k), str) or not parsed.get(k) for k in required):
        logger.warning("Narrative response missing sections; using deterministic composer")
        return fallback

    caveats = parsed.get("caveats") or fallback.caveats
    if not isinstance(caveats, list):
        caveats = fallback.caveats

    return Narrative(
        generated_by="openai",
        model=settings.openai_model,
        executive_summary=parsed["executive_summary"],
        flood_intelligence=parsed["flood_intelligence"],
        terrain_and_drainage=parsed["terrain_and_drainage"],
        climate_outlook=parsed["climate_outlook"],
        infrastructure=parsed["infrastructure"],
        caveats=[str(c) for c in caveats][:5],
    )
