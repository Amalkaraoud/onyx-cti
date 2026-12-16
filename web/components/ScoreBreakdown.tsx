import type { Score } from "@/lib/schemas";
import { confidenceLevel } from "@/lib/states";
import { formatDateTime, score100 } from "@/lib/format";
import { StateBadge } from "./StateBadge";
import { ScrollRegion } from "@/components/ScrollRegion";

const FACTOR_LABEL: Record<string, string> = {
  source: "Source reliability",
  corroboration: "Independent corroboration",
  freshness: "Freshness",
  context: "Context relevance",
  analyst: "Analyst decision",
};

/** Every number that makes up a score, with its weight and contribution. Nothing hidden. */
export function ScoreBreakdown({ score, compact = false }: { score: Score; compact?: boolean }) {
  const level = confidenceLevel(score.composite);
  const total = score.factors.reduce((s, f) => s + f.contribution, 0);
  return (
    <section aria-label="Score explanation" className="stack">
      <div className="row" style={{ alignItems: "baseline", gap: "1rem" }}>
        <span style={{ fontSize: "2.6rem", fontWeight: 800, lineHeight: 1 }} aria-label={`Confidence ${score100(score.composite)} out of 100`}>
          {score100(score.composite)}<span style={{ fontSize: "1rem", fontWeight: 600 }}>/100</span>
        </span>
        <span>
          <strong>{level} confidence</strong>, band {score100(score.band[0])}–{score100(score.band[1])}
        </span>
        <StateBadge state={score.state} />
      </div>
      <p className="small">{score.summary}</p>
      <ScrollRegion label="Score factors">
        <table>
          <caption>How the score is built (contributions after the dispute multiplier ×{score.contradiction_multiplier.toFixed(2)})</caption>
          <thead>
            <tr><th scope="col">Factor</th><th scope="col" className="num">Value</th><th scope="col" className="num">Weight</th><th scope="col" className="num">Contribution</th>{!compact && <th scope="col">Why</th>}</tr>
          </thead>
          <tbody>
            {score.factors.map((f) => (
              <tr key={f.name}>
                <th scope="row" style={{ fontWeight: 600, borderBottom: "1px solid var(--line)" }}>{FACTOR_LABEL[f.name] ?? f.name}</th>
                <td className="num">{f.value.toFixed(2)}</td>
                <td className="num">{f.weight.toFixed(2)}</td>
                <td className="num">
                  <span className="row" style={{ justifyContent: "flex-end", gap: "0.4rem", flexWrap: "nowrap" }}>
                    <span aria-hidden="true" style={{ display: "inline-block", width: `${Math.round(f.contribution * 120)}px`, height: "0.7rem", background: "#0072B2" }} />
                    {f.contribution.toFixed(3)}
                  </span>
                </td>
                {!compact && <td className="small">{f.explanation}</td>}
              </tr>
            ))}
          </tbody>
          <tfoot>
            <tr><th scope="row">Total</th><td /><td /><td className="num"><strong>{total.toFixed(3)}</strong></td>{!compact && <td />}</tr>
          </tfoot>
        </table>
      </ScrollRegion>
      <dl className="kv small">
        <dt>Independent lineages</dt><dd>{score.independent_lineages.join(", ") || "none"}</dd>
        <dt>Copies not counted</dt><dd>{score.copies_ignored.join(", ") || "none"}</dd>
        <dt>Disputed by</dt><dd>{score.contradicting_lineages.join(", ") || "nobody"}</dd>
        <dt>Time basis</dt><dd>{score.time_basis} {score.reference_time ? `(${formatDateTime(score.reference_time)})` : ""}</dd>
        <dt>Evaluated at</dt><dd>{formatDateTime(score.evaluated_at)}</dd>
        {!compact && <><dt>Inputs digest</dt><dd className="mono" title="SHA-256 of the exact inputs: the same inputs always give the same score">{score.inputs_digest.slice(0, 16)}…</dd></>}
      </dl>
      {score.uncertainty_reasons.length > 0 && (
        <div>
          <h4 style={{ margin: "0.5rem 0 0.2rem" }}>Why the band is this wide</h4>
          <ul className="small">{score.uncertainty_reasons.map((r) => <li key={r}>{r}</li>)}</ul>
        </div>
      )}
      {score.warnings.length > 0 && (
        <div className="notice" role="note"><strong>Warnings: </strong>{score.warnings.join(" ")}</div>
      )}
    </section>
  );
}
