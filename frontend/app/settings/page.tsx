"use client";

import { useQuery } from "@tanstack/react-query";
import { Check, Minus } from "lucide-react";

import { useTheme } from "@/components/theme-provider";
import { Button } from "@/components/ui/button";
import { Card, CardBody, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { api, apiBaseUrl } from "@/lib/api";

const INTEGRATION_LABELS: Record<string, { name: string; detail: string }> = {
  elevation: {
    name: "Elevation model",
    detail: "Copernicus DEM via OpenTopoData. Required — terrain drives most of the flood score.",
  },
  hydrology: {
    name: "Surface water network",
    detail: "OpenStreetMap via Overpass. Rivers, tanks, wetlands, drains, buildings and roads.",
  },
  rainfall: {
    name: "Rainfall archive",
    detail: "ERA5 daily rainfall via Open-Meteo. Thirty years at the exact coordinates.",
  },
  satellite: {
    name: "Satellite water history",
    detail: "Sentinel-2 via Google Earth Engine. Optional — needs a service account.",
  },
  ai_narrative: {
    name: "AI narrative",
    detail: "OpenAI Responses API. Optional — a rule-based composer writes the report without it.",
  },
  postgres: {
    name: "Postgres storage",
    detail: "Reports persist to Postgres when DATABASE_URL is set, otherwise to local JSON files.",
  },
};

export default function SettingsPage() {
  const { theme, toggle } = useTheme();
  const health = useQuery({ queryKey: ["health"], queryFn: api.health, retry: 0 });

  return (
    <div className="shell max-w-3xl py-16">
      <p className="eyebrow">Settings</p>
      <h1 className="mt-3 text-title">Appearance and service status</h1>

      <Card className="mt-10">
        <CardHeader>
          <CardTitle>Appearance</CardTitle>
        </CardHeader>
        <CardBody className="flex items-center justify-between gap-6">
          <div>
            <p className="text-sm font-medium">Theme</p>
            <p className="mt-1 text-sm text-muted">
              Currently {theme}. Your choice is remembered on this device and applied before the
              page paints.
            </p>
          </div>
          <Button variant="outline" onClick={toggle}>
            Switch to {theme === "dark" ? "light" : "dark"}
          </Button>
        </CardBody>
      </Card>

      <Card className="mt-6">
        <CardHeader>
          <CardTitle>Analysis service</CardTitle>
        </CardHeader>
        <CardBody>
          <p className="text-sm text-muted">
            Connected to{" "}
            <span className="font-mono text-ink">
              {apiBaseUrl || "this site (same origin)"}
            </span>
          </p>

          {health.isLoading ? (
            <div className="mt-5 space-y-2">
              <Skeleton className="h-12 w-full" />
              <Skeleton className="h-12 w-full" />
            </div>
          ) : health.isError ? (
            <p className="mt-5 text-sm text-band-high">
              The service did not respond. Start it with{" "}
              <span className="font-mono">./run.sh</span>, or point
              NEXT_PUBLIC_API_URL at a running API.
            </p>
          ) : (
            <>
              <p className="mt-1 font-mono text-xs text-muted">
                v{health.data?.version} · {health.data?.environment}
              </p>
              <ul className="mt-5 divide-y divide-rule border-t border-rule">
                {Object.entries(health.data?.integrations ?? {}).map(([key, enabled]) => {
                  const meta = INTEGRATION_LABELS[key] ?? { name: key, detail: "" };
                  return (
                    <li key={key} className="flex items-start gap-4 py-3.5">
                      <span
                        className={
                          enabled
                            ? "mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-band-low/15 text-band-low"
                            : "mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-raised text-muted"
                        }
                      >
                        {enabled ? <Check className="h-3 w-3" /> : <Minus className="h-3 w-3" />}
                      </span>
                      <span>
                        <span className="block text-sm font-medium">{meta.name}</span>
                        <span className="mt-0.5 block text-sm text-muted">{meta.detail}</span>
                      </span>
                    </li>
                  );
                })}
              </ul>
              <p className="mt-5 text-sm text-muted">
                Disabled integrations are not failures. Reports still generate, and each one names
                what it could not reach so the confidence figure means something.
              </p>
            </>
          )}
        </CardBody>
      </Card>
    </div>
  );
}
