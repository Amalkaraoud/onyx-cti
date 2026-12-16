"use client";

import { useDataset } from "@/lib/data";
import { formatDateTime } from "@/lib/format";

export function DataStamp() {
  const m = useDataset("manifest");
  if (m.status !== "ready") return <p className="small" role="status">{m.status === "loading" ? "Reading the dataset manifest…" : "Dataset manifest unavailable."}</p>;
  const ok = m.data.sources.filter((s) => s.status === "ok");
  const records = (id: string) => m.data.sources.find((s) => s.source.id === id)?.records ?? 0;
  const metrics = [
    ["Open sources used", ok.length + " / " + m.data.sources.length],
    ["Exploited vulnerabilities", records("cisa-kev").toLocaleString("en-GB")],
    ["ATT&CK objects", records("mitre-attack").toLocaleString("en-GB")],
    ["Botnet C2 addresses", records("feodotracker").toLocaleString("en-GB")],
  ];
  return (
    <section className="snapshot" aria-label="Dataset snapshot">
      <dl>{metrics.map(([label, value]) => (
        <div key={label}><dt>{label}</dt><dd>{value}</dd></div>
      ))}</dl>
      <p className="small">Snapshot · {formatDateTime(m.data.generated_at)} · Engine {m.data.algorithm_version}</p>
    </section>
  );
}
