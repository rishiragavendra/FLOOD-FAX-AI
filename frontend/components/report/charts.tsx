"use client";

import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import type { RainfallProfile, SatelliteProfile } from "@/lib/types";

const AXIS = { stroke: "rgb(var(--muted))", fontSize: 11, fontFamily: "var(--font-mono)" };

const tooltipStyle = {
  background: "rgb(var(--surface))",
  border: "1px solid rgb(var(--rule))",
  borderRadius: 6,
  fontSize: 12,
  color: "rgb(var(--ink))",
};

export function RainfallChart({ rainfall }: { rainfall: RainfallProfile }) {
  if (rainfall.annual_series.length < 3) return null;
  const mean = rainfall.mean_annual_mm ?? 0;

  return (
    <ResponsiveContainer width="100%" height={220}>
      <BarChart data={rainfall.annual_series} margin={{ top: 8, right: 8, bottom: 0, left: -12 }}>
        <CartesianGrid vertical={false} stroke="rgb(var(--rule))" />
        <XAxis dataKey="year" tickLine={false} axisLine={false} {...AXIS} minTickGap={24} />
        <YAxis tickLine={false} axisLine={false} {...AXIS} width={54} unit=" mm" />
        <Tooltip
          contentStyle={tooltipStyle}
          cursor={{ fill: "rgb(var(--raised))" }}
          formatter={(value: number) => [`${Math.round(value)} mm`, "Annual rainfall"]}
        />
        <ReferenceLine y={mean} stroke="rgb(var(--hydro))" strokeWidth={1.4} />
        <Bar dataKey="total_mm" fill="rgb(var(--hydro) / 0.55)" radius={[2, 2, 0, 0]} />
      </BarChart>
    </ResponsiveContainer>
  );
}

export function MonthlyRainfallChart({ rainfall }: { rainfall: RainfallProfile }) {
  if (rainfall.monthly_normals_mm.length < 12) return null;

  return (
    <ResponsiveContainer width="100%" height={180}>
      <BarChart data={rainfall.monthly_normals_mm} margin={{ top: 8, right: 8, bottom: 0, left: -12 }}>
        <CartesianGrid vertical={false} stroke="rgb(var(--rule))" />
        <XAxis dataKey="label" tickLine={false} axisLine={false} {...AXIS} />
        <YAxis tickLine={false} axisLine={false} {...AXIS} width={54} unit=" mm" />
        <Tooltip
          contentStyle={tooltipStyle}
          cursor={{ fill: "rgb(var(--raised))" }}
          formatter={(value: number) => [`${Math.round(value)} mm`, "Monthly mean"]}
        />
        <Bar dataKey="mean_mm" fill="rgb(var(--hydro) / 0.4)" radius={[2, 2, 0, 0]} />
      </BarChart>
    </ResponsiveContainer>
  );
}

export function SatelliteTimeline({ satellite }: { satellite: SatelliteProfile }) {
  if (satellite.observations.length < 2) return null;
  const data = satellite.observations.map((o) => ({
    year: o.year,
    frequency: Number((o.water_frequency * 100).toFixed(2)),
    scenes: o.observation_count,
  }));

  return (
    <ResponsiveContainer width="100%" height={220}>
      <AreaChart data={data} margin={{ top: 8, right: 8, bottom: 0, left: -12 }}>
        <defs>
          <linearGradient id="water-fill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="rgb(var(--hydro))" stopOpacity={0.4} />
            <stop offset="100%" stopColor="rgb(var(--hydro))" stopOpacity={0.04} />
          </linearGradient>
        </defs>
        <CartesianGrid vertical={false} stroke="rgb(var(--rule))" />
        <XAxis dataKey="year" tickLine={false} axisLine={false} {...AXIS} />
        <YAxis tickLine={false} axisLine={false} {...AXIS} width={54} unit="%" />
        <Tooltip
          contentStyle={tooltipStyle}
          formatter={(value: number, _name, item) => [
            `${value}% of ${item?.payload?.scenes ?? 0} clear scenes`,
            "Water detected",
          ]}
        />
        <Area
          type="monotone"
          dataKey="frequency"
          stroke="rgb(var(--hydro))"
          strokeWidth={1.8}
          fill="url(#water-fill)"
        />
      </AreaChart>
    </ResponsiveContainer>
  );
}
