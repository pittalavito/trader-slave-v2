import createClient from "openapi-fetch";
import type { paths } from "./schema";

/** Typed API client. Calls go to /api: Vite (in development) and Caddy (on the server) forward them to the backend. */
export const api = createClient<paths>({
  baseUrl: `${window.location.origin}/api`,
  fetch: (request) => globalThis.fetch(request), // looked up at call time, so tests can replace it
});

/** Error shape returned by the backend for every expected failure. */
export type ApiErrorBody = { error: { code: string; message: string; details: Record<string, unknown> } };

export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
  ) {
    super(code);
  }
}

/** Returns the data of a call or throws an ApiError with the backend's error code. */
export async function unwrap<T>(call: Promise<{ data?: T; error?: unknown; response: Response }>): Promise<T> {
  const { data, error, response } = await call;
  if (error !== undefined || data === undefined) {
    const code = (error as Partial<ApiErrorBody> | undefined)?.error?.code ?? "unexpected_error";
    throw new ApiError(response.status, code);
  }
  return data;
}
