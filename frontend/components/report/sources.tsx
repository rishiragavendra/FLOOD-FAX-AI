import { cn } from "@/lib/cn";
import type { Availability, SourceRecord } from "@/lib/types";

const STATUS: Record<Availability, string> = {
  ok: "text-band-low",
  partial: "text-band-elevated",
  unavailable: "text-band-high",
};

export function Sources({ sources }: { sources: SourceRecord[] }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[560px] text-sm">
        <thead>
          <tr className="border-b border-rule text-left font-mono text-[0.6875rem] uppercase tracking-wider text-muted">
            <th className="py-2 pr-4 font-normal">Dataset</th>
            <th className="py-2 pr-4 font-normal">Provider</th>
            <th className="py-2 pr-4 font-normal">Status</th>
            <th className="py-2 font-normal">Licence</th>
          </tr>
        </thead>
        <tbody>
          {sources.map((source) => (
            <tr key={source.key} className="border-b border-rule align-top last:border-0">
              <td className="py-3 pr-4">
                {source.url ? (
                  <a
                    href={source.url}
                    target="_blank"
                    rel="noreferrer"
                    className="text-hydro underline-offset-4 hover:underline"
                  >
                    {source.name}
                  </a>
                ) : (
                  source.name
                )}
                <span className="mt-1 block text-xs text-muted">{source.detail}</span>
              </td>
              <td className="py-3 pr-4 text-muted">{source.provider}</td>
              <td className={cn("py-3 pr-4 font-mono text-xs", STATUS[source.availability])}>
                {source.availability}
              </td>
              <td className="py-3 text-xs text-muted">{source.licence ?? "—"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
