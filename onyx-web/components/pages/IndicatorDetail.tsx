"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useState } from "react";
import { LineChart } from "@/components/charts/LineChart";
import { EngineStatusLine } from "@/components/lab/EngineStatusLine";
import { ScoreBreakdown } from "@/components/ScoreBreakdown";
import { ErrorState, Loading } from "@/components/Status";
import { useDataset } from "@/lib/data";
import { runEngine } from "@/lib/engine";
import { formatDateTime } from "@/lib/format";
import type { TimelinePoint } from "@/lib/schemas";

export function IndicatorDetail() {
  const value = useSearchParams().get("value") ?? "";
  const data = useDataset("indicators");
  const [timeline, setTimeline] = useState<TimelinePoint[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  if (data.status === "loading") return <Loading what="the indicator" />;
  if (data.status === "error") return <ErrorState error={data.error} />;
  const rec = data.data.indicators.find((r) => r.value === value);
  if (!rec) return <ErrorState error={`No indicator "${value.slice(0, 80)}" in this edition.`} />;

  async function replay() {
    if (!rec || !data || data.status !== "ready") return;
    setBusy(true);
    setError(null);
    const start = Date.parse(rec.first_seen);
    const end = Date.parse(data.data.evaluated_at);
    const step = Math.max(6, Math.ceil((end - start) / 3_600_000 / 200)); // at most ~200 points
    const r = await runEngine<{ points: TimelinePoint[] }>({ op: "timeline", type: rec.type, observations: rec.observations, end: data.data.evaluated_at, step_hours: step });
    if (r.ok) setTimeline(r.result.points);
    else setError(r.error);
    setBusy(false);
  }

  return (
    <div className="stack">
      <p><Link href="/indicators/">← All indicators</Link></p>
      <h1 className="ioc" style={{ fontSize: "2rem" }}>{rec.value}</h1>
      <div className="grid grid-2">
        <section className="panel"><h2 style={{ marginTop: 0 }}>Confidence</h2><ScoreBreakdown score={rec.score} /></section>
        <section className="panel">
          <h2 style={{ marginTop: 0 }}>What the source says</h2>
          <dl className="kv">
            <dt>Type</dt><dd>{rec.type}</dd>
            <dt>Malware family</dt><dd>{rec.malware.join(", ") || "not stated"}</dd>
            <dt>Ports</dt><dd>{rec.ports.join(", ") || "not stated"}</dd>
            <dt>Source status</dt><dd>{rec.status}</dd>
            <dt>First seen</dt><dd>{formatDateTime(rec.first_seen)}</dd>
            <dt>Last online</dt><dd>{formatDateTime(rec.last_online)}</dd>
            <dt>Network</dt><dd>{rec.as_number ? `AS${rec.as_number}` : "unknown"} {rec.as_name ?? ""} {rec.country ? `(${rec.country})` : ""}</dd>
          </dl>
          <h3>Observations</h3>
          <ul>
            {rec.observations.map((o, i) => (
              <li key={i}>
                <strong>{o.source}</strong>: {o.verdict ?? "malicious"}, first seen {formatDateTime(o.first_seen)}, last seen {formatDateTime(o.last_seen)}.
                {o.reference && <> Reference: <a href={o.reference} rel="noopener noreferrer nofollow">source record</a> (abuse.ch page, not the address).</>}
              </li>
            ))}
          </ul>
        </section>
      </div>
      <section className="panel">
        <h2 style={{ marginTop: 0 }}>Score history</h2>
        <p>Replays the score from the first observation to today with the platform&apos;s Python engine, running in your browser.</p>
        <EngineStatusLine />
        {!timeline && <button type="button" className="btn" onClick={replay} disabled={busy}>{busy ? "Computing…" : "Replay the score history"}</button>}
        {error && <div className="notice" role="alert">The engine refused the request: {error}</div>}
        {timeline && (
          <LineChart title={`Confidence of ${rec.value} over time`} description="Score replayed at regular intervals from the first observation." series={[{ label: rec.value, color: "#0072B2", points: timeline.map((p) => ({ t: Date.parse(p.at), y: p.composite, band: p.band, event: p.event })) }]} />
        )}
      </section>
    </div>
  );
}
