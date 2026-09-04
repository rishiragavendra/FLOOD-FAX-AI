"use client";

import * as React from "react";

import { PropertyDashboard } from "@/components/report/dashboard";

/**
 * In a static export the [id] segment is baked to a single shell, so the id
 * cannot come from route params at request time. We read it from the pathname
 * instead: /property/<id>/ -> "<id>". The dashboard then fetches that report
 * client-side, exactly as before.
 */
function readIdFromPath(pathname: string): string {
  const parts = pathname.split("/").filter(Boolean);
  const idx = parts.indexOf("property");
  const id = idx >= 0 ? parts[idx + 1] : undefined;
  return id && id !== "view" ? id : "";
}

export function PropertyClient() {
  const [id, setId] = React.useState<string | null>(null);

  React.useEffect(() => {
    setId(readIdFromPath(window.location.pathname));
  }, []);

  if (id === null) {
    // First client render before we can read the URL — render nothing to avoid
    // a hydration mismatch. Resolves within the same tick.
    return null;
  }

  return <PropertyDashboard id={id} />;
}
