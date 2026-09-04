import type { MetadataRoute } from "next";

export const dynamic = "force-static";

export default function robots(): MetadataRoute.Robots {
  const base = process.env.NEXT_PUBLIC_SITE_URL ?? "http://localhost:3000";

  return {
    rules: {
      userAgent: "*",
      allow: "/",
      // Generated report pages are private to whoever ran the analysis.
      disallow: "/property/",
    },
    sitemap: `${base}/sitemap.xml`,
  };
}
