/**
 * The ONLY place in this app that issues an HTTP request to the backend, and it
 * only ever talks to api-gateway — per the master prompt's section 4 rule that
 * the frontend calls the gateway, never an individual service directly. Every
 * page/hook goes through this client.
 */

const GATEWAY_URL = process.env.NEXT_PUBLIC_API_GATEWAY_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  status: number;
  body: unknown;

  constructor(status: number, body: unknown) {
    const detail = typeof body === "object" && body !== null && "detail" in body ? (body as { detail: unknown }).detail : body;
    super(typeof detail === "string" ? detail : JSON.stringify(detail));
    this.status = status;
    this.body = body;
  }
}

function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem("medilink_token");
}

async function request<T>(
  method: string,
  path: string,
  options: { json?: unknown; query?: Record<string, string | undefined>; formData?: FormData } = {}
): Promise<T> {
  const url = new URL(`${GATEWAY_URL}${path}`);
  if (options.query) {
    for (const [key, value] of Object.entries(options.query)) {
      if (value !== undefined) url.searchParams.set(key, value);
    }
  }

  const token = getToken();
  const headers: Record<string, string> = {};
  if (token) headers["Authorization"] = `Bearer ${token}`;

  let body: BodyInit | undefined;
  if (options.formData) {
    body = options.formData;
  } else if (options.json !== undefined) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(options.json);
  }

  const resp = await fetch(url.toString(), { method, headers, body });

  if (!resp.ok) {
    let parsedBody: unknown = null;
    try {
      parsedBody = await resp.json();
    } catch {
      parsedBody = await resp.text();
    }
    throw new ApiError(resp.status, parsedBody);
  }

  if (resp.status === 204) return undefined as T;
  return (await resp.json()) as T;
}

export const api = {
  get: <T>(path: string, query?: Record<string, string | undefined>) => request<T>("GET", path, { query }),
  post: <T>(path: string, json?: unknown, query?: Record<string, string | undefined>) =>
    request<T>("POST", path, { json, query }),
  put: <T>(path: string, json?: unknown) => request<T>("PUT", path, { json }),
  postForm: <T>(path: string, formData: FormData) => request<T>("POST", path, { formData }),
};
