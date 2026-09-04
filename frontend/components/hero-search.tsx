"use client";

import { useRouter } from "next/navigation";
import * as React from "react";

import { SearchField } from "@/components/search-field";

export function HeroSearch() {
  const router = useRouter();
  const [pending, startTransition] = React.useTransition();

  return (
    <SearchField
      pending={pending}
      cta="Check this property"
      onSubmit={(query) =>
        startTransition(() => router.push(`/analyze?q=${encodeURIComponent(query)}`))
      }
    />
  );
}
