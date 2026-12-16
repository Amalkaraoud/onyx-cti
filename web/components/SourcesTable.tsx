import type { Manifest } from "@/lib/schemas";
import { formatBytes, formatDateTime } from "@/lib/format";
import { ScrollRegion } from "@/components/ScrollRegion";

const STATUS_LABEL: Record<string, string> = { ok: "Collected", unavailable: "Unavailable", skipped: "Not collected", pending: "Pending" };

export function SourcesTable({ manifest }: { manifest: Manifest }) {
  return (
    <ScrollRegion label="Data sources table">
      <table>
        <caption>Data sources in this build ({formatDateTime(manifest.generated_at)})</caption>
        <thead>
          <tr><th scope="col">Source</th><th scope="col">Status</th><th scope="col" className="num">Records</th><th scope="col">Retrieved</th><th scope="col">Licence and terms</th></tr>
        </thead>
        <tbody>
          {manifest.sources.map((r) => (
            <tr key={r.source.id}>
              <td>
                <a href={r.source.homepage} rel="noopener noreferrer">{r.source.name}</a>
                <div className="small">{r.source.publisher}</div>
              </td>
              <td>
                <strong>{STATUS_LABEL[r.status] ?? r.status}</strong>
                {r.status !== "ok" && <div className="small">{r.detail}</div>}
                {r.warnings.map((w) => <div key={w} className="small"><strong>Warning:</strong> {w}</div>)}
              </td>
              <td className="num">
                {r.records.toLocaleString("en-GB")}
                {r.rejected > 0 && <div className="small">{r.rejected} rejected</div>}
              </td>
              <td className="small">
                {r.retrieved_at ? formatDateTime(r.retrieved_at) : "–"}
                {r.raw_sha256 && <div className="mono" title="SHA-256 of the raw download">{r.raw_sha256.slice(0, 12)}… · {formatBytes(r.raw_bytes)}</div>}
              </td>
              <td className="small">
                <a href={r.source.terms_url} rel="noopener noreferrer">{r.source.license}</a>
                <div>Terms checked {r.source.terms_checked_on}</div>
                {r.source.notes && <div>{r.source.notes}</div>}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </ScrollRegion>
  );
}
