import type { Metadata } from "next";
import Link from "next/link";
import { MethodologySources } from "@/components/pages/MethodologySources";
import { StateBadge } from "@/components/StateBadge";
import {
  CONFIDENCE_LEVELS, CONTEXT_PRIOR, CONTRADICTION_MAX_PENALTY, DEFAULT_WEIGHTS, FRESHNESS_THRESHOLDS,
  GRADE_MEANING, GRADE_RELIABILITY, HALF_LIFE_BOUNDS, HALF_LIFE_HOURS, PERSISTENT_FLOOR, SOURCE_GRADES,
} from "@/lib/methodology";
import { REPO_URL } from "@/lib/config";
import { ScrollRegion } from "@/components/ScrollRegion";

export const metadata: Metadata = { title: "Methodology" };

const pct = (x: number) => `${Math.round(x * 100)}%`;

export default function MethodologyPage() {
  return (
    <article className="stack prose">
      <p className="eyebrow">Methodology</p>
      <h1>How a confidence score is built, and where it stops being reliable</h1>
      <p>
        Every number on this site comes from the public ONYX scoring model (algorithm 3.0.0), the same Python code the dataset builder uses,
        run in your browser with WebAssembly.
        The score is a transparent heuristic for ranking indicators. It is <strong>not a probability</strong> that an indicator is malicious.
      </p>

      <nav aria-label="On this page" className="panel">
        <ol>
          <li><a href="#formula">The formula</a></li>
          <li><a href="#sources-reliability">Source reliability and copies</a></li>
          <li><a href="#freshness">Freshness and half-lives</a></li>
          <li><a href="#contradiction">Contradictions</a></li>
          <li><a href="#band">Uncertainty band</a></li>
          <li><a href="#convergence">Group similarity</a></li>
          <li><a href="#sources">Data sources and licences</a></li>
          <li><a href="#limits">Known limits</a></li>
        </ol>
      </nav>

      <section id="formula">
        <h2>1. The formula</h2>
        <p>Five factors between 0 and 1 are combined with fixed weights, then reduced if sources dispute the indicator:</p>
        <pre className="code">score = (Σ weightᵢ × factorᵢ) × contradiction multiplier</pre>
        <ScrollRegion label="Default weights table">
          <table>
            <caption>Default weights</caption>
            <thead><tr><th scope="col">Factor</th><th scope="col" className="num">Weight</th><th scope="col">What it measures</th></tr></thead>
            <tbody>
              <tr><td>Source</td><td className="num">{pct(DEFAULT_WEIGHTS.source)}</td><td>Reliability of the best original source that supports the indicator.</td></tr>
              <tr><td>Corroboration</td><td className="num">{pct(DEFAULT_WEIGHTS.corroboration)}</td><td>Independent lineages n, as 1 − 0.5<sup>n</sup>: each new independent source closes half of the remaining gap.</td></tr>
              <tr><td>Freshness</td><td className="num">{pct(DEFAULT_WEIGHTS.freshness)}</td><td>Exponential decay since the last observation, with a half-life per indicator type.</td></tr>
              <tr><td>Context</td><td className="num">{pct(DEFAULT_WEIGHTS.context)}</td><td>Relevance to the organisation. Without context a neutral prior of {CONTEXT_PRIOR} applies.</td></tr>
              <tr><td>Analyst</td><td className="num">{pct(DEFAULT_WEIGHTS.analyst)}</td><td>A human decision. When there is none, its weight is shared out among the other factors instead of counting as zero.</td></tr>
            </tbody>
          </table>
        </ScrollRegion>
        <p>
          Confidence is called high from {CONFIDENCE_LEVELS.high}, moderate from {CONFIDENCE_LEVELS.moderate}, and low below.
          Each score records a digest of its inputs, so the same inputs always give the same score and anyone can reproduce it.
        </p>
      </section>

      <section id="sources-reliability">
        <h2>2. Source reliability and copies</h2>
        <p>
          Each source carries a grade on the six-step Admiralty (NATO) scale that analysts already use, and the grade sets its reliability.
          ONYX does not rate commercial vendors: a source it does not know gets grade F, and the band widens to say so. Many free feeds republish each other, so a source that names an <em>upstream</em> is treated as a copy:
          it joins that source&apos;s lineage and adds no corroboration. Five lists repeating one feed count as one confirmation.
          The <Link href="/lab/?scenario=copies-vs-independent">Signal Lab</Link> shows this with synthetic data.
        </p>
        <ScrollRegion label="Source reliability table">
          <table>
            <caption>Source grades and reliability</caption>
            <thead><tr><th scope="col">Grade</th><th scope="col" className="num">Reliability</th><th scope="col">Meaning</th></tr></thead>
            <tbody>
              {Object.entries(GRADE_RELIABILITY).map(([g, v]) => (
                <tr key={g}><td className="mono">{g}</td><td className="num">{v.toFixed(2)}</td><td>{GRADE_MEANING[g as keyof typeof GRADE_MEANING]}</td></tr>
              ))}
            </tbody>
          </table>
        </ScrollRegion>
        <ScrollRegion label="Graded sources table">
          <table>
            <caption>Sources graded in this edition</caption>
            <thead><tr><th scope="col">Source</th><th scope="col">Grade</th></tr></thead>
            <tbody>
              {Object.entries(SOURCE_GRADES).map(([k, g]) => (
                <tr key={k}><td className="mono">{k}</td><td>{g}{k.startsWith("demo-") ? " (fictional, synthetic scenarios only)" : ""}</td></tr>
              ))}
            </tbody>
          </table>
        </ScrollRegion>
        <p className="small">The reliability of each grade is a judgement, not measured accuracy. It is a parameter to calibrate, not a fact.</p>
      </section>

      <section id="freshness">
        <h2>3. Freshness and half-lives</h2>
        <p>
          Freshness is 2<sup>−t / half-life</sup>, where t is the time since a source last <em>observed</em> the indicator.
          The publication date is used only when no source reports an observation, and the band widens to say so.
          A statement published after the evaluation time is ignored, so history replays never use information from the future.
          File hashes and CVE identifiers never fall below {PERSISTENT_FLOOR}: a hash does not stop identifying its file.
          A caller may set its own half-life between {HALF_LIFE_BOUNDS.min} and {HALF_LIFE_BOUNDS.max} hours.
        </p>
        <ScrollRegion label="Half-life table">
          <table>
            <caption>Default half-life by indicator type</caption>
            <thead><tr><th scope="col">Indicator type</th><th scope="col" className="num">Half-life (hours)</th></tr></thead>
            <tbody>
              {Object.entries(HALF_LIFE_HOURS).map(([k, v]) => (
                <tr key={k}><td className="mono">{k}</td><td className="num">{v}</td></tr>
              ))}
            </tbody>
          </table>
        </ScrollRegion>
        <ScrollRegion label="Freshness states table">
          <table>
            <caption>Freshness states</caption>
            <thead><tr><th scope="col">State</th><th scope="col">Half-lives elapsed</th><th scope="col">Suggested handling</th></tr></thead>
            <tbody>
              {FRESHNESS_THRESHOLDS.map((t) => (
                <tr key={t.state}><td><StateBadge state={t.state} /></td><td>{t.halfLives}</td><td>{t.meaning}</td></tr>
              ))}
              <tr><td><StateBadge state="contested" /></td><td>any</td><td>Every source now disputes it; the score is 0.</td></tr>
            </tbody>
          </table>
        </ScrollRegion>
      </section>

      <section id="contradiction">
        <h2>4. Contradictions</h2>
        <p>
          Only the latest statement of each lineage counts. When some lineages now say benign, false positive or retracted, the score is multiplied by
          1 − {CONTRADICTION_MAX_PENALTY} × (reliability of disputing sources ÷ reliability of all sources). One reliable retraction weighs more than several weak ones.
        </p>
      </section>

      <section id="band">
        <h2>5. Uncertainty band</h2>
        <p>
          Each score carries a band that widens with a single source, a publication date used in place of an observation, a source of grade F, or a dispute,
          and narrows a little with an analyst decision. It is a heuristic signal of how much to trust the number, <strong>not a statistical confidence interval</strong>.
        </p>
      </section>

      <section id="convergence">
        <h2>6. Group similarity</h2>
        <p>
          Group pages compare ATT&amp;CK technique profiles with a Jaccard index weighted by inverse document frequency, so that techniques almost every group uses
          count for little. Profiles under 10 techniques are flagged as unreliable. Similarity is <strong>never attribution</strong>: shared techniques can come from
          shared tooling, imitation of public tradecraft or uneven documentation.
        </p>
      </section>

      <section id="sources">
        <h2>7. Data sources and licences</h2>
        <MethodologySources />
        <p>
          Feeds that forbid derivative works or need a commercial agreement (for example URLhaus, ThreatFox and MalwareBazaar) are deliberately left out of this public edition.
        </p>
      </section>

      <section id="limits">
        <h2>8. Known limits</h2>
        <ul>
          <li>Weights, half-lives and grade reliabilities are not yet calibrated against labelled outcomes. The scores rank; they do not predict.</li>
          <li>The public edition rebuilds its data on a schedule, not in real time. The date of each source is shown, and a source that could not be fetched is marked unavailable rather than replaced.</li>
          <li>The Signal Lab scenarios use synthetic indicators on documentation-only IP ranges (RFC 5737) and fictional sources named demo-…. They demonstrate the engine, not real activity.</li>
          <li>Indicators from abuse.ch Feodo Tracker are a single lineage, so their corroboration stays low by construction.</li>
          <li>The static pages are read-only. Accounts, analyst decisions and the audit log live in the API, used by the <Link href="/workspace/">Workspace</Link>; its indicators are synthetic. See the <a href={REPO_URL}>repository</a> for the architecture.</li>
          <li>Group similarity depends on what public reporting happens to document.</li>
        </ul>
      </section>
    </article>
  );
}
