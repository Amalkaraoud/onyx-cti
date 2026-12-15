/**
 * Client for the ONYX CTI Community API.
 *
 * The access token lives in memory only (never localStorage or cookies): closing or
 * reloading the tab signs the analyst out. Free hosting puts the API to sleep when
 * idle, so `wake()` polls the health endpoint and reports progress instead of failing.
 */
import { z } from "zod";
import { API_URL } from "./config";
import { scoreSchema } from "./schemas";

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

export const healthSchema = z.object({
  status: z.string(),
  database: z.string(),
  version: z.string(),
  algorithm_version: z.string(),
  read_only: z.boolean(),
});

export const indicatorSummarySchema = z.object({
  id: z.number(),
  kind: z.string(),
  value: z.string(),
  display: z.string(),
  title: z.string(),
  tags: z.array(z.string()),
  synthetic: z.boolean(),
  observations: z.number(),
  score: z.number(),
  state: z.string(),
  independent_lineages: z.number(),
  copies_ignored: z.number(),
  summary: z.string(),
});

export const indicatorListSchema = z.object({ total: z.number(), items: z.array(indicatorSummarySchema) });

export const apiObservationSchema = z.object({
  id: z.number(),
  source: z.string(),
  upstream: z.string().nullable(),
  verdict: z.string(),
  grade: z.string().nullable(),
  first_seen: z.string().nullable(),
  last_seen: z.string().nullable(),
  published: z.string().nullable(),
  created_by: z.string(),
});

export const indicatorDetailSchema = indicatorSummarySchema.extend({
  observations: z.array(apiObservationSchema),
  decisions: z.array(z.object({ id: z.number(), score: z.number(), note: z.string(), author: z.string(), at: z.string().nullable() })),
  explanation: scoreSchema,
  created_by: z.string(),
});

export const tokenSchema = z.object({ access_token: z.string(), expires_at: z.string(), role: z.string() });

export const auditSchema = z.object({
  items: z.array(z.object({
    id: z.number(), at: z.string().nullable(), actor: z.string(), action: z.string(), target: z.string(), client: z.string(),
  })),
});

export type Health = z.infer<typeof healthSchema>;
export type IndicatorSummary = z.infer<typeof indicatorSummarySchema>;
export type IndicatorDetail = z.infer<typeof indicatorDetailSchema>;
export type Session = { username: string; role: string; token: string; expiresAt: string };

const TIMEOUT_MS = 20_000;

function detailOf(body: unknown, status: number): string {
  if (body && typeof body === "object" && "detail" in body) {
    const d = (body as { detail: unknown }).detail;
    if (typeof d === "string") return d;
    if (Array.isArray(d)) {
      return d.map((e) => (e && typeof e === "object" && "msg" in e ? String((e as { msg: unknown }).msg) : "")).filter(Boolean).join("; ");
    }
  }
  return `request failed (${status})`;
}

export async function request<T>(schema: z.ZodType<T>, path: string, init: { method?: string; body?: unknown; token?: string } = {}): Promise<T> {
  if (!API_URL) throw new ApiError(0, "no API configured for this build");
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), TIMEOUT_MS);
  try {
    const res = await fetch(`${API_URL}${path}`, {
      method: init.method ?? "GET",
      headers: {
        Accept: "application/json",
        ...(init.body !== undefined ? { "Content-Type": "application/json" } : {}),
        ...(init.token ? { Authorization: `Bearer ${init.token}` } : {}),
      },
      body: init.body !== undefined ? JSON.stringify(init.body) : undefined,
      signal: ctrl.signal,
      credentials: "omit",
      referrerPolicy: "no-referrer",
    });
    const body: unknown = await res.json().catch(() => null);
    if (!res.ok) throw new ApiError(res.status, detailOf(body, res.status));
    return schema.parse(body);
  } catch (e) {
    if (e instanceof ApiError) throw e;
    if (e instanceof DOMException && e.name === "AbortError") throw new ApiError(0, "the API did not answer in time");
    if (e instanceof z.ZodError) throw new ApiError(0, "the API answered in an unexpected format");
    throw new ApiError(0, "the API could not be reached");
  } finally {
    clearTimeout(timer);
  }
}

/** Poll /api/health until the API answers, for up to `maxSeconds` (a sleeping free instance needs about a minute). */
export async function wake(onProgress: (seconds: number) => void, maxSeconds = 120): Promise<Health> {
  const start = Date.now();
  let last: unknown;
  while ((Date.now() - start) / 1000 < maxSeconds) {
    try {
      return await request(healthSchema, "/api/health");
    } catch (e) {
      last = e;
      onProgress(Math.max(1, Math.round((Date.now() - start) / 1000)));
      await new Promise((r) => setTimeout(r, 4000));
    }
  }
  throw last instanceof Error ? last : new ApiError(0, "the API did not wake up");
}

export async function signIn(username: string, password: string): Promise<Session> {
  const t = await request(tokenSchema, "/api/auth/token", { method: "POST", body: { username, password } });
  return { username, role: t.role, token: t.access_token, expiresAt: t.expires_at };
}
