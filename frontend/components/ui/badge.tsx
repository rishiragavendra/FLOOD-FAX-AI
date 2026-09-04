import * as React from "react";

import { cn } from "@/lib/cn";
import { bandLabel, bandText } from "@/lib/format";
import type { Band } from "@/lib/types";

export function Badge({ className, ...props }: React.HTMLAttributes<HTMLSpanElement>) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full border border-rule px-2.5 py-0.5 font-mono text-[0.6875rem] uppercase tracking-wider text-muted",
        className,
      )}
      {...props}
    />
  );
}

export function BandBadge({ band, className }: { band: Band; className?: string }) {
  return (
    <Badge className={cn(bandText[band], "border-current/30", className)}>
      <span className="h-1.5 w-1.5 rounded-full bg-current" aria-hidden />
      {bandLabel[band]}
    </Badge>
  );
}
