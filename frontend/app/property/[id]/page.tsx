import { PropertyClient } from "./property-client";

// Static export emits one HTML shell for this route. The real report id is read
// from the URL on the client, and the report is fetched client-side — so any
// /property/<id>/ URL resolves against this single exported page.
export function generateStaticParams() {
  return [{ id: "view" }];
}

export const metadata = {
  title: "Property risk report",
  robots: { index: false, follow: false },
};

export default function PropertyPage() {
  return <PropertyClient />;
}
