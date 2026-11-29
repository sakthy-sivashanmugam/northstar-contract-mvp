// Minimal fetch wrapper for /api/v1.
// The access token lives only in this module's memory: never localStorage,
// sessionStorage or cookies. Reloading the page signs the user out by design.

const API_BASE = "/api/v1";

let accessToken: string | null = null;
let unauthorizedHandler: (() => void) | null = null;

export function setAccessToken(token: string | null): void {
  accessToken = token;
}

export function onUnauthorized(handler: (() => void) | null): void {
  unauthorizedHandler = handler;
}

export class ApiError extends Error {
  readonly status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

type QueryValue = string | number | undefined | null;

interface RequestOptions {
  method?: "GET" | "POST" | "PATCH";
  params?: Record<string, QueryValue>;
  body?: unknown;
  signal?: AbortSignal;
  /** Send the bearer token and treat 401 as an expired session (default true). */
  auth?: boolean;
}

function buildUrl(path: string, params?: Record<string, QueryValue>): string {
  const query = new URLSearchParams();
  for (const [key, value] of Object.entries(params ?? {})) {
    if (value !== undefined && value !== null && value !== "") query.set(key, String(value));
  }
  const qs = query.toString();
  return `${API_BASE}${path}${qs ? `?${qs}` : ""}`;
}

function messageFrom(body: unknown, status: number): string {
  if (body && typeof body === "object" && "detail" in body) {
    const detail = (body as { detail: unknown }).detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail) && detail.length > 0) {
      const fields = detail
        .map((item) => {
          const loc = (item as { loc?: unknown }).loc;
          return Array.isArray(loc) ? String(loc[loc.length - 1]).replace(/_/g, " ") : null;
        })
        .filter((field): field is string => Boolean(field) && field !== "body");
      return fields.length > 0
        ? `Some of the submitted values are not valid: ${[...new Set(fields)].join(", ")}.`
        : "Some of the submitted values are not valid.";
    }
  }
  return status >= 500 ? "The server ran into a problem." : `Request failed (${status}).`;
}

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = "GET", params, body, signal, auth = true } = options;
  const headers: Record<string, string> = { Accept: "application/json" };
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (auth && accessToken) headers.Authorization = `Bearer ${accessToken}`;

  let response: Response;
  try {
    response = await fetch(buildUrl(path, params), {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
      signal,
    });
  } catch (err) {
    if (err instanceof DOMException && err.name === "AbortError") throw err;
    throw new ApiError(0, "Couldn't reach the server. Check that the API is running, then try again.");
  }

  const payload: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    if (response.status === 401 && auth) unauthorizedHandler?.();
    throw new ApiError(response.status, messageFrom(payload, response.status));
  }
  return payload as T;
}
