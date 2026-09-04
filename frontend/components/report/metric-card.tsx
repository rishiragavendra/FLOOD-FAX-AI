"use client";

import * as React from "react";
import { ChevronDown } from "lucide-react";

import { cn } from "@/lib/cn";
import { bandBg, bandLabel, bandText, directionHint, riskValue } from "@/lib/format";
import type { Metric } from "@/lib/types";

export function MetricCard({ metric }: { metric: Metric }) {
  const [open, setOpen] = React.useState(false);
  const risk = riskValue(metric);

  return (
    <div className="border-t border-rule py-5">
      <button
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
        className="flex w-full items-start justify-between gap-6 text-left"
      >
        <span className="min-w-0 flex-1">
          <span className="flex items-baseline gap-3">
            <span className="text-base font-medium">{metric.label}</span>
            <span className={cn("font-mono text-sm", bandText[metric.band])}>
              {bandLabel[metric.band]}
            </span>
          </span>
          <span className="mt-1 block text-sm text-muted">{metric.headline}.</span>
        </span>
        <span className="flex shrink-0 items-center gap-3">
          <span className="text-right">
            <span className="block font-mono text-2xl leading-none">{metric.score.toFixed(0)}</span>
            <span className="mt-1 block font-mono text-[0.625rem] uppercase tracking-wider text-muted">
              {directionHint(metric.direction)}
            </span>
          </span>
          <ChevronDown
            className={cn("h-4 w-4 text-muted transition-transform", open && "rotate-180")}
          />
        </span>
      </button>

      <div className="mt-3 h-1 w-full rounded-full bg-raised" role="presentation">
        <div
          className={cn("h-1 rounded-full transition-[width] duration-700", bandBg[metric.band])}
          style={{ width: `${Math.max(risk, 2)}%` }}
        />
      </div>

      {open ? (
        <div className="mt-4 grid gap-4 md:grid-cols-[1.6fr_1fr]">
          <p className="max-w-prose text-sm leading-relaxed text-muted">{metric.reasoning}</p>
          {metric.evidence.length > 0 ? (
            <dl className="space-y-2 rounded-md bg-raised px-4 py-3">
              {metric.evidence.map((item) => (
                <div key={`${item.label}-${item.value}`} className="flex justify-between gap-4 text-xs">
                  <dt className="text-muted">{item.label}</dt>
                  <dd className="text-right font-mono">{item.value}</dd>
                </div>
              ))}
              <div className="flex justify-between gap-4 border-t border-rule pt-2 text-xs">
                <dt className="text-muted">Confidence</dt>
                <dd className="font-mono">{Math.round(metric.confidence * 100)}%</dd>
              </div>
            </dl>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}
