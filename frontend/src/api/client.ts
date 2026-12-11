// The one place that talks HTTP. Everything else gets typed data or an ApiError.

export type FieldError = { field: string; message: string };

export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    message: string,
    readonly errors: FieldError[] = [],
  ) {
    super(message);
    this.name = "ApiError";
  }

  /** Field name -> message, ready to show under the matching input. */
  get fieldErrors(): Record<string, string> {
    return Object.fromEntries(this.errors.map((e) => [e.field, e.message]));
  }
}

// Empty in dev (Vite proxies /api); set VITE_API_URL for a deployed frontend.
const BASE = import.meta.env.VITE_API_URL || window.location.origin;

let token: string | null = null;
let expired: () => void = () => {};

export function setToken(value: string | null) {
  token = value;
}

export function onSessionExpired(fn: () => void) {
  expired = fn;
}

type Options = {
  method?: string;
  body?: unknown;
  params?: Record<string, string | number | undefined | null>;
};

export async function api<T>(path: string, { method = "GET", body, params }: Options = {}): Promise<T> {
  const url = new URL(path, BASE);
  for (const [key, value] of Object.entries(params ?? {})) {
    if (value !== undefined && value !== null && value !== "") url.searchParams.set(key, String(value));
  }

  const headers: Record<string, string> = {};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (token) headers.Authorization = `Bearer ${token}`;

  let res: Response;
  try {
    res = await fetch(url, { method, headers, body: body === undefined ? undefined : JSON.stringify(body) });
  } catch {
    throw new ApiError(0, "NETWORK", "Can't reach the server. Check your connection and try again.");
  }

  if (res.status === 204) return undefined as T;
  const data = await res.json().catch(() => null);
  if (res.ok) return data as T;

  // Only a request made with a token can mean "your session ended"; a bad login can't.
  if (res.status === 401 && token) expired();
  throw new ApiError(
    res.status,
    data?.code ?? "UNKNOWN",
    data?.detail ?? `Request failed (${res.status})`,
    data?.errors ?? [],
  );
}
