"use client";

import { SourcesTable } from "@/components/SourcesTable";
import { ErrorState, Loading } from "@/components/Status";
import { useDataset } from "@/lib/data";
import { asset } from "@/lib/config";
import { formatDateTime } from "@/lib/format";

export function MethodologySources() {
  const m = useDataset("manifest");
  if (m.status === "loading") return <Loading what="the data sources" />;
  if (m.status === "error") return <ErrorState error={m.error} />;
  return (
    <>
      <p>
        This edition was built on {formatDateTime(m.data.generated_at)} with scoring algorithm {m.data.algorithm_version}.
        Each file below is listed with its SHA-256 in the <a href={asset("data/manifest.json")}>build manifest</a>.
      </p>
      <SourcesTable manifest={m.data} />
      <p className="small">{m.data.notice}</p>
    </>
  );
}
