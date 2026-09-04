"use client";

import * as React from "react";

import { cn } from "@/lib/cn";

export const Input = React.forwardRef<HTMLInputElement, React.InputHTMLAttributes<HTMLInputElement>>(
  ({ className, ...props }, ref) => (
    <input
      ref={ref}
      className={cn(
        "h-12 w-full rounded-md border border-rule bg-surface px-4 text-sm text-ink placeholder:text-muted/70",
        "transition-colors focus:border-hydro focus:outline-none",
        className,
      )}
      {...props}
    />
  ),
);
Input.displayName = "Input";
