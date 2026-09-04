import type { Metadata, Viewport } from "next";

// Self-hosted fonts (resolved at install time from npm, not fetched from Google
// at build time) so the build is reproducible and works offline / in CI behind
// a locked-down network. One superfamily in three roles: Serif for report
// headings (this is a document), Sans for the interface, Mono for every
// measured value. Plex is an institutional face designed for engineering
// documentation, which is exactly the register a property risk report holds.
import "@fontsource-variable/ibm-plex-sans";
import "@fontsource/ibm-plex-serif/400.css";
import "@fontsource/ibm-plex-serif/600.css";
import "@fontsource/ibm-plex-mono/400.css";
import "@fontsource/ibm-plex-mono/500.css";

import { Providers } from "@/components/providers";
import { SiteFooter } from "@/components/site-footer";
import { SiteNav } from "@/components/site-nav";
import { themeScript } from "@/components/theme-provider";

import "./globals.css";

export const metadata: Metadata = {
  metadataBase: new URL(process.env.NEXT_PUBLIC_SITE_URL ?? "http://localhost:3000"),
  title: {
    default: "FloodFax — property flood and environmental risk reports",
    template: "%s — FloodFax",
  },
  description:
    "Check whether a property floods before you buy it. Terrain, drainage, rainfall history and satellite water observations, in one sourced report.",
  openGraph: {
    title: "FloodFax",
    description:
      "Property flood and environmental risk reports, built from public geospatial datasets.",
    type: "website",
  },
  robots: { index: true, follow: true },
};

export const viewport: Viewport = {
  themeColor: [
    { media: "(prefers-color-scheme: light)", color: "#F6F7F7" },
    { media: "(prefers-color-scheme: dark)", color: "#0B1315" },
  ],
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: themeScript }} />
      </head>
      <body className="min-h-screen">
        <Providers>
          <a
            href="#main"
            className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-50 focus:rounded-md focus:bg-ink focus:px-4 focus:py-2 focus:text-paper"
          >
            Skip to content
          </a>
          <SiteNav />
          <main id="main">{children}</main>
          <SiteFooter />
        </Providers>
      </body>
    </html>
  );
}
