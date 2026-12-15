"use client";

import { useMemo, useState } from "react";
import { ErrorState, Loading } from "@/components/Status";
import { useDataset } from "@/lib/data";

// Sequential single-hue scale (light to dark blue). The count is always printed,
// so colour is never the only way to read a cell.
const SCALE = ["#ffffff", "#deebf7", "#9ecae1", "#4292c6", "#08519c"] as const;

export function bucket(count: number, max: number): number {
  if (count <= 0 || max <= 0) return 0;
  return Math.min(4, 1 + Math.floor((count / max) * 3.999));
}

export function AttackMatrix() {
  const attack = useDataset("attack");
  const [subs, setSubs] = useState(false);
  const [minGroups, setMinGroups] = useState(0);

  const usage = useMemo(() => {
    const m = new Map<string, number>();
    if (attack.status !== "ready") return m;
    for (const g of attack.data.groups) {
      const seen = new Set(g.techniques.map((t) => (subs ? t : t.split(".")[0] ?? t)));
      for (const t of seen) m.set(t, (m.get(t) ?? 0) + 1);
    }
    return m;
  }, [attack, subs]);

  if (attack.status === "loading") return <Loading what="the ATT&CK matrix" />;
  if (attack.status === "error") return <ErrorState error={attack.error} />;
  const { tactics, techniques, groups } = attack.data;
  const max = Math.max(1, ...usage.values());

  const columns = tactics.map((t) => ({
    tactic: t,
    items: Object.values(techniques)
      .filter((x) => x.tactics.includes(t.shortname) && (subs || !x.subtechnique))
      .map((x) => ({ ...x, count: usage.get(x.id) ?? 0 }))
      .filter((x) => x.count >= minGroups)
      .sort((a, b) => b.count - a.count || a.id.localeCompare(b.id)),
  }));

  return (
    <div className="stack">
      <p>
        How many of the {groups.length} documented groups use each technique, from MITRE ATT&amp;CK Enterprise {attack.data.attack_version ?? ""}.
        A high count means the technique is common, not that it is more dangerous; common techniques also say little about who is behind an intrusion.
      </p>
      <div className="filters">
        <label className="row" style={{ gap: "0.4rem", fontWeight: 600 }}>
          <input type="checkbox" checked={subs} onChange={(e) => setSubs(e.target.checked)} />
          Show sub-techniques separately
        </label>
        <label className="field">Hide techniques used by fewer than {minGroups} groups
          <input type="range" min={0} max={20} step={1} value={minGroups} onChange={(e) => setMinGroups(Number(e.target.value))} />
        </label>
      </div>
      <figure>
        <figcaption>
          Legend:
          {SCALE.map((c, i) => (
            <span key={c} className="row" style={{ display: "inline-flex", gap: "0.3rem", marginLeft: "0.8rem" }}>
              <span aria-hidden="true" style={{ width: 14, height: 14, background: c, border: "1px solid #767676", display: "inline-block" }} />
              {i === 0 ? "no group" : i === 4 ? "most used" : `level ${i}`}
            </span>
          ))}
        </figcaption>
        <div className="matrix" style={{ marginTop: "0.8rem" }}>
          {columns.map(({ tactic, items }) => (
            <section key={tactic.id} className="matrix-col" aria-label={`${tactic.name}: ${items.length} techniques`}>
              <h3>{tactic.name} <span className="small">({items.length})</span></h3>
              {items.map((x) => {
                const b = bucket(x.count, max);
                return (
                  <a key={x.id} className="cell" href={x.url ?? undefined} rel="noopener noreferrer"
                    style={{ background: SCALE[b], color: b >= 4 ? "#fff" : "#000" }}
                    aria-label={`${x.id} ${x.name}, used by ${x.count} groups`}>
                    <span className="mono">{x.id}</span> {x.name} <strong>· {x.count}</strong>
                  </a>
                );
              })}
            </section>
          ))}
        </div>
      </figure>
      <p className="small">{attack.data.copyright}</p>
    </div>
  );
}
