"use client";

import Link from "next/link";
import { BarList } from "@/components/charts/BarList";
import { ColumnChart } from "@/components/charts/ColumnChart";
import { SourcesTable } from "@/components/SourcesTable";
import { ErrorState, Loading, Unavailable } from "@/components/Status";
import { StateShape } from "@/components/StateBadge";
import { asset } from "@/lib/config";
import { useDataset } from "@/lib/data";
import { monthlyCounts, topCounts } from "@/lib/filters";
import { formatDate, percent, plural } from "@/lib/format";
import { STATES, stateOf } from "@/lib/states";

export function Dashboard() {
  const manifest = useDataset("manifest");
  const cves = useDataset("cves");
  const attack = useDataset("attack");
  const indicators = useDataset("indicators");

  if (manifest.status === "loading") return <Loading what="the overview" />;
  if (manifest.status === "error") return <ErrorState error={manifest.error} />;
  const m = manifest.data;
  const generated = m.generated_at;
  const since = (days: number) => new Date(Date.parse(generated) - days * 86_400_000).toISOString();

  return (
    <div className="stack">
      <p>All figures below are computed from the dataset built on <strong>{formatDate(generated)}</strong>. Nothing on this page is simulated.</p>

      <section aria-labelledby="kpis">
        <h2 id="kpis" className="sr-only">Key figures</h2>
        <div className="grid grid-4">
          {cves.status === "ready" ? (
            <>
              <div className="stat"><div className="label">Known exploited vulnerabilities</div><div className="value">{cves.data.vulnerabilities.length.toLocaleString("en-GB")}</div><div className="note">CISA catalog {cves.data.meta.catalog_version}</div></div>
              <div className="stat"><div className="label">Added in the last 30 days</div><div className="value">{cves.data.vulnerabilities.filter((v) => v.date_added >= since(30)).length}</div><div className="note">by date added to the catalog</div></div>
              <div className="stat"><div className="label">Used in ransomware campaigns</div><div className="value">{percent(cves.data.vulnerabilities.filter((v) => v.ransomware_use).length / Math.max(1, cves.data.vulnerabilities.length), 0)}</div><div className="note">CISA flag &quot;Known&quot;</div></div>
            </>
          ) : <div className="stat"><div className="label">Vulnerabilities</div><div className="value">–</div><div className="note">{cves.status === "loading" ? "loading" : "unavailable"}</div></div>}
          {attack.status === "ready" ? (
            <div className="stat"><div className="label">Threat groups documented</div><div className="value">{attack.data.groups.length}</div><div className="note">{Object.keys(attack.data.techniques).length} ATT&amp;CK techniques</div></div>
          ) : <div className="stat"><div className="label">Threat groups</div><div className="value">–</div></div>}
        </div>
      </section>

      {cves.status === "ready" && (
        <section className="panel">
          <ColumnChart
            title="Vulnerabilities added to the CISA KEV catalog per month (last 24 months; the current month is partial)"
            description="Monthly count of entries by their date added to the catalog."
            data={monthlyCounts(cves.data.vulnerabilities, generated, 24).map((d) => ({ label: d.month, value: d.count }))}
          />
        </section>
      )}

      <div className="grid grid-2">
        {cves.status === "ready" && (
          <section className="panel">
            <BarList title="Vendors with the most known exploited vulnerabilities (all time)" items={topCounts(cves.data.vulnerabilities, (v) => v.vendor, 10).map((t) => ({ label: t.key, value: t.count }))} />
          </section>
        )}
        {cves.status === "ready" && (
          <section className="panel">
            {cves.data.vulnerabilities.some((v) => v.epss !== null) ? (
              <BarList
                title="Highest EPSS among known exploited vulnerabilities"
                color="#D55E00"
                format={(v) => percent(v, 1)}
                items={[...cves.data.vulnerabilities].filter((v) => v.epss !== null).sort((a, b) => (b.epss ?? 0) - (a.epss ?? 0)).slice(0, 10)
                  .map((v) => ({ label: v.cve, value: v.epss ?? 0, href: asset(`vulnerabilities/?q=${v.cve}`), note: `${v.vendor} ${v.product}` }))}
              />
            ) : (
              <><h3 style={{ marginTop: 0 }}>Exploitation probability (EPSS)</h3><Unavailable>EPSS was not collected for this build, so no probability is shown rather than an invented one.</Unavailable></>
            )}
          </section>
        )}
        {attack.status === "ready" && (
          <section className="panel">
            <BarList
              title="Techniques used by the most groups"
              color="#009E73"
              items={topCounts(attack.data.groups, (g) => g.techniques, 10).map((t) => ({ label: `${t.key} ${attack.data.techniques[t.key]?.name ?? ""}`, value: t.count }))}
            />
          </section>
        )}
        <section className="panel">
          <h3 style={{ marginTop: 0 }}>Botnet C2 addresses by freshness</h3>
          {indicators.status === "ready" && indicators.data.available ? (
            <>
              <ul className="bar-list">
                {Object.values(STATES).map((s) => {
                  const n = indicators.data.indicators.filter((i) => stateOf(i.score.state).key === s.key).length;
                  const max = Math.max(1, indicators.data.indicators.length);
                  return (
                    <li key={s.key}>
                      <span className="row" style={{ gap: "0.4rem" }}><StateShape state={s} />{s.label}</span>
                      <span className="bar-track" aria-hidden="true"><span className="bar-fill" style={{ width: `${(n / max) * 100}%`, background: s.color, display: "block" }} /></span>
                      <span style={{ textAlign: "right" }}>{n}</span>
                    </li>
                  );
                })}
              </ul>
              <p className="small"><Link href="/indicators/">Explore {plural(indicators.data.indicators.length, "address", "addresses")}</Link></p>
            </>
          ) : indicators.status === "loading" ? <Loading what="indicators" /> : (
            <Unavailable>The Feodo Tracker feed was not collected for this build. The indicator explorer stays empty rather than showing invented addresses.</Unavailable>
          )}
        </section>
      </div>

      <section aria-labelledby="provenance">
        <h2 id="provenance">Where this comes from</h2>
        <SourcesTable manifest={m} />
      </section>
    </div>
  );
}
