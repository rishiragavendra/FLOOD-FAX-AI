"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, Info } from "lucide-react";
import Link from "next/link";
import * as React from "react";

import { MapCanvas } from "@/components/map-canvas";
import {
  MonthlyRainfallChart,
  RainfallChart,
  SatelliteTimeline,
} from "@/components/report/charts";
import { MetricCard } from "@/components/report/metric-card";
import { Recommendations } from "@/components/report/recommendations";
import { ReportActions } from "@/components/report/report-actions";
import { ScoreHeader } from "@/components/report/score-header";
import { Sources } from "@/components/report/sources";
import { Waterline } from "@/components/waterline";
import { Button } from "@/components/ui/button";
import { Card, CardBody, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { Tabs } from "@/components/ui/tabs";
import { ApiError, api } from "@/lib/api";
import { coordinateLabel, formatDate, metres, millimetres, percent } from "@/lib/format";
import type { AnalysisReport } from "@/lib/types";

const TABS = [
  { id: "overview", label: "Overview" },
  { id: "flood", label: "Flood analysis" },
  { id: "satellite", label: "Satellite timeline" },
  { id: "report", label: "Full report" },
];

export function PropertyDashboard({ id }: { id: string }) {
  const client = useQueryClient();
  const [tab, setTab] = React.useState("overview");

  const query = useQuery({
    queryKey: ["report", id],
    queryFn: () => api.report(id),
  });

  const refresh = useMutation({
    mutationFn: (report: AnalysisReport) =>
      api.analyse(
        `${report.location.coordinates.lat}, ${report.location.coordinates.lng}`,
        { label: report.location.label, refresh: true },
      ),
    onSuccess: (report) => client.setQueryData(["report", id], report),
  });

  if (query.isLoading) {
    return (
      <div className="shell space-y-6 py-12">
        <Skeleton className="h-32 w-full" />
        <Skeleton className="h-[420px] w-full" />
      </div>
    );
  }

  if (query.isError) {
    const error = query.error instanceof ApiError ? query.error : null;
    return (
      <div className="shell py-24 text-center">
        <AlertTriangle className="mx-auto h-6 w-6 text-band-high" />
        <h1 className="mt-4 text-title">{error?.title ?? "Report unavailable"}</h1>
        <p className="mx-auto mt-3 max-w-prose text-muted">
          {error?.message ?? "This report could not be loaded."}
        </p>
        {error?.hint ? <p className="mx-auto mt-2 max-w-prose text-sm text-muted">{error.hint}</p> : null}
        <Link href="/analyze" className="mt-8 inline-block">
          <Button>Run a new analysis</Button>
        </Link>
      </div>
    );
  }

  const report = query.data!;
  const { terrain, hydrology, built, rainfall, satellite } = report.features;

  return (
    <div className="shell py-12">
      <div className="flex flex-wrap items-start justify-between gap-6">
        <div className="min-w-0 flex-1">
          <ScoreHeader report={report} />
        </div>
      </div>

      <div className="mt-8 flex flex-wrap items-center justify-between gap-4">
        <ReportActions
          reportId={report.id}
          query={report.location.label}
          onRefresh={() => refresh.mutate(report)}
          refreshing={refresh.isPending}
        />
        <p className="font-mono text-[0.6875rem] uppercase tracking-wider text-muted">
          Report {report.id} · {formatDate(report.created_at)} ·{" "}
          {coordinateLabel(report.location.coordinates.lat, report.location.coordinates.lng)}
        </p>
      </div>

      <Tabs tabs={TABS} active={tab} onChange={setTab} className="mt-10" />

      {tab === "overview" ? (
        <div className="mt-8 grid gap-6 lg:grid-cols-[1.4fr_1fr]">
          <Card>
            <CardHeader>
              <CardTitle>Terrain cross-section</CardTitle>
            </CardHeader>
            <CardBody>
              {terrain.cross_section.length > 2 ? (
                <>
                  <Waterline
                    profile={terrain.cross_section}
                    risk={report.flood_risk.score}
                    band={report.flood_risk.band}
                  />
                  <p className="mt-4 text-sm leading-relaxed text-muted">
                    Ground profile along the steepest-descent axis, falling{" "}
                    {terrain.drainage_bearing} at {terrain.slope_percent?.toFixed(1)}%. The marker
                    is the parcel. The waterline shows where standing water would sit at the
                    assessed risk level — it is a reading of the score, not a modelled flood depth.
                  </p>
                </>
              ) : (
                <p className="text-sm text-muted">{terrain.detail}</p>
              )}
            </CardBody>
          </Card>

          <MapCanvas
            center={report.location.coordinates}
            band={report.flood_risk.band}
            waterFeatures={hydrology.features}
            zoom={15}
            className="h-[360px] lg:h-full"
          />

          <Card className="lg:col-span-2">
            <CardHeader>
              <CardTitle>Executive summary</CardTitle>
            </CardHeader>
            <CardBody>
              <p className="max-w-prose leading-relaxed">{report.narrative.executive_summary}</p>
              <div className="mt-6 grid gap-6 border-t border-rule pt-6 sm:grid-cols-2 lg:grid-cols-4">
                {[
                  ["Elevation", terrain.elevation_m !== null ? `${terrain.elevation_m.toFixed(1)} m` : "—"],
                  [
                    "Against surroundings",
                    terrain.relative_elevation_m !== null
                      ? `${terrain.relative_elevation_m > 0 ? "+" : ""}${terrain.relative_elevation_m.toFixed(1)} m`
                      : "—",
                  ],
                  ["Nearest water", metres(hydrology.features[0]?.distance_m ?? null)],
                  ["Heaviest day on record", millimetres(rainfall.max_1day_mm)],
                ].map(([label, value]) => (
                  <div key={label}>
                    <p className="font-mono text-[0.6875rem] uppercase tracking-wider text-muted">
                      {label}
                    </p>
                    <p className="mt-1 font-mono text-xl">{value}</p>
                  </div>
                ))}
              </div>
            </CardBody>
          </Card>

          <div className="lg:col-span-2">
            <p className="eyebrow">Every factor</p>
            <div className="mt-4 border-b border-rule">
              {report.metrics.map((metric) => (
                <MetricCard key={metric.key} metric={metric} />
              ))}
            </div>
          </div>
        </div>
      ) : null}

      {tab === "flood" ? (
        <div className="mt-8 grid gap-6 lg:grid-cols-2">
          <Card className="lg:col-span-2">
            <CardHeader>
              <CardTitle>Flood intelligence</CardTitle>
            </CardHeader>
            <CardBody>
              <p className="max-w-prose leading-relaxed">{report.narrative.flood_intelligence}</p>
            </CardBody>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Elevation and drainage</CardTitle>
            </CardHeader>
            <CardBody className="space-y-4">
              <p className="max-w-prose text-sm leading-relaxed text-muted">
                {report.narrative.terrain_and_drainage}
              </p>
              <dl className="grid grid-cols-2 gap-4 border-t border-rule pt-4 text-sm">
                {[
                  ["Slope", terrain.slope_percent !== null ? `${terrain.slope_percent.toFixed(1)}%` : "—"],
                  ["Drains toward", terrain.drainage_bearing ?? "—"],
                  ["Local sink index", terrain.depression_index?.toFixed(2) ?? "—"],
                  ["Available fall", terrain.downhill_drop_m !== null ? `${terrain.downhill_drop_m.toFixed(1)} m` : "—"],
                  ["Sealed surface", percent(built.impervious_fraction)],
                  ["Mapped drains within 2 km", String(hydrology.stormwater_drain_count ?? 0)],
                ].map(([label, value]) => (
                  <div key={label} className="flex justify-between gap-3">
                    <dt className="text-muted">{label}</dt>
                    <dd className="font-mono">{value}</dd>
                  </div>
                ))}
              </dl>
            </CardBody>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Water features within 2 km</CardTitle>
            </CardHeader>
            <CardBody>
              {hydrology.features.length > 0 ? (
                <ul className="divide-y divide-rule text-sm">
                  {hydrology.features.slice(0, 10).map((feature) => (
                    <li
                      key={`${feature.osm_id}-${feature.distance_m}`}
                      className="flex items-baseline justify-between gap-4 py-2.5"
                    >
                      <span>
                        <span className="capitalize">{feature.kind}</span>
                        {feature.name ? <span className="text-muted"> — {feature.name}</span> : null}
                      </span>
                      <span className="font-mono text-xs">{metres(feature.distance_m)}</span>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="text-sm text-muted">{hydrology.detail}</p>
              )}
            </CardBody>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Annual rainfall on record</CardTitle>
            </CardHeader>
            <CardBody>
              {rainfall.annual_series.length > 2 ? (
                <>
                  <RainfallChart rainfall={rainfall} />
                  <p className="mt-3 text-xs text-muted">
                    {rainfall.first_year}–{rainfall.last_year}. The line is the{" "}
                    {millimetres(rainfall.mean_annual_mm)} mean.
                  </p>
                </>
              ) : (
                <p className="text-sm text-muted">{rainfall.detail}</p>
              )}
            </CardBody>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Rainfall through the year</CardTitle>
            </CardHeader>
            <CardBody>
              {rainfall.monthly_normals_mm.length === 12 ? (
                <>
                  <MonthlyRainfallChart rainfall={rainfall} />
                  <p className="mt-3 text-xs text-muted">
                    {percent(rainfall.monsoon_share)} of the annual total falls in the wettest four
                    consecutive months.
                  </p>
                </>
              ) : (
                <p className="text-sm text-muted">{rainfall.detail}</p>
              )}
            </CardBody>
          </Card>

          <Card className="lg:col-span-2">
            <CardHeader>
              <CardTitle>Climate outlook</CardTitle>
            </CardHeader>
            <CardBody>
              <p className="max-w-prose leading-relaxed text-muted">{report.narrative.climate_outlook}</p>
            </CardBody>
          </Card>
        </div>
      ) : null}

      {tab === "satellite" ? (
        <div className="mt-8 grid gap-6 lg:grid-cols-[1.3fr_1fr]">
          <Card>
            <CardHeader>
              <CardTitle>Observed surface water by year</CardTitle>
            </CardHeader>
            <CardBody>
              {satellite.observations.length > 1 ? (
                <>
                  <SatelliteTimeline satellite={satellite} />
                  <p className="mt-3 text-xs text-muted">
                    {satellite.index} over {satellite.collection}. {satellite.detail}
                  </p>
                </>
              ) : (
                <div className="flex items-start gap-3 rounded-md bg-raised px-4 py-4">
                  <Info className="mt-0.5 h-4 w-4 shrink-0 text-hydro" />
                  <div>
                    <p className="text-sm font-medium">No satellite water history for this report</p>
                    <p className="mt-1 text-sm text-muted">{satellite.detail}</p>
                    <p className="mt-2 text-sm text-muted">
                      The flood score was computed without it, and the confidence figure reflects
                      that.
                    </p>
                  </div>
                </div>
              )}
            </CardBody>
          </Card>

          <MapCanvas
            center={report.location.coordinates}
            band={report.flood_risk.band}
            waterFeatures={hydrology.features}
            zoom={15}
            className="h-[380px]"
          />
        </div>
      ) : null}

      {tab === "report" ? (
        <div className="mt-8 max-w-4xl space-y-12">
          <section>
            <p className="eyebrow">Executive summary</p>
            <p className="mt-3 max-w-prose leading-relaxed">{report.narrative.executive_summary}</p>
          </section>

          <section>
            <p className="eyebrow">Flood intelligence</p>
            <p className="mt-3 max-w-prose leading-relaxed">{report.narrative.flood_intelligence}</p>
          </section>

          <section>
            <p className="eyebrow">Elevation and drainage</p>
            <p className="mt-3 max-w-prose leading-relaxed">{report.narrative.terrain_and_drainage}</p>
          </section>

          <section>
            <p className="eyebrow">Climate outlook</p>
            <p className="mt-3 max-w-prose leading-relaxed">{report.narrative.climate_outlook}</p>
          </section>

          <section>
            <p className="eyebrow">Infrastructure and access</p>
            <p className="mt-3 max-w-prose leading-relaxed">{report.narrative.infrastructure}</p>
          </section>

          <section>
            <p className="eyebrow">Recommendations</p>
            <div className="mt-4">
              <Recommendations items={report.recommendations} />
            </div>
          </section>

          <section>
            <p className="eyebrow">Confidence and limits</p>
            <p className="mt-3 max-w-prose leading-relaxed">{report.confidence_note}</p>
            <ul className="mt-4 space-y-2">
              {report.narrative.caveats.map((caveat) => (
                <li key={caveat} className="max-w-prose text-sm leading-relaxed text-muted">
                  — {caveat}
                </li>
              ))}
            </ul>
          </section>

          <section>
            <p className="eyebrow">References</p>
            <div className="mt-4">
              <Sources sources={report.sources} />
            </div>
          </section>
        </div>
      ) : null}
    </div>
  );
}
