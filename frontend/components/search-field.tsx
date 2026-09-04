"use client";

import { ArrowRight, Loader2, MapPin } from "lucide-react";
import * as React from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { cn } from "@/lib/cn";

export const EXAMPLE_QUERIES = [
  "Velachery, Chennai",
  "13.0067, 80.2206",
  "Kochi, Kerala",
  "Guwahati, Assam",
];

interface SearchFieldProps {
  defaultValue?: string;
  pending?: boolean;
  onSubmit: (query: string) => void;
  className?: string;
  autoFocus?: boolean;
  cta?: string;
}

export function SearchField({
  defaultValue = "",
  pending = false,
  onSubmit,
  className,
  autoFocus,
  cta = "Analyse",
}: SearchFieldProps) {
  const [value, setValue] = React.useState(defaultValue);

  const submit = () => {
    const trimmed = value.trim();
    if (trimmed.length > 1 && !pending) onSubmit(trimmed);
  };

  return (
    <div className={cn("w-full", className)}>
      <div className="flex flex-col gap-2 sm:flex-row">
        <div className="relative flex-1">
          <MapPin className="pointer-events-none absolute left-4 top-1/2 h-4 w-4 -translate-y-1/2 text-muted" />
          <Input
            value={value}
            autoFocus={autoFocus}
            onChange={(event) => setValue(event.target.value)}
            onKeyDown={(event) => event.key === "Enter" && submit()}
            placeholder="Address, coordinates, or a Google Maps link"
            aria-label="Property address, coordinates, or Google Maps link"
            className="pl-11"
          />
        </div>
        <Button size="lg" onClick={submit} disabled={pending || value.trim().length < 2}>
          {pending ? <Loader2 className="h-4 w-4 animate-spin" /> : null}
          {pending ? "Analysing" : cta}
          {!pending ? <ArrowRight className="h-4 w-4" /> : null}
        </Button>
      </div>
      <div className="mt-3 flex flex-wrap items-center gap-2">
        <span className="font-mono text-[0.6875rem] uppercase tracking-wider text-muted">Try</span>
        {EXAMPLE_QUERIES.map((example) => (
          <button
            key={example}
            onClick={() => {
              setValue(example);
              onSubmit(example);
            }}
            disabled={pending}
            className="rounded-full border border-rule px-3 py-1 text-xs text-muted transition-colors hover:border-hydro hover:text-ink disabled:opacity-50"
          >
            {example}
          </button>
        ))}
      </div>
    </div>
  );
}
