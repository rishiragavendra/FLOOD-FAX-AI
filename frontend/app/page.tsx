import Link from "next/link";
import {
  CloudRain,
  FileText,
  Layers,
  Mountain,
  Satellite,
  Waves,
} from "lucide-react";

import { HeroSearch } from "@/components/hero-search";
import { Button } from "@/components/ui/button";
import { Card, CardBody } from "@/components/ui/card";
import { SAMPLE_PROFILE, Waterline } from "@/components/waterline";

const SIGNALS = [
  {
    icon: Mountain,
    title: "Terrain position",
    body: "A 30 m elevation grid is sampled across a 1.5 km window to find whether the parcel sits in a hollow that runoff drains into, and which way water leaves it.",
  },
  {
    icon: Waves,
    title: "Surface water network",
    body: "Rivers, canals, tanks, wetlands and mapped stormwater channels within 2 km, with the distance from each to the parcel boundary.",
  },
  {
    icon: CloudRain,
    title: "Rainfall on record",
    body: "Thirty years of daily rainfall at the exact coordinates: the heaviest day, the heaviest three-day spell, and whether extreme days are becoming more frequent.",
  },
  {
    icon: Layers,
    title: "Drainage and sealing",
    body: "Building footprints and road surface within 500 m give the share of ground that cannot absorb rain — the variable behind most urban water logging.",
  },
  {
    icon: Satellite,
    title: "Observed water",
    body: "Where Earth Engine is configured, Sentinel-2 imagery is checked year by year for standing water over the parcel. Observation beats inference.",
  },
  {
    icon: FileText,
    title: "A report, not a number",
    body: "Thirteen scored factors, the reasoning behind each, the confidence, and the datasets they came from — as a page and as a PDF.",
  },
];

const QUESTIONS = [
  {
    q: "Will this plot flood in the monsoon?",
    a: "Terrain position, rainfall extremes and observed water history, combined into one flood score with the mechanism spelled out.",
  },
  {
    q: "Is the drainage any good?",
    a: "Ground gradient, available fall, imperviousness, and whether a stormwater outlet is mapped anywhere near the site.",
  },
  {
    q: "Can I get out during a downpour?",
    a: "Access is scored separately from the plot, because a dry house on a flooded approach road is still cut off.",
  },
  {
    q: "Is it getting worse?",
    a: "Thirty years of rainfall trend at the exact coordinates: annual totals and the frequency of days above 100 mm.",
  },
];

const FAQ = [
  {
    q: "How accurate is this?",
    a: "Elevation resolves to about 30 m, so the report can tell you that a neighbourhood is a basin but not that your specific plot was raised half a metre by fill. Rainfall comes from ERA5 reanalysis at the coordinates you give. Every score carries a confidence figure, and any dataset that fails to return is named in the report rather than quietly replaced with an average.",
  },
  {
    q: "Which places does it cover?",
    a: "The elevation and rainfall datasets are global. OpenStreetMap coverage of drains, tanks and buildings varies by region, and the report tells you what it did and did not find rather than treating an unmapped drain as an absent one.",
  },
  {
    q: "Does the AI make up the numbers?",
    a: "No. Scoring is a deterministic engine over the measured inputs — the same property always returns the same numbers. The language model is given those numbers and the evidence, and is asked to explain them. If it is not configured, a rule-based composer writes the same sections from the same evidence.",
  },
  {
    q: "Can I use this instead of a survey?",
    a: "No. This is desk diligence you can run in a minute for a shortlist of properties, before you pay a surveyor to visit the one you choose. It does not check title, structure, approvals or plot-level grading.",
  },
];

