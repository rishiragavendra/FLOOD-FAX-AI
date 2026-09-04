import type { Metadata } from "next";
import { Check } from "lucide-react";
import Link from "next/link";

import { Button } from "@/components/ui/button";
import { Card, CardBody } from "@/components/ui/card";

export const metadata: Metadata = {
  title: "Pricing",
  description: "Per-report and subscription pricing for FloodFax property risk analysis.",
};

const PLANS = [
  {
    name: "Single report",
    price: "₹499",
    unit: "per property",
    body: "For one purchase decision. Full report, PDF download, shareable link.",
    features: [
      "All thirteen scored factors",
      "Terrain cross-section and rainfall history",
      "PDF with QR verification",
      "Report stays accessible for 12 months",
    ],
    cta: "Analyse a property",
    href: "/analyze",
    highlighted: false,
  },
  {
    name: "Buyer",
    price: "₹1,999",
    unit: "per month",
    body: "For an active search across a shortlist, or for an agent working several clients.",
    features: [
      "25 reports a month",
      "Side-by-side comparison of saved properties",
      "Satellite water history where available",
      "Email support",
    ],
    cta: "Start with a single report",
    href: "/analyze",
    highlighted: true,
  },
  {
    name: "Institution",
    price: "Custom",
    unit: "annual",
    body: "For lenders, insurers and developers scoring portfolios rather than plots.",
    features: [
      "Bulk and batch scoring via API",
      "Your own tiles, DEM or claims data blended in",
      "Audit trail on every score",
      "Deployment in your own cloud",
    ],
    cta: "Read the API docs",
    href: "/api",
    highlighted: false,
  },
];

export default function PricingPage() {
  return (
    <div className="shell py-16">
      <p className="eyebrow">Pricing</p>
      <h1 className="mt-3 text-title">Priced against what a bad plot costs.</h1>
      <p className="mt-4 max-w-prose text-muted">
        A site visit in the monsoon costs a day. A flooded plot costs years. Every plan runs the
        same analysis — the difference is volume and how you get the results out.
      </p>

      <div className="mt-12 grid gap-6 lg:grid-cols-3">
        {PLANS.map((plan) => (
          <Card key={plan.name} className={plan.highlighted ? "border-hydro shadow-lift" : undefined}>
            <CardBody className="flex h-full flex-col p-6">
              <p className="eyebrow">{plan.name}</p>
              <p className="mt-4 font-mono text-4xl">{plan.price}</p>
              <p className="mt-1 text-sm text-muted">{plan.unit}</p>
              <p className="mt-4 text-sm leading-relaxed text-muted">{plan.body}</p>
              <ul className="mt-6 flex-1 space-y-2.5">
                {plan.features.map((feature) => (
                  <li key={feature} className="flex gap-2.5 text-sm">
                    <Check className="mt-0.5 h-4 w-4 shrink-0 text-hydro" aria-hidden />
                    {feature}
                  </li>
                ))}
              </ul>
              <Link href={plan.href} className="mt-8">
                <Button className="w-full" variant={plan.highlighted ? "primary" : "outline"}>
                  {plan.cta}
                </Button>
              </Link>
            </CardBody>
          </Card>
        ))}
      </div>

      <p className="mt-10 max-w-prose text-sm text-muted">
        Prices are indicative for this release. Billing is not wired up in this build — every
        analysis currently runs without payment, and the app will tell you plainly rather than
        showing a checkout that does nothing.
      </p>
    </div>
  );
}
