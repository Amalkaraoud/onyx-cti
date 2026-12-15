"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import { StateBadge } from "@/components/StateBadge";
import { ErrorState, Loading, Unavailable } from "@/components/Status";
import { useDataset } from "@/lib/data";
import { filterIndicators } from "@/lib/filters";
import { ageInDays, formatAge, formatDate, score100 } from "@/lib/format";
import { STATES } from "@/lib/states";
import type { IndicatorRecord } from "@/lib/schemas";
import { ScrollRegion } from "@/components/ScrollRegion";

const NONE: IndicatorRecord[] = [];

const PAGE = 50;

export function Indicators() {
  const data = useDataset("indicators");
  const [query, setQuery] = useState("");
  const [state, setState] = useState("");
  const [malware, setMalware] = useState("");
  const [limit, setLimit] = useState(PAGE);

  const rows = data.status === "ready" ? data.data.indicators : NONE;
  const families = useMemo(() => [...new Set(rows.flatMap((r) => r.malware))].sort(), [rows]);
  const filtered = useMemo(() => filterIndicators(rows, { query, state, malware }), [rows, query, state, malware]);

  if (data.status === "loading") return <Loading what="indicators" />;
  if (data.status === "error") return <ErrorState error={data.error} />;
  if (!data.data.available) {
    return <Unavailable>The abuse.ch Feodo Tracker feed could not be collected when this edition was built. See the <Link href="/methodology/#sources">source status</Link>. The lab still works with synthetic scenarios.</Unavailable>;
  }

  return (
    <div className="stack">
      <p>
        {rows.length.toLocaleString("en-GB")} botnet command-and-control addresses from abuse.ch Feodo Tracker, scored at {formatDate(data.data.evaluated_at)}.
        One source means one lineage: these scores are capped by design until another independent source confirms them.
      </p>
      <form className="filters" role="search" onSubmit={(e) => e.preventDefault()}>
        <label className="field">Search address, malware or network
          <input type="search" value={query} onChange={(e) => { setQuery(e.target.value); setLimit(PAGE); }} placeholder="e.g. QakBot" />
        </label>
        <label className="field">Freshness
          <select value={state} onChange={(e) => setState(e.target.value)}>
            <option value="">Any</option>
            {Object.values(STATES).map((s) => <option key={s.key} value={s.key}>{s.label}</option>)}
          </select>
        </label>
        <label className="field">Malware family
          <select value={malware} onChange={(e) => setMalware(e.target.value)}>
            <option value="">Any</option>
            {families.map((f) => <option key={f} value={f}>{f}</option>)}
          </select>
        </label>
      </form>
      <p role="status" aria-live="polite" className="small">{filtered.length.toLocaleString("en-GB")} matching addresses.</p>
      <ScrollRegion label="Indicators table">
        <table>
          <caption className="sr-only">Indicators, highest confidence first</caption>
          <thead>
            <tr><th scope="col">Address</th><th scope="col" className="num">Score</th><th scope="col">Freshness</th><th scope="col">Malware</th><th scope="col">Last online</th><th scope="col">Network</th></tr>
          </thead>
          <tbody>
            {filtered.slice(0, limit).map((r) => (
              <tr key={r.value}>
                <td className="ioc"><Link href={`/indicators/view/?value=${encodeURIComponent(r.value)}`}>{r.value}</Link></td>
                <td className="num">{score100(r.score.composite)}</td>
                <td><StateBadge state={r.score.state} /></td>
                <td>{r.malware.join(", ") || "–"}</td>
                <td>{r.last_online ? `${formatDate(r.last_online)} (${formatAge(ageInDays(r.last_online, data.data.evaluated_at))} ago)` : "never reported online"}</td>
                <td className="small">{r.as_number ? `AS${r.as_number} ` : ""}{r.as_name ?? ""}{r.country ? ` · ${r.country}` : ""}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </ScrollRegion>
      {filtered.length > limit && <button type="button" className="btn btn-quiet" onClick={() => setLimit((l) => l + PAGE)}>Show {Math.min(PAGE, filtered.length - limit)} more</button>}
      <p className="small">Listed for defensive use only. Do not connect to these addresses. Addresses are reassigned: verify before blocking.</p>
    </div>
  );
}
