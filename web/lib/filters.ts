import type { IndicatorRecord, Vulnerability } from "./schemas";

export type SortDir = "asc" | "desc";

export function normaliseQuery(q: string): string {
  return q.trim().toLowerCase().slice(0, 100);
}

export interface IndicatorFilter {
  query: string;
  state: string; // "" = any
  malware: string; // "" = any
}

export function filterIndicators(rows: IndicatorRecord[], f: IndicatorFilter): IndicatorRecord[] {
  const q = normaliseQuery(f.query);
  return rows.filter((r) =>
    (!q || r.value.includes(q) || r.malware.some((m) => m.toLowerCase().includes(q)) || (r.as_name ?? "").toLowerCase().includes(q)) &&
    (!f.state || r.score.state === f.state) &&
    (!f.malware || r.malware.includes(f.malware)),
  );
}

export interface CveFilter {
  query: string;
  ransomwareOnly: boolean;
  minEpss: number; // 0..1
}

export function filterCves(rows: Vulnerability[], f: CveFilter): Vulnerability[] {
  const q = normaliseQuery(f.query);
  return rows.filter((v) =>
    (!q || v.cve.toLowerCase().includes(q) || v.vendor.toLowerCase().includes(q) || v.product.toLowerCase().includes(q) || v.name.toLowerCase().includes(q)) &&
    (!f.ransomwareOnly || v.ransomware_use) &&
    (f.minEpss <= 0 || (v.epss ?? -1) >= f.minEpss),
  );
}

export type CveSort = "date_added" | "epss" | "cve";

export function sortCves(rows: Vulnerability[], key: CveSort, dir: SortDir): Vulnerability[] {
  const sign = dir === "asc" ? 1 : -1;
  return [...rows].sort((a, b) => {
    if (key === "epss") return sign * ((a.epss ?? -1) - (b.epss ?? -1)) || a.cve.localeCompare(b.cve);
    if (key === "cve") return sign * a.cve.localeCompare(b.cve, "en", { numeric: true });
    return sign * a.date_added.localeCompare(b.date_added) || a.cve.localeCompare(b.cve);
  });
}

/** Count of KEV additions per calendar month (UTC), for the last ``months`` months up to ``endIso``. */
export function monthlyCounts(rows: { date_added: string }[], endIso: string, months = 24): { month: string; count: number }[] {
  const end = new Date(endIso);
  const keys: string[] = [];
  for (let i = months - 1; i >= 0; i--) {
    const d = new Date(Date.UTC(end.getUTCFullYear(), end.getUTCMonth() - i, 1));
    keys.push(`${d.getUTCFullYear()}-${String(d.getUTCMonth() + 1).padStart(2, "0")}`);
  }
  const counts = new Map(keys.map((k) => [k, 0]));
  for (const r of rows) {
    const k = r.date_added.slice(0, 7);
    if (counts.has(k)) counts.set(k, (counts.get(k) ?? 0) + 1);
  }
  return keys.map((month) => ({ month, count: counts.get(month) ?? 0 }));
}

export function topCounts<T>(items: T[], key: (t: T) => string | string[], top = 10): { key: string; count: number }[] {
  const m = new Map<string, number>();
  for (const it of items) {
    const k = key(it);
    for (const one of Array.isArray(k) ? k : [k]) if (one) m.set(one, (m.get(one) ?? 0) + 1);
  }
  return [...m.entries()].map(([k, count]) => ({ key: k, count }))
    .sort((a, b) => b.count - a.count || a.key.localeCompare(b.key)).slice(0, top);
}
