"use client";

import { useDataset } from "@/lib/data";
import { formatDateTime } from "@/lib/format";

export function DataStamp() {
  const m = useDataset("manifest");
  if (m.status !== "ready") return <p className="small" role="status">{m.status === "loading" ? "Reading the dataset manifest…" : "Dataset manifest unavailable."}</p>;
  const ok = m.data.sources.filter((s) => s.status === "ok");
  const records = (id: string) => m.data.sources.find((s) => s.source.id === id)?.records ?? 0;
  return (
    <p className="small">
      This build: generated {formatDateTime(m.data.generated_at)} from {ok.length} of {m.data.sources.length} open sources
      ({records("cisa-kev").toLocaleString("en-GB")} exploited vulnerabilities, {records("mitre-attack").toLocaleString("en-GB")} ATT&amp;CK objects,
      {" "}{records("feodotracker").toLocaleString("en-GB")} botnet C2 addresses). Engine {m.data.algorithm_version}.
    </p>
  );
}
