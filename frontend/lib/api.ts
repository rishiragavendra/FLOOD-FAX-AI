import type {
  AnalysisReport,
  AnalysisSummary,
  PropertyLocation,
  ProblemDetail,
} from "./types";

// Empty string = same-origin relative requests (/api/...). This is the default
// when the frontend is served by the backend as a single app. Set
// NEXT_PUBLIC_API_URL only when running the frontend on a separate origin.
const BASE = process.env.NEXT_PUBLIC_API_URL ?? "";

export class ApiError extends Error {
  readonly status: number;
  readonly hint: string | null;

  constructor(problem: ProblemDetail) {
    super(problem.detail);
    this.name = "ApiError";
    this.status = problem.status;
    this.hint = problem.hint;
    this.title = problem.title;
  }

  title: string;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${BASE}${path}`, {
      ...init,
      headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    });
  } catch {
    throw new ApiError({
      title: "The analysis service is unreachable",
      detail: `No response from ${BASE || "the server"}.`,
      status: 0,
      hint: "Make sure the server is running (./run.sh), or check NEXT_PUBLIC_API_URL.",
    });
  }

  if (!response.ok) {
    let problem: ProblemDetail = {
      title: "Request failed",
      detail: `The service returned ${response.status}.`,
      status: response.status,
      hint: null,
    };
    try {
      const body = (await response.json()) as Partial<ProblemDetail>;
      problem = { ...problem, ...body, status: response.status };
    } catch {
      /* the body was not JSON; the default problem stands */
    }
    throw new ApiError(problem);
  }

  return (await response.json()) as T;
}

export const api = {
  health: () =>
    request<{
      status: string;
      version: string;
      environment: string;
      integrations: Record<string, boolean>;
    }>("/api/health"),

  geocode: (query: string) =>
    request<PropertyLocation>(`/api/geocode?q=${encodeURIComponent(query)}`),

  analyse: (query: string, options?: { label?: string; refresh?: boolean }) =>
    request<AnalysisReport>("/api/analyses", {
      method: "POST",
      body: JSON.stringify({
        query,
        label: options?.label ?? null,
        refresh: options?.refresh ?? false,
      }),
    }),

  report: (id: string) => request<AnalysisReport>(`/api/analyses/${id}`),

  recent: (limit = 12) => request<AnalysisSummary[]>(`/api/analyses?limit=${limit}`),

  pdfUrl: (id: string) => `${BASE}/api/analyses/${id}/report.pdf`,
};

export const apiBaseUrl = BASE;
