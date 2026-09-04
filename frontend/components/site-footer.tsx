import Link from "next/link";

const COLUMNS = [
  {
    title: "Product",
    links: [
      { href: "/features", label: "Features" },
      { href: "/analyze", label: "Search a property" },
      { href: "/pricing", label: "Pricing" },
      { href: "/api", label: "API" },
    ],
  },
  {
    title: "Company",
    links: [
      { href: "/about", label: "About" },
      { href: "/settings", label: "Settings" },
    ],
  },
];

export function SiteFooter() {
  return (
    <footer className="mt-24 border-t border-rule bg-surface">
      <div className="shell grid gap-10 py-14 md:grid-cols-4">
        <div className="md:col-span-2">
          <p className="font-serif text-lg">FloodFax</p>
          <p className="mt-3 max-w-sm text-sm leading-relaxed text-muted">
            Environmental due diligence for property buyers. Every score is derived from named
            public datasets and ships with the evidence behind it.
          </p>
        </div>
        {COLUMNS.map((column) => (
          <div key={column.title}>
            <p className="eyebrow">{column.title}</p>
            <ul className="mt-3 space-y-2">
              {column.links.map((link) => (
                <li key={link.href}>
                  <Link href={link.href} className="text-sm text-muted transition-colors hover:text-ink">
                    {link.label}
                  </Link>
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>
      <div className="border-t border-rule">
        <div className="shell flex flex-col gap-2 py-5 text-xs text-muted md:flex-row md:items-center md:justify-between">
          <p>
            Elevation: Copernicus DEM. Rainfall: ERA5 via Open-Meteo. Map data: © OpenStreetMap
            contributors, ODbL.
          </p>
          <p>Risk assessment only. Not a survey, valuation, or insurance quotation.</p>
        </div>
      </div>
    </footer>
  );
}
