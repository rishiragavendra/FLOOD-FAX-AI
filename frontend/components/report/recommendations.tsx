import { cn } from "@/lib/cn";
import type { Recommendation } from "@/lib/types";

const PRIORITY: Record<Recommendation["priority"], { label: string; className: string }> = {
  critical: { label: "Critical", className: "text-band-severe" },
  important: { label: "Important", className: "text-band-elevated" },
  advisory: { label: "Advisory", className: "text-muted" },
};

export function Recommendations({ items }: { items: Recommendation[] }) {
  if (items.length === 0) return null;

  return (
    <ol className="divide-y divide-rule border-y border-rule">
      {items.map((item) => {
        const priority = PRIORITY[item.priority];
        return (
          <li key={item.title} className="py-5">
            <div className="flex flex-wrap items-baseline gap-3">
              <h3 className="text-base font-medium">{item.title}</h3>
              <span
                className={cn(
                  "font-mono text-[0.625rem] uppercase tracking-wider",
                  priority.className,
                )}
              >
                {priority.label}
              </span>
            </div>
            <p className="mt-2 max-w-prose text-sm leading-relaxed text-muted">{item.detail}</p>
            <p className="mt-2 font-mono text-[0.6875rem] text-muted">
              Triggered by: {item.rationale}
            </p>
          </li>
        );
      })}
    </ol>
  );
}
