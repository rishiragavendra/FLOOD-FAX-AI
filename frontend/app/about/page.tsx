import type { Metadata } from "next";
import Link from "next/link";

import { Button } from "@/components/ui/button";

export const metadata: Metadata = {
  title: "About",
  description: "Why FloodFax exists and how it decides what it will and will not claim.",
};

export default function AboutPage() {
  return (
    <div className="shell py-16">
      <p className="eyebrow">About</p>
      <h1 className="mt-3 max-w-3xl text-title">
        A property listing is a marketing document. The ground is not.
      </h1>

      <div className="mt-10 max-w-prose space-y-6 leading-relaxed">
        <p>
          Buying a home is the largest financial decision most people make, and it is made with
          less environmental information than a bank requires to approve a small business loan.
          Photographs, a price and a location — nothing about whether the plot is the low point of
          its layout, whether the tank behind it has overtopped three times this decade, or whether
          heavy-rain days here have been climbing for twenty years.
        </p>
        <p>
          That information exists. Elevation models, rainfall reanalysis, mapped drainage and
          satellite water observations are public. They are simply not assembled into anything a
          buyer can read the week before signing. FloodFax assembles them.
        </p>

        <h2 className="pt-4 text-lg">What we will not do</h2>
        <p>
          We will not print a number we cannot justify. If a dataset does not return for a
          location, the report says so and the affected factor is excluded from the score rather
          than replaced with a neutral value — because a neutral value looks exactly like a
          measurement to the person reading it.
        </p>
        <p>
          We will not let the language model invent evidence. Scoring is deterministic: the same
          property returns the same numbers every time, computed from the measurements, before any
          text is written. The model explains those numbers. It does not produce them, and it is
          given nothing to explain them with except the evidence on the page.
        </p>
        <p>
          We will not present this as a substitute for a surveyor. It is desk diligence — the
          filter you run across eleven plots so that you pay a professional to walk the one that
          survives.
        </p>

        <h2 className="pt-4 text-lg">Where the data comes from</h2>
        <p>
          Elevation from the Copernicus DEM, served via OpenTopoData. Rainfall from the ERA5
          reanalysis, served via Open-Meteo. Drainage, water bodies, buildings and roads from
          OpenStreetMap contributors under ODbL. Surface water observations from Copernicus
          Sentinel-2, processed in Google Earth Engine where a deployment has it configured. Every
          report lists what it used, what it could not reach, and under which licence.
        </p>
      </div>

      <Link href="/analyze" className="mt-12 inline-block">
        <Button size="lg">Run an analysis</Button>
      </Link>
    </div>
  );
}
