"use client";

import { useMutation, useQuery } from "@tanstack/react-query";
import { AlertTriangle, ArrowUpRight, Loader2 } from "lucide-react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import * as React from "react";
import { Suspense } from "react";

import { MapCanvas } from "@/components/map-canvas";
import { SearchField } from "@/components/search-field";
import { Badge, BandBadge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardBody, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { ApiError, api } from "@/lib/api";
import { coordinateLabel, formatDate } from "@/lib/format";
import type { Coordinates, PropertyLocation } from "@/lib/types";

const DEFAULT_CENTER: Coordinates = { lat: 13.0827, lng: 80.2707 };

const STAGES = [
  "Resolving the address",
  "Sampling the elevation model",
  "Reading the surface water network",
  "Pulling thirty years of rainfall",
  "Scoring and writing the report",
];

function AnalyzeWorkspace() {
  const router = useRouter();
  const params = useSearchParams();
  const initialQuery = params.get("q") ?? "";

  const [query, setQuery] = React.useState(initialQuery);
  const [preview, setPreview] = React.useState<PropertyLocation | null>(null);
  const [stage, setStage] = React.useState(0);

  const geocode = useMutation({
    mutationFn: (value: string) => api.geocode(value),
    onSuccess: (location) => setPreview(location),
  });

  const analysis = useMutation({
    mutationFn: (value: string) => api.analyse(value),
    onSuccess: (report) => router.push(`/property/${report.id}`),
  });

  const recent = useQuery({ queryKey: ["recent"], queryFn: () => api.recent(6) });

  // Advance the stage labels while the request is in flight. The backend runs
  // its providers concurrently, so these are honest about order, not timing.
  React.useEffect(() => {
    if (!analysis.isPending) {
      setStage(0);
      return;
    }
    const timer = setInterval(() => setStage((s) => Math.min(s + 1, STAGES.length - 1)), 4200);
    return () => clearInterval(timer);
  }, [analysis.isPending]);

  const run = React.useCallback(
    (value: string) => {
      setQuery(value);
      geocode.mutate(value);
      analysis.mutate(value);
    },
    [geocode, analysis],
  );

  const started = React.useRef(false);
  React.useEffect(() => {
    if (initialQuery && !started.current) {
      started.current = true;
      run(initialQuery);
    }
  }, [initialQuery, run]);

  const pickOnMap = (coords: Coordinates) => {
    const value = `${coords.lat.toFixed(6)}, ${coords.lng.toFixed(6)}`;
    setQuery(value);
    setPreview(null);
    geocode.mutate(value);
  };

  const centre = preview?.coordinates ?? DEFAULT_CENTER;
  const error = analysis.error instanceof ApiError ? analysis.error : null;

  return (
    <div className="shell py-12">
      <p className="eyebrow">Search a property</p>
      <h1 className="mt-3 text-title">Where are you buying?</h1>
      <p className="mt-3 max-w-prose text-muted">
        Type an address, paste coordinates or a Google Maps link, or click the map. The analysis
        takes about a minute — four public datasets are queried live.
      </p>

      <div className="mt-8 max-w-3xl">
        <SearchField
          defaultValue={initialQuery}
          pending={analysis.isPending}
          onSubmit={run}
          autoFocus={!initialQuery}
        />
      </div>

      <div className="mt-10 grid gap-6 lg:grid-cols-[1.35fr_1fr]">
        <MapCanvas
          center={centre}
          zoom={preview ? 15 : 11}
          onPick={pickOnMap}
          className="h-[420px] lg:h-[520px]"
        />

        <div className="space-y-6">
          {analysis.isPending ? (
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Loader2 className="h-4 w-4 animate-spin text-hydro" />
                  Analysing {query}
                </CardTitle>
              </CardHeader>
              <CardBody>
                <ol className="space-y-3">
                  {STAGES.map((label, index) => (
                    <li
                      key={label}
                      className={index <= stage ? "text-sm text-ink" : "text-sm text-muted/60"}
                    >
                      <span className="mr-3 font-mono text-xs text-muted">
                        {String(index + 1).padStart(2, "0")}
                      </span>
                      {label}
                    </li>
                  ))}
                </ol>
                <Skeleton className="mt-5 h-24 w-full" />
              </CardBody>
            </Card>
          ) : null}

          {error ? (
            <Card className="border-band-high/40">
              <CardBody>
                <div className="flex items-start gap-3">
                  <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-band-high" />
                  <div>
                    <p className="font-medium">{error.title}</p>
                    <p className="mt-1 text-sm text-muted">{error.message}</p>
                    {error.hint ? <p className="mt-2 text-sm text-muted">{error.hint}</p> : null}
                    <Button
                      variant="outline"
                      size="sm"
                      className="mt-4"
                      onClick={() => query && run(query)}
                    >
                      Try again
                    </Button>
                  </div>
                </div>
              </CardBody>
            </Card>
          ) : null}

          {preview && !analysis.isPending ? (
            <Card>
              <CardHeader>
                <CardTitle>{preview.label}</CardTitle>
              </CardHeader>
              <CardBody className="space-y-3 text-sm">
                <p className="text-muted">{preview.address ?? "No street address on record."}</p>
                <div className="flex flex-wrap gap-2">
                  <Badge>{coordinateLabel(preview.coordinates.lat, preview.coordinates.lng)}</Badge>
                  <Badge>via {preview.source.replace(/_/g, " ")}</Badge>
                </div>
                <Button className="mt-2 w-full" onClick={() => run(query || preview.label)}>
                  Analyse this location
                </Button>
              </CardBody>
            </Card>
          ) : null}

          <Card>
            <CardHeader>
              <CardTitle>Recent reports</CardTitle>
            </CardHeader>
            <CardBody>
              {recent.isLoading ? (
                <div className="space-y-2">
                  <Skeleton className="h-10 w-full" />
                  <Skeleton className="h-10 w-full" />
                </div>
              ) : recent.data && recent.data.length > 0 ? (
                <ul className="divide-y divide-rule">
                  {recent.data.map((item) => (
                    <li key={item.id}>
                      <Link
                        href={`/property/${item.id}`}
                        className="flex items-center justify-between gap-4 py-3 transition-colors hover:text-hydro"
                      >
                        <span className="min-w-0">
                          <span className="block truncate text-sm">{item.label}</span>
                          <span className="block font-mono text-[0.6875rem] uppercase tracking-wider text-muted">
                            {formatDate(item.created_at)}
                          </span>
                        </span>
                        <span className="flex shrink-0 items-center gap-2">
                          <BandBadge band={item.flood_band} />
                          <ArrowUpRight className="h-3.5 w-3.5" />
                        </span>
                      </Link>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="text-sm text-muted">
                  No reports yet. Your first analysis will appear here.
                </p>
              )}
            </CardBody>
          </Card>
        </div>
      </div>
    </div>
  );
}

export default function AnalyzePage() {
  return (
    <Suspense
      fallback={
        <div className="shell py-16">
          <Skeleton className="h-[520px] w-full" />
        </div>
      }
    >
      <AnalyzeWorkspace />
    </Suspense>
  );
}
