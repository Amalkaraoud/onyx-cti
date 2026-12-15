"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useState } from "react";
import { BarList } from "@/components/charts/BarList";
import { EngineStatusLine } from "@/components/lab/EngineStatusLine";
import { ErrorState, Loading } from "@/components/Status";
import { asset } from "@/lib/config";
import { useDataset } from "@/lib/data";
import { runEngine } from "@/lib/engine";
import { percent } from "@/lib/format";
import { ScrollRegion } from "@/components/ScrollRegion";

interface Comparison {
  a: string; b: string; jaccard: number; weighted: number; shared: string[]; distinctive_shared: string[];
  only_a: number; only_b: number; warnings: string[]; caveat: string;
}

export function ActorDetail() {
  const id = useSearchParams().get("id") ?? "";
  const attack = useDataset("attack");
  const conv = useDataset("convergence");
  const [other, setOther] = useState("");
  const [level, setLevel] = useState<"technique" | "parent">("technique");
  const [cmp, setCmp] = useState<Comparison | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  if (attack.status === "loading" || conv.status === "loading") return <Loading what="the group" />;
  if (attack.status === "error") return <ErrorState error={attack.error} />;
  if (conv.status === "error") return <ErrorState error={conv.error} />;
  const groups = attack.data.groups;
  const g = groups.find((x) => x.id === id);
  if (!g) return <ErrorState error={`No group "${id.slice(0, 20)}" in this edition.`} />;
  const byId = new Map(groups.map((x) => [x.id, x]));
  const techniques = attack.data.techniques;
  const nearest = conv.data.nearest[g.id] ?? [];

  const byTactic = attack.data.tactics.map((t) => ({
    tactic: t,
    items: g.techniques.filter((tid) => techniques[tid]?.tactics.includes(t.shortname)),
  })).filter((x) => x.items.length);

  async function compare() {
    if (!other) return;
    setBusy(true);
    setError(null);
    const profiles = Object.fromEntries(groups.filter((x) => x.techniques.length).map((x) => [x.id, x.techniques]));
    const r = await runEngine<Comparison>({ op: "compare", a: g!.id, b: other, profiles, level });
    if (r.ok) setCmp(r.result);
    else setError(r.error);
    setBusy(false);
  }

  return (
    <div className="stack">
      <p><Link href="/actors/">← All groups</Link></p>
      <h1>{g.name} <span className="mono" style={{ fontSize: "1rem" }}>{g.id}</span></h1>
      {g.aliases.length > 0 && <p><strong>Also known as:</strong> {g.aliases.join(", ")}</p>}
      <p>{g.description}</p>
      <p className="small">{g.url && <a href={g.url} rel="noopener noreferrer">ATT&amp;CK page for {g.id}</a>} · Based on MITRE ATT&amp;CK, © The MITRE Corporation.</p>

      <section className="panel">
        <h2 style={{ marginTop: 0 }}>Groups that behave most alike</h2>
        <p className="notice" role="note"><strong>Not attribution. </strong>{conv.data.caveat}</p>
        {g.techniques.length < conv.data.min_profile_size && (
          <p className="notice" role="note">{g.name} has only {g.techniques.length} documented techniques: similarity is unreliable.</p>
        )}
        {nearest.length ? (
          <>
            <BarList
              title="Weighted similarity (rare shared techniques count more)"
              format={(v) => percent(v, 0)}
              items={nearest.map((n) => ({ label: byId.get(n.id)?.name ?? n.id, value: n.weighted, href: asset(`actors/view/?id=${n.id}`) }))}
            />
            <ScrollRegion label="Nearest groups table" style={{ marginTop: "1rem" }}>
              <table>
                <thead><tr><th scope="col">Group</th><th scope="col" className="num">Shared</th><th scope="col">Distinctive shared techniques</th></tr></thead>
                <tbody>{nearest.map((n) => (
                  <tr key={n.id}>
                    <td>{byId.get(n.id)?.name ?? n.id}</td>
                    <td className="num">{n.shared}</td>
                    <td className="small">{n.distinctive.map((t) => `${t} ${techniques[t]?.name ?? ""}`).join("; ") || "none: only common techniques are shared"}</td>
                  </tr>
                ))}</tbody>
              </table>
            </ScrollRegion>
          </>
        ) : <p>No technique is documented for this group, so no comparison is possible.</p>}
      </section>

      <section className="panel">
        <h2 style={{ marginTop: 0 }}>Compare with any group</h2>
        <div className="filters">
          <label className="field">Other group
            <select value={other} onChange={(e) => { setOther(e.target.value); setCmp(null); }}>
              <option value="">Choose…</option>
              {groups.filter((x) => x.id !== g.id && x.techniques.length).map((x) => <option key={x.id} value={x.id}>{x.name} ({x.id})</option>)}
            </select>
          </label>
          <label className="field">Granularity
            <select value={level} onChange={(e) => { setLevel(e.target.value as "technique" | "parent"); setCmp(null); }}>
              <option value="technique">Sub-techniques kept apart</option>
              <option value="parent">Sub-techniques merged into their parent</option>
            </select>
          </label>
          <button type="button" className="btn" onClick={compare} disabled={!other || busy}>{busy ? "Comparing…" : "Compare with the Python engine"}</button>
        </div>
        <EngineStatusLine />
        {error && <div className="notice" role="alert">The engine refused the request: {error}</div>}
        {cmp && (
          <dl className="kv">
            <dt>Weighted similarity</dt><dd>{percent(cmp.weighted, 1)}</dd>
            <dt>Plain overlap (Jaccard)</dt><dd>{percent(cmp.jaccard, 1)}</dd>
            <dt>Shared techniques</dt><dd>{cmp.shared.length}</dd>
            <dt>Only {g.name}</dt><dd>{cmp.only_a}</dd>
            <dt>Only {byId.get(cmp.b)?.name ?? cmp.b}</dt><dd>{cmp.only_b}</dd>
            <dt>Distinctive shared</dt><dd>{cmp.distinctive_shared.map((t) => `${t} ${techniques[t]?.name ?? ""}`).join("; ") || "none"}</dd>
            {cmp.warnings.length > 0 && <><dt>Warnings</dt><dd>{cmp.warnings.join(" ")}</dd></>}
          </dl>
        )}
      </section>

      <section>
        <h2>Techniques by tactic ({g.techniques.length})</h2>
        <div className="matrix">
          {byTactic.map(({ tactic, items }) => (
            <div key={tactic.id} className="matrix-col">
              <h3>{tactic.name}</h3>
              {items.map((tid) => (
                <a key={tid} className="cell" href={techniques[tid]?.url ?? undefined} rel="noopener noreferrer">
                  <span className="mono">{tid}</span> {techniques[tid]?.name}
                </a>
              ))}
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
