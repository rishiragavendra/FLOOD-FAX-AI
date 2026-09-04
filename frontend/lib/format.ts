import type { Band, Direction, Metric } from "./types";

export const bandLabel: Record<Band, string> = {
  low: "Low",
  moderate: "Moderate",
  elevated: "Elevated",
  high: "High",
  severe: "Severe",
};

export const bandText: Record<Band, string> = {
  low: "text-band-low",
  moderate: "text-band-moderate",
  elevated: "text-band-elevated",
  high: "text-band-high",
  severe: "text-band-severe",
};

export const bandBg: Record<Band, string> = {
  low: "bg-band-low",
  moderate: "bg-band-moderate",
  elevated: "bg-band-elevated",
  high: "bg-band-high",
  severe: "bg-band-severe",
};

/** Risk on a single 0..100 axis regardless of which way the metric reads. */
export function riskValue(metric: Pick<Metric, "score" | "direction">): number {
  return metric.direction === "lower_is_better" ? metric.score : 100 - metric.score;
}

export function directionHint(direction: Direction): string {
  return direction === "lower_is_better" ? "lower is better" : "higher is better";
}

export function metres(value: number | null | undefined): string {
  if (value === null || value === undefined) return "—";
  return value >= 1000 ? `${(value / 1000).toFixed(1)} km` : `${Math.round(value)} m`;
}

export function percent(value: number | null | undefined, digits = 0): string {
  if (value === null || value === undefined) return "—";
  return `${(value * 100).toFixed(digits)}%`;
}

export function millimetres(value: number | null | undefined): string {
  if (value === null || value === undefined) return "—";
  return `${Math.round(value).toLocaleString()} mm`;
}

export function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString(undefined, {
    day: "numeric",
    month: "long",
    year: "numeric",
  });
}

export function coordinateLabel(lat: number, lng: number): string {
  return `${lat.toFixed(5)}, ${lng.toFixed(5)}`;
}
