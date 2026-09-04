import type { Metadata } from "next";
import Link from "next/link";

import { Button } from "@/components/ui/button";

export const metadata: Metadata = {
  title: "Features",
  description:
    "Every factor FloodFax scores, what it is measured from, and what it cannot see.",
};

const FACTORS = [
  {
    name: "Flood risk",
    measured:
      "Weighted composite of terrain position, slope, water proximity, rainfall extremes, imperviousness and observed surface water.",
    limit: "Cannot see plot-level fill, plinth height, or a culvert that was blocked last week.",
  },
  {
    name: "Water logging",
    measured: "Terrain position, drainage capacity and rainfall intensity together.",
    limit: "Assumes the mapped drainage network functions as mapped.",
  },
  {
    name: "Drainage quality",
    measured: "Ground gradient, sealed surface share, and mapped stormwater outlets within 2 km.",
    limit: "Imperviousness is inferred from buildings and roads, not from a land-cover raster.",
  },
  {
    name: "Elevation standing",
    measured: "Copernicus 30 m DEM sampled on an 11×11 grid across a 1.5 km window.",
    limit: "Resolution is coarser than a plot. Treat as neighbourhood context.",
  },
  {
    name: "Slope analysis",
    measured: "Central differences on the DEM grid: gradient, aspect and available fall.",
    limit: "Averaged over 150 m cells; local grading is invisible at this scale.",
  },
  {
    name: "Nearby water bodies",
    measured: "Rivers, streams, canals, tanks, reservoirs and wetlands from OpenStreetMap.",
    limit: "OSM coverage varies. An unmapped tank is not an absent tank.",
  },
  {
    name: "Rainfall exposure",
    measured:
      "Thirty years of daily ERA5 rainfall: annual mean, heaviest day, heaviest three-day spell, days above 100 mm.",
    limit: "Reanalysis grid cells are coarse; a hyper-local cloudburst may not appear.",
  },
  {
    name: "Infrastructure risk",
    measured: "Building count, road length and arterial road distance within 500 m.",
    limit: "Says nothing about the age or condition of the drainage that serves them.",
  },
  {
    name: "Road access in heavy rain",
    measured: "Terrain position of the parcel combined with distance to the nearest arterial road.",
    limit: "The approach road's own elevation profile is not yet sampled end to end.",
  },
  {
    name: "Climate change risk",
    measured:
      "Ordinary least squares trend in annual rainfall and in the count of days above 100 mm, over the full record.",
    limit: "An observed trend, not a downscaled climate projection.",
  },
  {
    name: "Insurance risk",
    measured: "Flood exposure, water logging and the climate trend, weighted.",
    limit: "Insurers price on claims history and their own catastrophe models. This is not a quote.",
  },
  {
    name: "Environmental quality",
    measured: "Mapped parks, gardens, reserves and vegetated land use against sealed surface.",
    limit: "A land-use proxy. Not an air or water quality measurement.",
  },
  {
    name: "Overall investment standing",
    measured: "Weighted composite of every factor above, led by flood risk at 40%.",
    limit: "Excludes price, title, structure, approvals and neighbourhood desirability.",
  },
];

export default function FeaturesPage() {
  return (
    <div className="shell py-16">
      <p className="eyebrow">Features</p>
      <h1 className="mt-3 max-w-3xl text-title">
        Thirteen scored factors, each with its measurement and its blind spot.
      </h1>
      <p className="mt-4 max-w-prose text-muted">
        Risk scores read 0 to 100 with 0 safest. Quality scores read the other way, and each one
        says which direction it runs. Anything that could not be measured for a location is marked
        unavailable in the report rather than filled in with an average.
      </p>

      <div className="mt-12 divide-y divide-rule border-y border-rule">
        {FACTORS.map((factor, index) => (
          <div key={factor.name} className="grid gap-4 py-6 md:grid-cols-[auto_1fr_1fr] md:gap-8">
            <span className="font-mono text-xs text-muted">
              {String(index + 1).padStart(2, "0")}
            </span>
            <div>
              <h2 className="text-base font-medium">{factor.name}</h2>
              <p className="mt-2 text-sm leading-relaxed text-muted">{factor.measured}</p>
            </div>
            <p className="text-sm leading-relaxed text-muted md:border-l md:border-rule md:pl-8">
              <span className="font-mono text-[0.625rem] uppercase tracking-wider text-band-elevated">
                Limit
              </span>
              <br />
              {factor.limit}
            </p>
          </div>
        ))}
      </div>

      <Link href="/analyze" className="mt-12 inline-block">
        <Button size="lg">Run an analysis</Button>
      </Link>
    </div>
  );
}
