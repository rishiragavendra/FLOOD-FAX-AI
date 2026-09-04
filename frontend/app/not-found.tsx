import Link from "next/link";

import { Button } from "@/components/ui/button";

export default function NotFound() {
  return (
    <div className="shell py-28 text-center">
      <p className="eyebrow">404</p>
      <h1 className="mt-3 text-title">There is nothing at this address</h1>
      <p className="mx-auto mt-3 max-w-prose text-muted">
        The page you asked for does not exist. If you were looking for a report, run the analysis
        again — reports are addressed by their own id.
      </p>
      <Link href="/analyze" className="mt-8 inline-block">
        <Button>Search a property</Button>
      </Link>
    </div>
  );
}
