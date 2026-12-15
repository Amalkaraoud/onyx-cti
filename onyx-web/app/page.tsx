import Link from "next/link";
import { DataStamp } from "@/components/home/DataStamp";
import { REPO_URL } from "@/lib/config";

export default function Home() {
  return (
    <>
      <section className="hero reveal">
        <p className="eyebrow">Cyber threat intelligence, explained</p>
        <h1>Know why an indicator deserves trust, and when it stops deserving it.</h1>
        <p className="lead">
          ONYX collects open threat data, keeps the provenance of every record, and scores indicators with an engine
          whose every factor is visible: source reliability, independent corroboration, freshness, context and disputes.
        </p>
        <div className="row" style={{ margin: "1.5rem 0 1rem" }}>
          <Link href="/dashboard/" className="btn btn-lg">Explore live demo <span aria-hidden="true">→</span></Link>
          <Link href="/lab/" className="btn btn-lg">Open the Signal Lab</Link>
        </div>
        <DataStamp />
      </section>

      <section aria-labelledby="problem">
        <h2 id="problem">The problem</h2>
        <div className="grid grid-3">
          <div className="panel">
            <h3>Feeds repeat each other</h3>
            <p>An address listed by five feeds is often one report copied four times. Counting mentions inflates confidence and floods blocklists.</p>
          </div>
          <div className="panel">
            <h3>Scores never age</h3>
            <p>Attackers rotate infrastructure in days. An address that was hostile last month may belong to a hospital today, yet many tools keep its old score.</p>
          </div>
          <div className="panel">
            <h3>Scores are black boxes</h3>
            <p>An analyst who cannot see why a value is 78 cannot defend a blocking decision, or notice when the inputs were wrong.</p>
          </div>
        </div>
      </section>

      <section aria-labelledby="how">
        <h2 id="how">How ONYX answers</h2>
        <ol className="steps">
          <li><h3>Collect with provenance</h3><p>Each record keeps its source, licence, retrieval time and the digest of the raw file it came from.</p></li>
          <li><h3>Count lineages, not mentions</h3><p>Republished copies are traced to their origin and counted once. Only independent observers corroborate.</p></li>
          <li><h3>Let evidence age</h3><p>Freshness decays with a half-life suited to each indicator type. Disputes and retractions lower the score.</p></li>
          <li><h3>Show the work</h3><p>Every score lists its factors, weights, uncertainty band and an input digest, so the same inputs always give the same result.</p></li>
        </ol>
      </section>

      <section aria-labelledby="tour">
        <h2 id="tour">A five-minute tour</h2>
        <ol>
          <li><Link href="/lab/?scenario=same-start-divergent">Same starting score, opposite futures</Link>: watch two indicators diverge as evidence arrives.</li>
          <li><Link href="/lab/?scenario=copies-vs-independent">Five mentions are not five confirmations</Link>: see copies counted once.</li>
          <li><Link href="/lab/?scenario=same-start-divergent&amp;edit=1">Change the evidence yourself</Link>: the real Python engine reruns in your browser.</li>
          <li><Link href="/actors/">Compare threat groups by behaviour</Link>, with the caveat that similarity is not attribution.</li>
          <li><Link href="/methodology/">Read the method and its limits</Link>.</li>
        </ol>
      </section>

      <section aria-labelledby="edition">
        <h2 id="edition">What this edition is, and is not</h2>
        <div className="grid grid-2">
          <div className="panel">
            <h3>It is</h3>
            <ul>
              <li>A static, read-only site: nothing you do here is stored or sent anywhere.</li>
              <li>Built from authorised open sources whose licences allow republication.</li>
              <li>Scored by the same Python engine as the platform API, running in your browser through WebAssembly.</li>
            </ul>
          </div>
          <div className="panel">
            <h3>It is not</h3>
            <ul>
              <li>A production threat feed: data refreshes on a schedule, not in real time.</li>
              <li>The full platform: the API, connectors (MISP, TAXII, SIEM export) and NLP run locally with Docker.</li>
              <li>An attribution tool: behavioural similarity between groups is a lead, never proof.</li>
            </ul>
          </div>
        </div>
        <p style={{ marginTop: "1rem" }}><a href={REPO_URL} rel="noopener noreferrer">Read the code and the architecture on GitHub</a>.</p>
      </section>
    </>
  );
}
