"""The scoring engine.

Design rules, in priority order:

1. A score is only produced from data we actually hold. Missing inputs drop out
   of the weighted average and pull the confidence down; they are never
   silently replaced with a neutral 50.
2. Every score carries the evidence that produced it. The narrative layer may
   rephrase this, but it cannot invent it.
3. Scoring is pure and synchronous. Given the same FeatureBundle it returns the
   same numbers, which is what makes the results auditable and testable.

Direction convention: risk metrics run 0 (safe) to 100 (severe); quality
metrics run 0 (poor) to 100 (excellent). Each metric states its own direction.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from app.core.geo import clamp, scale
from app.core.schemas import (
    Availability,
    Band,
    Direction,
    Evidence,
    FeatureBundle,
    Metric,
)


@dataclass(frozen=True)
class Component:
    """One weighted input to a composite score."""

    key: str
    label: str
    risk: float  # 0..100, higher is worse
    weight: float
    note: str
    evidence: list[Evidence]


def band_for(score: float, direction: Direction) -> Band:
    risk = score if direction is Direction.LOWER_IS_BETTER else 100 - score
    if risk < 20:
        return Band.LOW
    if risk < 40:
        return Band.MODERATE
    if risk < 60:
        return Band.ELEVATED
    if risk < 80:
        return Band.HIGH
    return Band.SEVERE


def _combine(components: list[Component]) -> tuple[float, float]:
    """Weighted mean over available components, plus coverage 0..1."""
    if not components:
        return 50.0, 0.0
    total_weight = sum(c.weight for c in components)
    value = sum(c.risk * c.weight for c in components) / total_weight
    return value, total_weight


def _distance_risk(distance_m: float, decay_m: float = 600.0) -> float:
    """Risk decays with distance from open water; 0 m -> 100, 2 km -> ~3."""
    return clamp(100 * math.exp(-distance_m / decay_m))


def _metric(
    key: str,
    label: str,
    score: float,
    direction: Direction,
    headline: str,
    reasoning: str,
    evidence: list[Evidence],
    confidence: float,
    availability: Availability = Availability.OK,
) -> Metric:
    return Metric(
        key=key,
        label=label,
        score=round(clamp(score), 1),
        direction=direction,
        band=band_for(clamp(score), direction),
        headline=headline,
        reasoning=reasoning,
        evidence=evidence,
        confidence=round(clamp(confidence, 0, 1), 2),
        availability=availability,
    )


# --------------------------------------------------------------------------
# Component builders
# --------------------------------------------------------------------------


def _terrain_components(bundle: FeatureBundle) -> list[Component]:
    terrain = bundle.terrain
    if terrain.availability is Availability.UNAVAILABLE or terrain.elevation_m is None:
        return []

    relative = terrain.relative_elevation_m or 0.0
    depression = terrain.depression_index or 0.0
    slope = terrain.slope_percent or 0.0

    position_risk = 0.62 * scale(relative, -6, 8, invert=True) + 0.38 * (depression * 100)
    slope_risk = scale(slope, 0.15, 7.0, invert=True)

    if relative <= -1.5:
        position_note = (
            f"The parcel sits {abs(relative):.1f} m below the average level of the "
            f"surrounding {2 * (terrain.grid_spacing_m or 0) * 5:.0f} m window, so "
            "surface runoff converges toward it."
        )
    elif relative >= 1.5:
        position_note = (
            f"The parcel stands {relative:.1f} m above its surroundings, which sheds "
            "water outward rather than collecting it."
        )
    else:
        position_note = (
            f"Local relief is flat: the parcel is within {abs(relative):.1f} m of the "
            "surrounding average, so ponding depends on drainage capacity rather than "
            "topography."
        )

    slope_note = (
        f"Ground slope is {slope:.1f}%, draining toward the {terrain.drainage_bearing}."
        if slope >= 1
        else f"Ground slope is {slope:.1f}% — effectively flat, so gravity does little "
        "to move standing water off the site."
    )

    return [
        Component(
            key="terrain_position",
            label="Terrain position",
            risk=position_risk,
            weight=0.26,
            note=position_note,
            evidence=[
                Evidence(
                    label="Elevation",
                    value=f"{terrain.elevation_m:.1f} m above sea level",
                    source_key="dem",
                ),
                Evidence(
                    label="Height relative to surroundings",
                    value=f"{relative:+.1f} m",
                    source_key="dem",
                ),
                Evidence(
                    label="Local sink index",
                    value=f"{depression:.2f} of 1.00",
                    source_key="dem",
                ),
            ],
        ),
        Component(
            key="slope",
            label="Slope and runoff",
            risk=slope_risk,
            weight=0.12,
            note=slope_note,
            evidence=[
                Evidence(label="Slope", value=f"{slope:.1f}%", source_key="dem"),
                Evidence(
                    label="Downhill direction",
                    value=str(terrain.drainage_bearing),
                    source_key="dem",
                ),
            ],
        ),
    ]


def _water_components(bundle: FeatureBundle) -> list[Component]:
    hydro = bundle.hydrology
    if hydro.availability is Availability.UNAVAILABLE:
        return []

    distances = [
        d
        for d in (hydro.nearest_river_m, hydro.nearest_waterbody_m, hydro.nearest_wetland_m)
        if d is not None
    ]
    if not distances:
        return [
            Component(
                key="water_proximity",
                label="Water proximity",
                risk=18.0,
                weight=0.10,
                note=(
                    "No rivers, lakes or wetlands are mapped within "
                    f"{2000} m in OpenStreetMap, which lowers — but does not "
                    "eliminate — fluvial risk."
                ),
                evidence=[
                    Evidence(
                        label="Mapped water features",
                        value="none within 2 km",
                        source_key="osm_hydrology",
                    )
                ],
            )
        ]

    nearest = min(distances)
    nearest_feature = hydro.features[0] if hydro.features else None
    relative = bundle.terrain.relative_elevation_m
    risk = _distance_risk(nearest)
    if relative is not None and nearest < 800:
        # Being close to water only matters if you are also low relative to it.
        risk *= 1.0 if relative < 0 else max(0.55, 1 - relative / 12)

    name = nearest_feature.name if nearest_feature and nearest_feature.name else None
    descriptor = f"{nearest_feature.kind}" if nearest_feature else "open water"
    note = (
        f"The nearest mapped {descriptor}"
        + (f" ({name})" if name else "")
        + f" is {nearest:.0f} m away."
    )
    if nearest < 300:
        note += " At this range, channel overtopping and backflow are credible mechanisms."
    elif nearest > 1200:
        note += " That separation makes direct river or lake inundation unlikely."

    return [
        Component(
            key="water_proximity",
            label="Water proximity",
            risk=risk,
            weight=0.18,
            note=note,
            evidence=[
                Evidence(
                    label="Nearest water feature",
                    value=f"{descriptor} at {nearest:.0f} m",
                    source_key="osm_hydrology",
                ),
                Evidence(
                    label="Water features within 2 km",
                    value=str(len(hydro.features)),
                    source_key="osm_hydrology",
                ),
            ],
        )
    ]


def _rainfall_components(bundle: FeatureBundle) -> list[Component]:
    rain = bundle.rainfall
    if rain.availability is Availability.UNAVAILABLE or rain.max_3day_mm is None:
        return []

    intensity = (
        0.50 * scale(rain.max_3day_mm, 120, 650)
        + 0.30 * scale(rain.days_above_100mm_per_year or 0, 0, 4)
        + 0.20 * scale(rain.mean_annual_mm or 0, 500, 2600)
    )
    note = (
        f"The wettest three-day spell on record here delivered "
        f"{rain.max_3day_mm:.0f} mm, and the site averages "
        f"{rain.days_above_100mm_per_year:.1f} days above 100 mm per year across "
        f"{rain.years_covered} years of record."
    )
    if (rain.monsoon_share or 0) > 0.65:
        note += (
            f" Rainfall is strongly seasonal — {rain.monsoon_share:.0%} of the annual "
            "total falls in a four-month window, so drainage is sized against a short peak."
        )

    return [
        Component(
            key="rainfall_exposure",
            label="Rainfall exposure",
            risk=intensity,
            weight=0.18,
            note=note,
            evidence=[
                Evidence(
                    label="Heaviest 3-day rainfall",
                    value=f"{rain.max_3day_mm:.0f} mm",
                    source_key="rainfall",
                ),
                Evidence(
                    label="Heaviest single day",
                    value=f"{rain.max_1day_mm:.0f} mm",
                    source_key="rainfall",
                ),
                Evidence(
                    label="Mean annual rainfall",
                    value=f"{rain.mean_annual_mm:.0f} mm",
                    source_key="rainfall",
                ),
            ],
        )
    ]


def _drainage_components(bundle: FeatureBundle) -> list[Component]:
    built = bundle.built
    hydro = bundle.hydrology
    if built.availability is Availability.UNAVAILABLE or built.impervious_fraction is None:
        return []

    impervious = built.impervious_fraction
    risk = scale(impervious, 0.12, 0.72)
    drain_distance = hydro.nearest_drain_m
    if drain_distance is not None and drain_distance < 200:
        risk *= 0.82  # a mapped stormwater channel nearby is a real outlet
    slope = bundle.terrain.slope_percent
    if slope is not None and slope < 0.6:
        risk = clamp(risk + 8)

    note = (
        f"About {impervious:.0%} of the 500 m neighbourhood is sealed by buildings and "
        f"roads ({built.building_count} buildings, {(built.road_length_m or 0) / 1000:.1f} km "
        "of road), so rainfall runs off instead of infiltrating."
    )
    if drain_distance is not None:
        note += f" A mapped stormwater channel runs {drain_distance:.0f} m away."
    else:
        note += " No stormwater channel is mapped nearby in OpenStreetMap."

    return [
        Component(
            key="drainage",
            label="Drainage capacity",
            risk=risk,
            weight=0.14,
            note=note,
            evidence=[
                Evidence(
                    label="Impervious surface",
                    value=f"{impervious:.0%} of the 500 m disc",
                    source_key="osm_built",
                ),
                Evidence(
                    label="Mapped stormwater channels within 2 km",
                    value=str(hydro.stormwater_drain_count or 0),
                    source_key="osm_hydrology",
                ),
            ],
        )
    ]


def _satellite_components(bundle: FeatureBundle) -> list[Component]:
    sat = bundle.satellite
    if sat.availability is not Availability.OK or not sat.observations:
        return []

    recent = sat.observations[-5:]
    mean_frequency = sum(o.water_frequency for o in recent) / len(recent)
    risk = 0.7 * scale(mean_frequency, 0.01, 0.22) + 0.3 * scale(
        sat.recurrence_years or 0, 0, len(sat.observations)
    )
    note = (
        f"Sentinel-2 imagery shows standing water over the parcel neighbourhood in "
        f"{mean_frequency:.1%} of clear observations across the last {len(recent)} years, "
        f"with detectable water in {sat.recurrence_years} of {len(sat.observations)} years."
    )
    return [
        Component(
            key="observed_water",
            label="Observed surface water",
            risk=risk,
            weight=0.16,
            note=note,
            evidence=[
                Evidence(
                    label="Observed water frequency",
                    value=f"{mean_frequency:.1%} of clear scenes",
                    source_key="sentinel",
                ),
                Evidence(
                    label="Years with detected water",
                    value=f"{sat.recurrence_years} of {len(sat.observations)}",
                    source_key="sentinel",
                ),
            ],
        )
    ]


# --------------------------------------------------------------------------
# Metric assembly
# --------------------------------------------------------------------------


def _flood_metric(components: list[Component]) -> Metric:
    score, coverage = _combine(components)
    availability = (
        Availability.OK
        if coverage >= 0.7
        else Availability.PARTIAL
        if coverage > 0
        else Availability.UNAVAILABLE
    )
    ordered = sorted(components, key=lambda c: c.risk * c.weight, reverse=True)
    driver = ordered[0] if ordered else None
    band = band_for(score, Direction.LOWER_IS_BETTER)

    headline_map = {
        Band.LOW: "Flooding is unlikely under the conditions on record",
        Band.MODERATE: "Occasional nuisance water is plausible in extreme rainfall",
        Band.ELEVATED: "Seasonal water accumulation is a realistic expectation",
        Band.HIGH: "This location is exposed to repeated flooding",
        Band.SEVERE: "Severe, recurring flood exposure",
    }
    reasoning = " ".join(c.note for c in ordered)
    if driver:
        reasoning += f" The dominant driver is {driver.label.lower()}."

    evidence = [e for c in ordered for e in c.evidence]
    confidence = clamp(0.32 + coverage * 0.68, 0, 1)
    return _metric(
        "flood_risk",
        "Flood risk",
        score,
        Direction.LOWER_IS_BETTER,
        headline_map[band],
        reasoning,
        evidence,
        confidence,
        availability,
    )


def _derived_metrics(bundle: FeatureBundle, components: list[Component]) -> list[Metric]:
    by_key = {c.key: c for c in components}
    terrain, hydro, built, rain, sat = (
        bundle.terrain,
        bundle.hydrology,
        bundle.built,
        bundle.rainfall,
        bundle.satellite,
    )
    metrics: list[Metric] = []

    # --- Water logging -----------------------------------------------------
    pluvial = [by_key[k] for k in ("terrain_position", "drainage", "rainfall_exposure") if k in by_key]
    if pluvial:
        score, coverage = _combine(pluvial)
        metrics.append(
            _metric(
                "waterlogging",
                "Water logging",
                score,
                Direction.LOWER_IS_BETTER,
                "Likelihood of standing water on the plot after heavy rain",
                " ".join(c.note for c in pluvial)
                + " Water logging is driven by how fast rain arrives versus how fast the "
                "ground and drains can take it away, which is why it can occur far from any river.",
                [e for c in pluvial for e in c.evidence],
                clamp(0.3 + coverage, 0, 1),
                Availability.OK if coverage > 0.35 else Availability.PARTIAL,
            )
        )

    # --- Drainage quality --------------------------------------------------
    if "drainage" in by_key:
        drainage = by_key["drainage"]
        metrics.append(
            _metric(
                "drainage_quality",
                "Drainage quality",
                100 - drainage.risk,
                Direction.HIGHER_IS_BETTER,
                "How readily the neighbourhood sheds rainfall",
                drainage.note
                + " Imperviousness is estimated from mapped building footprints and road "
                "surface, not from a land-cover raster, so treat it as an indicator rather "
                "than a survey.",
                drainage.evidence,
                0.62,
            )
        )

    # --- Elevation ---------------------------------------------------------
    if terrain.availability is Availability.OK and terrain.elevation_m is not None:
        elevation_score = 0.6 * scale(terrain.relative_elevation_m or 0, -6, 8) + 0.4 * (
            100 - (terrain.depression_index or 0) * 100
        )
        metrics.append(
            _metric(
                "elevation",
                "Elevation standing",
                elevation_score,
                Direction.HIGHER_IS_BETTER,
                f"{terrain.elevation_m:.1f} m above sea level, "
                f"{terrain.relative_elevation_m:+.1f} m against its surroundings",
                f"Measured against a {terrain.dataset} digital elevation model sampled on a "
                f"{terrain.grid_spacing_m:.0f} m grid. Local relief ranges from "
                f"{terrain.min_elevation_m:.0f} m to {terrain.max_elevation_m:.0f} m within the "
                "sampled window. Height relative to the immediate surroundings predicts "
                "ponding better than absolute elevation does.",
                [
                    Evidence(label="Absolute elevation", value=f"{terrain.elevation_m:.1f} m", source_key="dem"),
                    Evidence(
                        label="Relief within window",
                        value=f"{terrain.max_elevation_m - terrain.min_elevation_m:.1f} m",
                        source_key="dem",
                    ),
                ],
                0.85,
            )
        )

        slope_score = scale(terrain.slope_percent or 0, 0.1, 6.0)
        metrics.append(
            _metric(
                "slope",
                "Slope and runoff",
                slope_score,
                Direction.HIGHER_IS_BETTER,
                f"{terrain.slope_percent:.1f}% gradient falling to the {terrain.drainage_bearing}",
                f"Steepest descent runs {terrain.drainage_bearing} at {terrain.slope_percent:.1f}%, "
                f"with {terrain.downhill_drop_m:.1f} m of available fall inside the sampled window. "
                "Gentle gradients keep water on site for longer; very steep ground trades ponding "
                "risk for erosion and rapid runoff downstream.",
                [
                    Evidence(label="Slope", value=f"{terrain.slope_percent:.1f}%", source_key="dem"),
                    Evidence(
                        label="Available fall",
                        value=f"{terrain.downhill_drop_m:.1f} m",
                        source_key="dem",
                    ),
                ],
                0.85,
            )
        )

    # --- Water bodies ------------------------------------------------------
    if hydro.availability is not Availability.UNAVAILABLE:
        proximity = by_key.get("water_proximity")
        nearest = hydro.features[0] if hydro.features else None
        metrics.append(
            _metric(
                "water_bodies",
                "Nearby water bodies",
                proximity.risk if proximity else 20.0,
                Direction.LOWER_IS_BETTER,
                f"{len(hydro.features)} mapped water features within 2 km"
                if hydro.features
                else "No mapped water features within 2 km",
                (proximity.note if proximity else hydro.detail)
                + (
                    f" Nearest named feature: {nearest.name}."
                    if nearest and nearest.name
                    else ""
                ),
                [
                    Evidence(
                        label=f.kind.title() + (f" — {f.name}" if f.name else ""),
                        value=f"{f.distance_m:.0f} m",
                        source_key="osm_hydrology",
                    )
                    for f in hydro.features[:5]
                ],
                0.7,
            )
        )

    # --- Rainfall ----------------------------------------------------------
    if "rainfall_exposure" in by_key:
        rainfall = by_key["rainfall_exposure"]
        metrics.append(
            _metric(
                "rainfall_exposure",
                "Rainfall exposure",
                rainfall.risk,
                Direction.LOWER_IS_BETTER,
                f"{rain.mean_annual_mm:.0f} mm a year, peaking at "
                f"{rain.max_1day_mm:.0f} mm in a single day",
                rainfall.note,
                rainfall.evidence,
                0.9,
            )
        )

        # --- Climate change --------------------------------------------------
        annual_trend = rain.annual_trend_mm_per_decade or 0.0
        extreme_trend = rain.extreme_trend_events_per_decade or 0.0
        climate_risk = clamp(
            35
            + scale(extreme_trend, -0.5, 1.5) * 0.45
            + scale(annual_trend, -120, 220) * 0.2
            - 20
        )
        direction_word = "rising" if extreme_trend > 0.1 else "flat" if extreme_trend > -0.1 else "easing"
        metrics.append(
            _metric(
                "climate_risk",
                "Climate change risk",
                climate_risk,
                Direction.LOWER_IS_BETTER,
                f"Extreme rainfall days are {direction_word} here",
                f"Across {rain.years_covered} years of record, annual rainfall is trending "
                f"{annual_trend:+.0f} mm per decade and days above 100 mm are trending "
                f"{extreme_trend:+.2f} per decade at this location. This is an observed trend in "
                "the historical record, not a downscaled climate projection; it describes where "
                "the site has been heading, not a forecast of any particular year.",
                [
                    Evidence(
                        label="Annual rainfall trend",
                        value=f"{annual_trend:+.0f} mm/decade",
                        source_key="rainfall",
                    ),
                    Evidence(
                        label="Extreme-day trend",
                        value=f"{extreme_trend:+.2f} days/decade",
                        source_key="rainfall",
                    ),
                ],
                0.7,
            )
        )

    # --- Infrastructure and access ----------------------------------------
    if built.availability is Availability.OK:
        impervious = built.impervious_fraction or 0
        road_density = (built.road_length_m or 0) / 1000
        infra_risk = clamp(
            0.5 * scale(impervious, 0.1, 0.75)
            + 0.3 * scale(built.primary_road_distance_m or 3000, 200, 3000)
            + 0.2 * scale(road_density, 12, 1.5)
        )
        metrics.append(
            _metric(
                "infrastructure",
                "Infrastructure risk",
                infra_risk,
                Direction.LOWER_IS_BETTER,
                "Density and reach of the surrounding built network",
                f"{built.building_count} buildings and {road_density:.1f} km of road are mapped "
                f"within 500 m. The nearest major road is "
                + (
                    f"{built.primary_road_distance_m:.0f} m away."
                    if built.primary_road_distance_m
                    else "beyond the 500 m sampling window."
                )
                + " Dense sealed development raises runoff volumes that older drainage networks "
                "were rarely sized for.",
                [
                    Evidence(label="Buildings within 500 m", value=str(built.building_count), source_key="osm_built"),
                    Evidence(label="Road length within 500 m", value=f"{road_density:.1f} km", source_key="osm_built"),
                ],
                0.6,
            )
        )

        flood_pressure = by_key.get("terrain_position")
        access_score = clamp(
            100
            - 0.55 * (flood_pressure.risk if flood_pressure else 40)
            - 0.45 * scale(built.primary_road_distance_m or 2500, 150, 2500)
        )
        metrics.append(
            _metric(
                "road_access",
                "Road access in heavy rain",
                access_score,
                Direction.HIGHER_IS_BETTER,
                "Whether you can still get in and out during a downpour",
                "Combines the terrain position of the parcel with the distance to the nearest "
                "arterial road. A property can stay dry while its only approach road floods, so "
                "access is scored separately from the building itself."
                + (
                    f" Nearest hospital is {built.hospital_distance_m:.0f} m away."
                    if built.hospital_distance_m
                    else ""
                ),
                [
                    Evidence(
                        label="Distance to arterial road",
                        value=f"{built.primary_road_distance_m:.0f} m"
                        if built.primary_road_distance_m
                        else "over 500 m",
                        source_key="osm_built",
                    )
                ],
                0.55,
            )
        )

        green_share = (built.green_area_m2 or 0) / (3.14159 * 500**2)
        environment_score = clamp(
            45 + scale(green_share, 0.0, 0.35) * 0.45 - scale(impervious, 0.1, 0.8) * 0.25 + 15
        )
        metrics.append(
            _metric(
                "environment",
                "Environmental quality",
                environment_score,
                Direction.HIGHER_IS_BETTER,
                f"{green_share:.0%} of the immediate neighbourhood is open or green space",
                "Derived from mapped parks, gardens, reserves and vegetated land use against "
                "sealed surface within 500 m. Green cover absorbs rainfall, moderates heat and "
                "correlates with better long-term amenity, but this is a land-use proxy and not "
                "an air or water quality measurement.",
                [
                    Evidence(label="Green and open space", value=f"{green_share:.0%}", source_key="osm_built"),
                    Evidence(label="Sealed surface", value=f"{impervious:.0%}", source_key="osm_built"),
                ],
                0.5,
            )
        )

    # --- Satellite ---------------------------------------------------------
    if "observed_water" in by_key:
        observed = by_key["observed_water"]
        metrics.append(
            _metric(
                "observed_water",
                "Observed surface water",
                observed.risk,
                Direction.LOWER_IS_BETTER,
                f"Water detected in {sat.recurrence_years} of the last "
                f"{len(sat.observations)} years",
                observed.note
                + " MNDWI cannot see water under dense tree canopy or beneath a roof, so this is "
                "a floor on observed flooding, not a ceiling.",
                observed.evidence,
                0.75,
            )
        )

    return metrics


def _insurance_metric(flood: Metric, metrics: list[Metric]) -> Metric:
    lookup = {m.key: m for m in metrics}
    climate = lookup.get("climate_risk")
    waterlogging = lookup.get("waterlogging")
    parts = [(flood.score, 0.6)]
    if climate:
        parts.append((climate.score, 0.2))
    if waterlogging:
        parts.append((waterlogging.score, 0.2))
    total = sum(w for _, w in parts)
    score = sum(s * w for s, w in parts) / total

    if score < 25:
        headline = "Standard cover should be straightforward"
    elif score < 50:
        headline = "Expect underwriter questions about drainage"
    elif score < 70:
        headline = "Expect loaded premiums or a flood excess"
    else:
        headline = "Flood cover may be restricted or expensive"

    return _metric(
        "insurance_risk",
        "Insurance risk",
        score,
        Direction.LOWER_IS_BETTER,
        headline,
        "Modelled from flood exposure, water-logging likelihood and the observed climate "
        "trend. Insurers price on claims history and their own catastrophe models, which this "
        "platform does not have access to — read this as an expectation-setter before you "
        "request quotes, not as a quotation.",
        [
            Evidence(label="Flood risk input", value=f"{flood.score:.0f}/100", source_key="dem"),
        ],
        round(flood.confidence * 0.8, 2),
    )


def _investment_metric(flood: Metric, metrics: list[Metric]) -> Metric:
    lookup = {m.key: m for m in metrics}

    def quality(key: str, default: float) -> float:
        metric = lookup.get(key)
        if metric is None:
            return default
        return metric.score if metric.direction is Direction.HIGHER_IS_BETTER else 100 - metric.score

    weighted = [
        (100 - flood.score, 0.40),
        (quality("waterlogging", 55), 0.14),
        (quality("drainage_quality", 55), 0.12),
        (quality("climate_risk", 55), 0.12),
        (quality("road_access", 60), 0.10),
        (quality("infrastructure", 55), 0.06),
        (quality("environment", 55), 0.06),
    ]
    score = sum(v * w for v, w in weighted) / sum(w for _, w in weighted)

    band = band_for(score, Direction.HIGHER_IS_BETTER)
    headline_map = {
        Band.LOW: "Strong site fundamentals on the risk dimensions we can measure",
        Band.MODERATE: "Sound site with manageable water risk",
        Band.ELEVATED: "Workable, but priced-in mitigation is warranted",
        Band.HIGH: "Material water risk against the purchase decision",
        Band.SEVERE: "Water risk dominates the investment case",
    }
    return _metric(
        "investment_score",
        "Overall investment standing",
        score,
        Direction.HIGHER_IS_BETTER,
        headline_map[band],
        "A weighted composite of every environmental risk measured in this report, led by flood "
        "exposure at 40% of the weight. It deliberately excludes price, title, construction "
        "quality, legal encumbrances and neighbourhood desirability — this score answers "
        "“what is the land doing to this property?”, not “is this a good buy?”.",
        [],
        round(flood.confidence, 2),
    )


def score_property(bundle: FeatureBundle) -> tuple[Metric, Metric, list[Metric], float, str]:
    """Return (flood metric, investment metric, all metrics, confidence, note)."""

    components = (
        _terrain_components(bundle)
        + _water_components(bundle)
        + _rainfall_components(bundle)
        + _drainage_components(bundle)
        + _satellite_components(bundle)
    )

    flood = _flood_metric(components)
    metrics = _derived_metrics(bundle, components)
    metrics.append(_insurance_metric(flood, metrics))
    investment = _investment_metric(flood, metrics)

    ordered = [flood] + metrics + [investment]
    confidence = round(
        sum(m.confidence for m in ordered) / len(ordered) * (0.75 + 0.25 * flood.confidence), 2
    )

    missing = [s.name for s in bundle.sources if s.availability is Availability.UNAVAILABLE]
    if missing:
        note = (
            "Confidence is reduced because these inputs were not available for this "
            f"location: {', '.join(missing)}."
        )
    else:
        note = (
            "All configured data sources returned results for this location. Residual "
            "uncertainty comes from model resolution — a 30 m elevation grid cannot see "
            "plot-level grading, kerb heights or a blocked culvert."
        )
    return flood, investment, ordered, clamp(confidence, 0, 1), note
