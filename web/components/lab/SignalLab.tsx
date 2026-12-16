"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import { LineChart, type Series } from "@/components/charts/LineChart";
import { ScoreBreakdown } from "@/components/ScoreBreakdown";
import { StateBadge } from "@/components/StateBadge";
import { ErrorState, Loading, SyntheticNotice } from "@/components/Status";
import { useDataset } from "@/lib/data";
import { runEngine } from "@/lib/engine";
import { formatDateTime, score100 } from "@/lib/format";
import type { Observation, Scenario, Score, TimelinePoint } from "@/lib/schemas";
import { SERIES_COLORS } from "@/lib/states";
import { EngineStatusLine } from "./EngineStatusLine";

interface Edit {
  enabled: boolean[];
  dispute: boolean;
  analyst: number | null;
  halfLife: number | null;
}

interface Computed {
  timeline: TimelinePoint[];
  final: Score;
}

const HALF_LIFE_PRESETS: { value: number | null; label: string }[] = [
  { value: null, label: "Default for this type (72 hours for an IP address)" },
  { value: 12, label: "Short: 12 hours" },
  { value: 24, label: "One day" },
  { value: 168, label: "Long: 7 days" },
];

const GUIDE: Record<string, string[]> = {
  "same-start-divergent": [
    "Both addresses start at the same score: one reliable feed reported each of them on the same day.",
    "Move along the timeline. The first address gains independent confirmations; each one lifts the score and resets freshness.",
    "The second is never seen again. Its freshness halves every 72 hours, the default half-life of an IP address.",
    "On day 12 a fictional vendor reports it as a false positive. The dispute multiplier cuts what is left.",
    "Open the evidence editor and remove the confirmations of the first address: the curves converge. The difference comes from evidence, not from the starting score.",
  ],
  "copies-vs-independent": [
    "The first address appears in five feeds; the second in three. A tool that counts mentions would rank the first one higher.",
    "ONYX traces the four aggregators back to the original report and counts one lineage. Look at 'Copies not counted'.",
    "The second address has three sources that each observed it themselves: corroboration rises from 0.50 to 0.88.",
    "In the editor, untick the copies of the first address: its score does not change, because copies never counted.",
  ],
};

function toSeries(label: string, color: string, points: TimelinePoint[], dash?: string): Series {
  return {
    label, color, dash,
    points: points.map((p) => ({ t: Date.parse(p.at), y: p.composite, band: p.band, event: p.event })),
  };
}

function editedObservations(base: Observation[], edit: Edit, endIso: string): Observation[] {
  const kept = base.filter((_, i) => edit.enabled[i]);
  if (edit.dispute) {
    const at = new Date(Date.parse(endIso) - 2 * 86_400_000).toISOString().replace(".000Z", "Z");
    kept.push({ source: "demo-vendor-review", verdict: "false_positive", published: at, reference: "What-if dispute added in the lab" });
  }
  return kept;
}

