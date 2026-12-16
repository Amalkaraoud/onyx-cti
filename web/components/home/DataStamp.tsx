"use client";

import Link from "next/link";
import { useDataset } from "@/lib/data";
import { formatDateTime } from "@/lib/format";

export function DataStamp() {
  const m = useDataset("manifest");
  if (m.status !== "ready") return <p className="small" role="status">{m.status === "loading" ? "Reading the dataset manifest…" : "Dataset manifest unavailable."}</p>;
  const ok = m.data.sources.filter((s) => s.status === "ok");
  const records = (id: string) => {
    const source=m.data.sources.find(s=>s.source.id===id);
    return source?.status==="ok"?source.records.toLocaleString("en-GB"):"Unavailable";
  };
  const metrics = [
    ["Open sources used", ok.length + " / " + m.data.sources.length],
    ["Exploited vulnerabilities", records("cisa-kev")],
    ["ATT&CK objects", records("mitre-attack")],
    ["Botnet C2 addresses", records("feodotracker")],
  ];
  return (
    <section className="snapshot" aria-label="Dataset snapshot">
      <dl>{metrics.map(([label, value], i) => (
        <div key={label}><dt><Link href={["/dashboard/","/vulnerabilities/","/attack/","/indicators/"][i]!}>{label} <span aria-hidden="true">↗</span></Link></dt><dd className={value==="Unavailable"?"absent":""}>{value}</dd></div>
      ))}</dl>
      <p className="small">Snapshot · {formatDateTime(m.data.generated_at)} · Engine {m.data.algorithm_version}</p>
    </section>
  );
}
