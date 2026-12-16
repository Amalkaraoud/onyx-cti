export interface Scale {
  (v: number): number;
  domain: [number, number];
  range: [number, number];
}

export function linearScale(domain: [number, number], range: [number, number]): Scale {
  const [d0, d1] = domain;
  const [r0, r1] = range;
  const span = d1 - d0 || 1;
  const f = ((v: number) => r0 + ((v - d0) / span) * (r1 - r0)) as Scale;
  f.domain = domain;
  f.range = range;
  return f;
}

/** Up to ``count`` evenly spaced "nice" ticks covering the domain. */
export function niceTicks(min: number, max: number, count = 5): number[] {
  if (!Number.isFinite(min) || !Number.isFinite(max)) return [];
  if (min === max) return [min];
  const raw = (max - min) / Math.max(1, count);
  const mag = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((s) => s >= raw) ?? raw;
  const out: number[] = [];
  for (let v = Math.ceil(min / step) * step; v <= max + step * 1e-9; v += step) out.push(Number(v.toFixed(10)));
  return out;
}

/** Day-aligned time ticks (ms since epoch), at most ``count`` of them. */
export function timeTicks(min: number, max: number, count = 6): number[] {
  const day = 86_400_000;
  if (!(max > min)) return [min];
  const days = (max - min) / day;
  const candidates = [1 / 8, 1 / 4, 1 / 2, 1, 2, 3, 7, 14, 30, 61, 91, 182, 365];
  const stepDays = candidates.find((c) => days / c <= count) ?? Math.ceil(days / count);
  const step = stepDays * day;
  const out: number[] = [];
  for (let t = Math.ceil(min / step) * step; t <= max; t += step) out.push(t);
  return out;
}

export function linePath(points: [number, number][]): string {
  return points.map(([x, y], i) => `${i ? "L" : "M"}${x.toFixed(2)},${y.toFixed(2)}`).join("");
}

/** Closed area between an upper and a lower line (for uncertainty bands). */
export function bandPath(upper: [number, number][], lower: [number, number][]): string {
  if (!upper.length) return "";
  return `${linePath(upper)}L${[...lower].reverse().map(([x, y]) => `${x.toFixed(2)},${y.toFixed(2)}`).join("L")}Z`;
}

export function shortDate(ms: number, withTime = false): string {
  const d = new Date(ms);
  const m = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][d.getUTCMonth()];
  const base = `${d.getUTCDate()} ${m}`;
  return withTime ? `${base} ${String(d.getUTCHours()).padStart(2, "0")}h` : base;
}