export function SignalLab() {
  const data = useDataset("scenarios");
  const params = useSearchParams();
  const router = useRouter();
  const wanted = params.get("scenario");
  const [selected, setSelected] = useState<number | null>(null);
  const [editing, setEditing] = useState(params.get("edit") === "1");
  const [edits, setEdits] = useState<Record<string, Edit>>({});
  const [computed, setComputed] = useState<Record<string, Computed>>({});
  const [busy, setBusy] = useState(false);
  const [engineError, setEngineError] = useState<string | null>(null);

  const scenarios = data.status === "ready" ? data.data.scenarios : [];
  const scenario: Scenario | undefined = scenarios.find((s) => s.id === wanted) ?? scenarios[0];

  useEffect(() => {
    setSelected(null);
    setComputed({});
    setEngineError(null);
  }, [scenario?.id]);

  const editFor = (i: number): Edit => {
    const key = `${scenario?.id}:${i}`;
    const ind = scenario?.indicators[i];
    return edits[key] ?? { enabled: ind ? ind.observations.map(() => true) : [], dispute: false, analyst: null, halfLife: null };
  };
  const setEdit = (i: number, patch: Partial<Edit>) =>
    setEdits((prev) => ({ ...prev, [`${scenario?.id}:${i}`]: { ...editFor(i), ...patch } }));

  const series = useMemo(() => {
    if (!scenario) return [];
    return scenario.indicators.flatMap((ind, i) => {
      const color = SERIES_COLORS[i % SERIES_COLORS.length] ?? "#000";
      const out = [toSeries(ind.label, color, ind.timeline)];
      const c = computed[`${scenario.id}:${i}`];
      if (c) out.push(toSeries(`${ind.label} (edited)`, color, c.timeline, "6 4"));
      return out;
    });
  }, [scenario, computed]);

  if (data.status === "loading") return <Loading what="lab scenarios" />;
  if (data.status === "error") return <ErrorState error={data.error} />;
  if (!scenario) return <ErrorState error="The dataset contains no scenario." />;

  const pointAt = (tl: TimelinePoint[], t: number | null) => (t === null ? tl[tl.length - 1] : tl.find((p) => Date.parse(p.at) === t)) ?? tl[tl.length - 1];

  async function recompute() {
    if (!scenario) return;
    setBusy(true);
    setEngineError(null);
    const next: Record<string, Computed> = {};
    for (const [i, ind] of scenario.indicators.entries()) {
      const e = editFor(i);
      const obs = editedObservations(ind.observations, e, scenario.evaluated_at);
      if (!obs.length) {
        setEngineError(`${ind.label}: keep at least one observation.`);
        setBusy(false);
        return;
      }
      const common = {
        type: ind.type, observations: obs,
        analyst: e.analyst, half_life_hours: e.halfLife,
      };
      const [tl, sc] = await Promise.all([
        runEngine<{ points: TimelinePoint[] }>({ op: "timeline", ...common, end: scenario.evaluated_at, step_hours: scenario.step_hours }),
        runEngine<Score>({ op: "score", ...common, now: scenario.evaluated_at }),
      ]);
      if (!tl.ok || !sc.ok) {
        setEngineError(!tl.ok ? tl.error : !sc.ok ? sc.error : "unknown error");
        setBusy(false);
        return;
      }
      next[`${scenario.id}:${i}`] = { timeline: tl.result.points, final: sc.result };
    }
    setComputed(next);
    setBusy(false);
  }

  return (
    <div className="stack">
      <div className="row" role="group" aria-label="Choose a scenario">
        {scenarios.map((s) => (
          <button key={s.id} type="button" className="btn btn-quiet" aria-pressed={s.id === scenario.id}
            onClick={() => router.replace(`?scenario=${s.id}${editing ? "&edit=1" : ""}`, { scroll: false })}>
            {s.title}
          </button>
        ))}
      </div>

      <SyntheticNotice>
        These addresses come from the documentation ranges reserved by RFC 5737 and the events are invented to isolate one effect.
        The scores are computed by the real ONYX engine, evaluated at {formatDateTime(scenario.evaluated_at)}.
      </SyntheticNotice>

      <h2 style={{ marginTop: "0.5rem" }}>{scenario.question}</h2>

      <div className="grid grid-2">
        {scenario.indicators.map((ind, i) => {
          const c = computed[`${scenario.id}:${i}`];
          const p = pointAt(c ? c.timeline : ind.timeline, selected);
          return (
            <article key={ind.label} className="panel" aria-label={`Indicator ${ind.label}`}>
              <div className="spread">
                <h3 style={{ margin: 0 }}>
                  <span aria-hidden="true" style={{ display: "inline-block", width: 14, height: 14, background: SERIES_COLORS[i], marginRight: 8, verticalAlign: "-1px" }} />
                  <span className="ioc">{ind.label}</span>
                </h3>
                {p && <StateBadge state={p.state} />}
              </div>
              <p className="small" style={{ marginTop: "0.4rem" }}>{ind.story}</p>
              {p && (
                <dl className="kv">
                  <dt>{selected === null ? "Score now" : `Score on ${formatDateTime(p.at)}`}</dt>
                  <dd><strong style={{ fontSize: "1.4rem" }}>{score100(p.composite)}</strong>/100 (band {score100(p.band[0])}–{score100(p.band[1])}){c && " · edited"}</dd>
                  <dt>Feeds mentioning it</dt><dd>{ind.naive_mentions}</dd>
                  <dt>Independent sources</dt><dd>{p.independent}</dd>
                  {p.event && <><dt>Event</dt><dd>{p.event}</dd></>}
                  {p.reasons.length > 0 && <><dt>Why it moved</dt><dd><ul style={{ margin: 0, paddingLeft: "1.1rem" }}>{p.reasons.map((r) => <li key={r}>{r}</li>)}</ul></dd></>}
                </dl>
              )}
            </article>
          );
        })}
      </div>

      <div className="panel">
        <LineChart
          title="Confidence over time (0 to 100), with uncertainty bands"
          description={`Scores of ${scenario.indicators.map((i) => i.label).join(" and ")} from ${formatDateTime(scenario.indicators[0]?.timeline[0]?.at)} to ${formatDateTime(scenario.evaluated_at)}.`}
          series={series}
          selected={selected}
          onSelect={setSelected}
        />
        <div className="row" style={{ marginTop: "0.6rem" }}>
          <button type="button" className="btn btn-quiet" onClick={() => setSelected(null)} disabled={selected === null}>Back to the latest point</button>
          <span className="small">Point at the chart, or focus it and use the arrow keys, to read the score at any time.</span>
        </div>
      </div>

      <section className="panel" aria-labelledby="guide">
        <h3 id="guide" style={{ marginTop: 0 }}>What to look at</h3>
        <ol>{(GUIDE[scenario.id] ?? []).map((g) => <li key={g}>{g}</li>)}</ol>
      </section>

      <section aria-labelledby="editor">
        <div className="spread">
          <h2 id="editor">Change the evidence</h2>
          <button type="button" className="btn" aria-expanded={editing} aria-controls="editor-panel" onClick={() => setEditing((v) => !v)}>
            {editing ? "Hide the editor" : "Open the editor"}
          </button>
        </div>
        <p>The editor reruns the Python scoring engine of the platform inside your browser. Nothing leaves your machine.</p>
        {editing && (
          <div id="editor-panel" className="stack">
            <EngineStatusLine />
            <div className="grid grid-2">
              {scenario.indicators.map((ind, i) => {
                const e = editFor(i);
                return (
                  <fieldset key={ind.label} className="panel">
                    <legend><strong className="ioc">{ind.label}</strong></legend>
                    <p className="small" style={{ margin: "0 0 0.4rem" }}>Statements from sources (untick to remove):</p>
                    <ul style={{ listStyle: "none", padding: 0, margin: 0 }}>
                      {ind.observations.map((o, j) => (
                        <li key={j}>
                          <label className="row" style={{ gap: "0.4rem", alignItems: "flex-start", flexWrap: "nowrap" }}>
                            <input type="checkbox" checked={e.enabled[j] ?? true}
                              onChange={(ev) => setEdit(i, { enabled: e.enabled.map((v, k) => (k === j ? ev.target.checked : v)) })} />
                            <span className="small">
                              <strong>{o.source}</strong>{o.upstream ? ` (copy of ${o.upstream})` : ""}: {o.verdict ?? "malicious"},{" "}
                              {formatDateTime(o.last_seen ?? o.published ?? o.first_seen)}
                            </span>
                          </label>
                        </li>
                      ))}
                    </ul>
                    <label className="row small" style={{ marginTop: "0.6rem" }}>
                      <input type="checkbox" checked={e.dispute} onChange={(ev) => setEdit(i, { dispute: ev.target.checked })} />
                      Add a dispute from a fictional vendor two days before the end
                    </label>
                    <label className="field" style={{ marginTop: "0.6rem" }}>
                      Half-life (how fast the evidence ages)
                      <select value={e.halfLife ?? ""} onChange={(ev) => setEdit(i, { halfLife: ev.target.value === "" ? null : Number(ev.target.value) })}>
                        {HALF_LIFE_PRESETS.map((h) => <option key={h.label} value={h.value ?? ""}>{h.label}</option>)}
                      </select>
                    </label>
                    <label className="field" style={{ marginTop: "0.6rem" }}>
                      Analyst decision: {e.analyst === null ? "none" : `${e.analyst}/100`}
                      <input type="range" min={-1} max={100} step={1} value={e.analyst ?? -1}
                        aria-valuetext={e.analyst === null ? "no analyst decision" : `${e.analyst} out of 100`}
                        onChange={(ev) => setEdit(i, { analyst: Number(ev.target.value) < 0 ? null : Number(ev.target.value) })} />
                    </label>
                  </fieldset>
                );
              })}
            </div>
            <div className="row">
              <button type="button" className="btn" onClick={recompute} disabled={busy}>{busy ? "Computing…" : "Recalculate with the Python engine"}</button>
              {Object.keys(computed).length > 0 && (
                <button type="button" className="btn btn-quiet" onClick={() => setComputed({})}>Show the original only</button>
              )}
            </div>
            {engineError && <div className="notice" role="alert">The engine refused the request: {engineError}</div>}
          </div>
        )}
      </section>

      <section aria-labelledby="final">
        <h2 id="final">Final scores, factor by factor</h2>
        <div className="grid grid-2">
          {scenario.indicators.map((ind, i) => {
            const c = computed[`${scenario.id}:${i}`];
            return (
              <div key={ind.label} className="panel">
                <h3 style={{ marginTop: 0 }} className="ioc">{ind.label}{c ? " (edited)" : ""}</h3>
                <ScoreBreakdown score={c ? c.final : ind.final} compact />
              </div>
            );
          })}
        </div>
      </section>
    </div>
  );
}
