import type { MetadataRoute } from "next";

export const dynamic = "force-static";

/**
 * Only the stable, public marketing and product routes are listed. Report pages
 * (/property/[id]) are generated on demand from private analyses and are
 * deliberately excluded from the sitemap.
 */
export default function sitemap(): MetadataRoute.Sitemap {
  const base = process.env.NEXT_PUBLIC_SITE_URL ?? "http://localhost:3000";
  const now = new Date();
  const routes = ["", "/about", "/features", "/pricing", "/api", "/analyze", "/settings"];

  return routes.map((path) => ({
    url: `${base}${path}`,
    lastModified: now,
    changeFrequency: path === "" ? "weekly" : "monthly",
    priority: path === "" ? 1 : 0.6,
  }));
}
