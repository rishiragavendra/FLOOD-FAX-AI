"use client";

import { motion } from "framer-motion";

import { BandBadge } from "@/components/ui/badge";
import { bandText } from "@/lib/format";
import type { AnalysisReport } from "@/lib/types";

export function ScoreHeader({ report }: { report: AnalysisReport }) {
  const flood = report.flood_risk;
  const location = report.location;

  return (
    <div className="grid gap-8 lg:grid-cols-[auto_1fr] lg:items-end">
      <div>
        <p className="eyebrow">Flood risk score</p>
        <div className="mt-2 flex items-end gap-4">
          <motion.span
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, ease: [0.22, 1, 0.36, 1] }}
            className={`font-mono text-[5.5rem] font-medium leading-[0.85] ${bandText[flood.band]}`}
          >
            {flood.score.toFixed(0)}
          </motion.span>
          <div className="pb-2">
            <BandBadge band={flood.band} />
            <p className="mt-2 font-mono text-[0.6875rem] uppercase tracking-wider text-muted">
              0 safest · 100 severe
            </p>
          </div>
        </div>
      </div>

      <div className="lg:pb-2">
        <h1 className="text-title">{location.label}</h1>
        <p className="mt-2 max-w-prose text-sm text-muted">
          {location.address ?? "No street address on record."}
        </p>
        <p className="mt-4 text-lg leading-relaxed">{flood.headline}.</p>
        <dl className="mt-5 grid grid-cols-2 gap-x-8 gap-y-3 sm:grid-cols-3">
          {[
            ["Investment standing", `${report.investment_score.score.toFixed(0)} / 100`],
            ["Confidence", `${Math.round(report.confidence * 100)}%`],
            [
              "Narrative",
              report.narrative.generated_by === "openai" ? "AI written" : "Rule-based",
            ],
          ].map(([label, value]) => (
            <div key={label}>
              <dt className="font-mono text-[0.6875rem] uppercase tracking-wider text-muted">
                {label}
              </dt>
              <dd className="mt-1 text-base">{value}</dd>
            </div>
          ))}
        </dl>
      </div>
    </div>
  );
}