export default function LandingPage() {
  return (
    <>
      <section className="relative overflow-hidden border-b border-rule">
        <div className="graticule pointer-events-none absolute inset-0" aria-hidden />
        <div className="shell relative grid gap-14 py-20 lg:grid-cols-[1.05fr_1fr] lg:items-center lg:py-28">
          <div className="animate-rise">
            <p className="eyebrow">Property due diligence</p>
            <h1 className="mt-4 text-display font-normal">
              Find out if it floods
              <br />
              before you buy it.
            </h1>
            <p className="mt-6 max-w-prose text-lg leading-relaxed text-muted">
              Listings show you photographs and a price. They do not tell you that the plot sits
              three metres below the road, that the tank behind it overtops most Novembers, or
              that heavy-rain days here have doubled in twenty years. FloodFax reads the ground.
            </p>
            <div className="mt-8 max-w-xl">
              <HeroSearch />
            </div>
            <p className="mt-5 font-mono text-xs uppercase tracking-wider text-muted">
              Copernicus DEM · ERA5 rainfall · OpenStreetMap · Sentinel-2
            </p>
          </div>

          <Card className="animate-rise shadow-lift [animation-delay:120ms]">
            <div className="flex items-start justify-between gap-4 border-b border-rule px-5 py-4">
              <div>
                <p className="eyebrow">Sample cross-section</p>
                <p className="mt-1 font-serif text-lg">A parcel inside a shallow basin</p>
              </div>
              <div className="text-right">
                <p className="font-mono text-3xl leading-none text-band-high">72</p>
                <p className="mt-1 font-mono text-[0.6875rem] uppercase tracking-wider text-muted">
                  flood risk
                </p>
              </div>
            </div>
            <CardBody>
              <Waterline profile={SAMPLE_PROFILE} risk={72} band="high" />
              <p className="mt-4 text-sm leading-relaxed text-muted">
                The line is the real shape of the ground along the direction water runs. The blue
                is where water sits at the assessed risk level. Run an address above to see this
                drawn from the actual elevation model.
              </p>
            </CardBody>
          </Card>
        </div>
      </section>

      <section className="shell py-20">
        <p className="eyebrow">What a buyer actually asks</p>
        <div className="mt-8 grid gap-x-12 gap-y-8 md:grid-cols-2">
          {QUESTIONS.map((item) => (
            <div key={item.q} className="border-t border-rule pt-5">
              <h2 className="text-lg">{item.q}</h2>
              <p className="mt-2 max-w-prose text-sm leading-relaxed text-muted">{item.a}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="border-y border-rule bg-surface py-20">
        <div className="shell">
          <p className="eyebrow">What goes into a score</p>
          <h2 className="mt-3 max-w-2xl text-title">
            Six independent signals, weighted by what they can actually tell you.
          </h2>
          <div className="mt-12 grid gap-x-10 gap-y-10 md:grid-cols-2 lg:grid-cols-3">
            {SIGNALS.map(({ icon: Icon, title, body }) => (
              <div key={title}>
                <Icon className="h-5 w-5 text-hydro" aria-hidden />
                <h3 className="mt-4 text-base font-semibold">{title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-muted">{body}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="shell py-20">
        <div className="grid gap-12 lg:grid-cols-[1fr_1.1fr] lg:items-center">
          <div>
            <p className="eyebrow">The report</p>
            <h2 className="mt-3 text-title">Written like a credit report, not a brochure.</h2>
            <p className="mt-5 max-w-prose leading-relaxed text-muted">
              One headline score with its band, then every sub-score with the measurement that
              produced it, the reasoning, and the dataset behind it. Recommendations name the
              condition that triggered them. The limits of the analysis are stated on the same
              page as the findings, not buried in a footer.
            </p>
            <div className="mt-7 flex flex-wrap gap-3">
              <Link href="/analyze">
                <Button size="lg">Run an analysis</Button>
              </Link>
              <Link href="/features">
                <Button size="lg" variant="outline">
                  See every factor
                </Button>
              </Link>
            </div>
          </div>

          <Card className="overflow-hidden">
            <div className="border-b border-rule px-6 py-5">
              <p className="eyebrow">Property risk report</p>
              <p className="mt-2 font-serif text-2xl">Section preview</p>
            </div>
            <CardBody className="space-y-4 text-sm">
              {[
                ["Executive summary", "The finding in four sentences"],
                ["Overall risk score", "Flood risk with its band and confidence"],
                ["Flood intelligence", "The mechanism, not just the number"],
                ["Elevation analysis", "Cross-section, relative height, available fall"],
                ["Drainage analysis", "Gradient, sealing, mapped outlets"],
                ["Climate outlook", "Thirty-year rainfall and extreme-day trend"],
                ["Infrastructure", "Roads, access in heavy rain, nearest hospital"],
                ["Satellite timeline", "Year-by-year observed surface water"],
                ["AI reasoning", "Explanation written from the evidence"],
                ["Recommendations", "Each with the condition that triggered it"],
                ["Confidence", "What was measured and what was missing"],
                ["References", "Every dataset, provider and licence"],
              ].map(([title, detail], index) => (
                <div key={title} className="flex items-baseline gap-4 border-b border-rule pb-3 last:border-0">
                  <span className="font-mono text-xs text-muted">
                    {String(index + 1).padStart(2, "0")}
                  </span>
                  <span className="flex-1 font-medium">{title}</span>
                  <span className="hidden text-right text-xs text-muted sm:block">{detail}</span>
                </div>
              ))}
            </CardBody>
          </Card>
        </div>
      </section>

      <section className="border-y border-rule bg-surface py-20">
        <div className="shell">
          <p className="eyebrow">Illustrative</p>
          <h2 className="mt-3 max-w-2xl text-title">How buyers describe the gap this fills.</h2>
          <p className="mt-3 max-w-prose text-sm text-muted">
            FloodFax is new and does not yet have customers to quote. The three notes below are
            written by us to show the situations the product is built for — they are examples, not
            testimonials.
          </p>
          <div className="mt-10 grid gap-6 md:grid-cols-3">
            {[
              {
                quote:
                  "We saw the plot in February. It looked fine. Nobody mentioned that the road behind it is the drain for the whole layout.",
                who: "Example — first-time buyer",
              },
              {
                quote:
                  "The bank wanted a flood view before sanctioning. There was nothing to give them except the seller's word.",
                who: "Example — home loan applicant",
              },
              {
                quote:
                  "Shortlisting eleven plots means eleven site visits in the rain, or one afternoon of desk work.",
                who: "Example — buyer's agent",
              },
            ].map((item) => (
              <figure key={item.who} className="border-t border-rule pt-5">
                <blockquote className="text-sm leading-relaxed">{item.quote}</blockquote>
                <figcaption className="mt-3 font-mono text-[0.6875rem] uppercase tracking-wider text-muted">
                  {item.who}
                </figcaption>
              </figure>
            ))}
          </div>
        </div>
      </section>

      <section className="shell py-20">
        <p className="eyebrow">Questions</p>
        <div className="mt-8 divide-y divide-rule border-y border-rule">
          {FAQ.map((item) => (
            <details key={item.q} className="group py-5">
              <summary className="flex cursor-pointer items-center justify-between gap-6 text-base font-medium marker:content-['']">
                {item.q}
                <span className="font-mono text-muted transition-transform group-open:rotate-45">+</span>
              </summary>
              <p className="mt-3 max-w-prose text-sm leading-relaxed text-muted">{item.a}</p>
            </details>
          ))}
        </div>
      </section>

      <section className="shell pb-24">
        <div className="rounded-lg border border-rule bg-surface px-8 py-14 text-center">
          <h2 className="text-title">Check the ground before you sign.</h2>
          <p className="mx-auto mt-4 max-w-prose text-muted">
            One address, about a minute, and a report you can hand to your lawyer, your lender or
            your family.
          </p>
          <Link href="/analyze" className="mt-8 inline-block">
            <Button size="lg">Run an analysis</Button>
          </Link>
        </div>
      </section>
    </>
  );
}
