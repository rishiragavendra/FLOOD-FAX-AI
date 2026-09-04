"""Recommendations.

Each recommendation is triggered by a specific measured condition and carries
the rationale that fired it, so a buyer can check the reasoning rather than
trust the list. Generic advice that would apply to any property anywhere is
deliberately excluded.
"""

from __future__ import annotations

from app.core.schemas import (
    Availability,
    FeatureBundle,
    Metric,
    Recommendation,
)


def build_recommendations(
    bundle: FeatureBundle, flood: Metric, metrics: list[Metric]
) -> list[Recommendation]:
    lookup = {m.key: m for m in metrics}
    terrain, hydro, built, rain = bundle.terrain, bundle.hydrology, bundle.built, bundle.rainfall
    out: list[Recommendation] = []

    if flood.score >= 60:
        out.append(
            Recommendation(
                title="Visit during the wettest month before you commit",
                detail=(
                    "Walk the plot and the approach road during heavy rain, and photograph "
                    "water levels against the plinth. Ask three immediate neighbours how high "
                    "water reached in the worst year they remember."
                ),
                priority="critical",
                rationale=f"Flood risk scores {flood.score:.0f}/100 — {flood.headline.lower()}.",
            )
        )

    if (terrain.relative_elevation_m or 0) < -1.0 and terrain.availability is Availability.OK:
        out.append(
            Recommendation(
                title="Price in raised plinth and site grading",
                detail=(
                    f"The parcel sits {abs(terrain.relative_elevation_m):.1f} m below its "
                    "surroundings. A raised plinth, a perimeter cut-off drain and graded fall "
                    "away from the structure are the standard corrections; get them quoted "
                    "before you negotiate."
                ),
                priority="critical",
                rationale="Terrain sampling shows the site is a local low point.",
            )
        )

    if (terrain.slope_percent or 99) < 0.8 and terrain.availability is Availability.OK:
        out.append(
            Recommendation(
                title="Confirm there is somewhere for water to go",
                detail=(
                    f"Ground gradient is {terrain.slope_percent:.1f}% — close to flat. Ask the "
                    "local body for the stormwater layout and check that the outfall the plot "
                    "drains to is below plot level and actually functioning."
                ),
                priority="important",
                rationale="Flat ground relies entirely on built drainage rather than gravity.",
            )
        )

    nearest = min(
        [d for d in (hydro.nearest_river_m, hydro.nearest_waterbody_m) if d is not None],
        default=None,
    )
    if nearest is not None and nearest < 500:
        feature = hydro.features[0] if hydro.features else None
        name = f" ({feature.name})" if feature and feature.name else ""
        out.append(
            Recommendation(
                title="Check the water body's regulatory buffer",
                detail=(
                    f"Open water{name} lies {nearest:.0f} m away. Many jurisdictions restrict "
                    "construction within a set distance of a watercourse or tank boundary. "
                    "Verify the plot falls outside the notified buffer and that the survey "
                    "boundary has not encroached on it."
                ),
                priority="critical" if nearest < 200 else "important",
                rationale=f"Nearest mapped water feature is {nearest:.0f} m from the parcel.",
            )
        )

    if (built.impervious_fraction or 0) > 0.45:
        out.append(
            Recommendation(
                title="Budget for rainwater harvesting sized to the peak",
                detail=(
                    f"Roughly {built.impervious_fraction:.0%} of the neighbourhood is sealed, so "
                    "runoff arrives fast. A recharge pit and storage sized against the "
                    f"{rain.max_1day_mm:.0f} mm single-day maximum on record reduces both your "
                    "runoff and your dependence on the municipal network."
                    if rain.max_1day_mm
                    else "A recharge pit sized against local peak rainfall reduces runoff."
                ),
                priority="advisory",
                rationale="High imperviousness converts rainfall into surface runoff.",
            )
        )

    access = lookup.get("road_access")
    if access and access.score < 55:
        out.append(
            Recommendation(
                title="Test the approach road, not just the plot",
                detail=(
                    "Drive the full route from the arterial road to the gate during a downpour. "
                    "Properties that stay dry are still cut off when the last 200 m floods."
                ),
                priority="important",
                rationale=f"Wet-weather access scores {access.score:.0f}/100.",
            )
        )

    climate = lookup.get("climate_risk")
    if climate and (rain.extreme_trend_events_per_decade or 0) > 0.15:
        out.append(
            Recommendation(
                title="Assume the next 20 years are wetter than the last 20",
                detail=(
                    "Heavy-rain days here are trending "
                    f"{rain.extreme_trend_events_per_decade:+.2f} per decade. Specify drainage "
                    "and plinth height against the record maximum, not the recent average, and "
                    "revisit flood cover at each renewal."
                ),
                priority="important",
                rationale="The observed extreme-rainfall trend at this location is positive.",
            )
        )

    insurance = lookup.get("insurance_risk")
    if insurance and insurance.score >= 50:
        out.append(
            Recommendation(
                title="Get a flood quote in writing before the advance payment",
                detail=(
                    "Ask two insurers for flood cover on this exact address and compare the "
                    "excess. An unusually high excess is the market telling you something the "
                    "listing did not."
                ),
                priority="important",
                rationale=f"Insurance risk scores {insurance.score:.0f}/100.",
            )
        )

    if bundle.satellite.availability is not Availability.OK:
        out.append(
            Recommendation(
                title="Commission a satellite water history for this parcel",
                detail=(
                    "This report scored flooding from terrain, hydrology and rainfall. A "
                    "multi-year Sentinel-2 water-recurrence check is the strongest single piece "
                    "of evidence available and is worth adding before a large purchase."
                ),
                priority="advisory",
                rationale=bundle.satellite.detail,
            )
        )

    if flood.score < 30 and not out:
        out.append(
            Recommendation(
                title="Keep the routine checks, skip the flood remediation",
                detail=(
                    "Nothing in the terrain, hydrology or rainfall record flags this site for "
                    "water risk. Spend your diligence budget on title, approvals and structure "
                    "instead."
                ),
                priority="advisory",
                rationale=f"Flood risk scores {flood.score:.0f}/100 with confidence {flood.confidence:.0%}.",
            )
        )

    priority_order = {"critical": 0, "important": 1, "advisory": 2}
    out.sort(key=lambda r: priority_order[r.priority])
    return out[:7]
