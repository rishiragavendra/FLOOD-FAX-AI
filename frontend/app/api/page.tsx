import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "API",
  description: "Score properties programmatically with the FloodFax HTTP API.",
};

const ENDPOINTS = [
  {
    method: "POST",
    path: "/api/analyses",
    body: `{ "query": "13.0827, 80.2707", "refresh": false }`,
    description:
      "Runs the full analysis and stores the report. Accepts an address, a coordinate pair, or a Google Maps URL. Returns the complete report document.",
  },
  {
    method: "GET",
    path: "/api/analyses/{id}",
    body: null,
    description: "Fetches a stored report by id.",
  },
  {
    method: "GET",
    path: "/api/analyses/{id}/report.pdf",
    body: null,
    description: "Returns the rendered PDF for a stored report.",
  },
  {
    method: "GET",
    path: "/api/geocode?q=",
    body: null,
    description:
      "Resolves an address, coordinate pair or Maps link to a point without running an analysis. Useful for previewing a pin.",
  },
  {
    method: "GET",
    path: "/api/health",
    body: null,
    description:
      "Reports which integrations are configured on the deployment — satellite history and AI narrative are optional.",
  },
];

export default function ApiPage() {
  return (
    <div className="shell py-16">
      <p className="eyebrow">API</p>
      <h1 className="mt-3 text-title">Score properties programmatically.</h1>
      <p className="mt-4 max-w-prose text-muted">
        The same engine the dashboard uses, over plain HTTP with JSON. Responses carry the score,
        the reasoning, the evidence and the source status for every factor — so you can store the
        justification alongside the number, which is usually what an auditor asks for.
      </p>

      <div className="mt-12 space-y-8">
        {ENDPOINTS.map((endpoint) => (
          <div key={endpoint.path} className="border-t border-rule pt-5">
            <p className="font-mono text-sm">
              <span className="text-hydro">{endpoint.method}</span>{" "}
              <span>{endpoint.path}</span>
            </p>
            <p className="mt-2 max-w-prose text-sm leading-relaxed text-muted">
              {endpoint.description}
            </p>
            {endpoint.body ? (
              <pre className="mt-3 overflow-x-auto rounded-md bg-raised p-4 font-mono text-xs">
                {endpoint.body}
              </pre>
            ) : null}
          </div>
        ))}
      </div>

      <section className="mt-16">
        <h2 className="text-lg">Example</h2>
        <pre className="mt-4 overflow-x-auto rounded-md border border-rule bg-raised p-5 font-mono text-xs leading-relaxed">
{`curl -X POST http://localhost:8000/api/analyses \\
  -H "Content-Type: application/json" \\
  -d '{"query": "Velachery, Chennai"}' | jq '{
    id,
    flood: .flood_risk.score,
    band: .flood_risk.band,
    why: .flood_risk.reasoning,
    confidence
  }'`}
        </pre>
      </section>

      <section className="mt-14">
        <h2 className="text-lg">Response shape</h2>
        <p className="mt-3 max-w-prose text-sm leading-relaxed text-muted">
          Every metric carries <span className="font-mono">score</span>,{" "}
          <span className="font-mono">direction</span> (whether higher or lower is better),{" "}
          <span className="font-mono">band</span>, <span className="font-mono">reasoning</span>,{" "}
          <span className="font-mono">evidence[]</span>, <span className="font-mono">confidence</span>{" "}
          and <span className="font-mono">availability</span>. A metric whose inputs were missing is
          returned with availability <span className="font-mono">unavailable</span> rather than a
          fabricated score. Interactive schemas are served at{" "}
          <span className="font-mono">/docs</span> on the backend.
        </p>
      </section>

      <section className="mt-14">
        <h2 className="text-lg">Rate limits and fair use</h2>
        <p className="mt-3 max-w-prose text-sm leading-relaxed text-muted">
          Analyses hit public geodata endpoints that are shared infrastructure. The service caches
          identical requests for twelve hours and paces elevation batches to one request per second.
          If you are scoring a portfolio, use the institution plan so that we can point the
          deployment at dedicated tiles instead of the community mirrors.
        </p>
      </section>
    </div>
  );
}
