"use client";

import { AlertTriangle } from "lucide-react";
import { useEffect } from "react";

import { Button } from "@/components/ui/button";

export default function GlobalError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  useEffect(() => {
    console.error(error);
  }, [error]);

  return (
    <div className="shell py-28 text-center">
      <AlertTriangle className="mx-auto h-6 w-6 text-band-high" />
      <h1 className="mt-4 text-title">This page stopped working</h1>
      <p className="mx-auto mt-3 max-w-prose text-muted">
        The error has been logged. Reloading usually clears it; if it does not, the analysis
        service may be unreachable.
      </p>
      {error.digest ? (
        <p className="mt-2 font-mono text-xs text-muted">Reference {error.digest}</p>
      ) : null}
      <Button className="mt-8" onClick={reset}>
        Reload this page
      </Button>
    </div>
  );
}
