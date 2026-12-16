"use client";

import { useEffect, useState } from "react";
import { analyze, DEFAULT_THRESHOLD, modelAvailable } from "@/lib/analyzer";

// Measured on the tuning half of the evaluation set (nlp/evaluation.json).
const THRESHOLDS = [
  { value: 0.7, label: "0.70: precision 91%, recall 75%, false alarms 23%" },
  { value: 0.9, label: "0.90: precision 94%, recall 69%, false alarms 11%" },
  { value: DEFAULT_THRESHOLD, label: "0.95: precision 95%, recall 63%, false alarms 7% (default)" },
  { value: 0.98, label: "0.98: precision 97%, recall 48%, false alarms 4%" },
];

const SAMPLE = `The attackers sent spearphishing emails with a malicious attachment to finance staff.
After execution, the implant used Mimikatz to dump credentials from LSASS memory.
It then created a scheduled task to persist and beaconed to hxxps://update[.]example[.]com/a.
The vendor published an advisory on Tuesday.`;

type Result = Awaited<ReturnType<typeof analyze>>;

export function Analyzer() {
  const [available, setAvailable] = useState<boolean | null>(null);
  const [report, setReport] = useState(SAMPLE);
  const [threshold, setThreshold] = useState(DEFAULT_THRESHOLD);
  const [busy, setBusy] = useState("");
  const [result, setResult] = useState<Result | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    void modelAvailable().then(setAvailable);
  }, []);

  async function run() {
    setError("");
    setResult(null);
    setBusy("Loading the model (about 111 MB the first time)…");
    try {
      setResult(await analyze(report, threshold, (done, total) => setBusy(`Sentence ${done} of ${total}…`)));
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy("");
    }
  }

  return (
    <div className="stack">
      {available === false && (
        <p className="notice">
          This deployment does not include the model files. Build them locally with{" "}
          <code>python nlp/tools/build_model.py</code>, then rebuild the site.
        </p>
      )}
      <div className="field">
        <label htmlFor="report">Report text (up to 20,000 characters)</label>
        <textarea id="report" rows={8} maxLength={20000} value={report} onChange={(e) => setReport(e.target.value)} />
      </div>
      <div className="field">
        <label htmlFor="threshold">Confidence threshold (figures below: tuning half of the evaluation set)</label>
        <select id="threshold" value={threshold} onChange={(e) => setThreshold(Number(e.target.value))}>
          {THRESHOLDS.map((t) => <option key={t.value} value={t.value}>{t.label}</option>)}
        </select>
      </div>
      <p>
        <button type="button" className="btn" onClick={run} disabled={available === false || !!busy || !report.trim()}>
          Analyze report
        </button>
      </p>
      <p role="status">{busy}</p>
      {error && <p className="notice">Analysis failed: {error}</p>}
      {result && (
        <>
          <section className="panel">
            <h2>Suggested techniques</h2>
            {result.techniques.length === 0 ? (
              <p>No sentence reached the confidence threshold. This does not mean the report is benign.</p>
            ) : (
              <div className="table-wrap" role="region" aria-label="Suggested techniques" tabIndex={0}>
                <table>
                  <thead>
                    <tr><th>Technique</th><th>Score</th><th>Supporting sentence</th></tr>
                  </thead>
                  <tbody>
                    {result.techniques.map((t) => (
                      <tr key={t.id}>
                        <td>
                          <a href={`https://attack.mitre.org/techniques/${t.id.replace(".", "/")}/`} rel="noreferrer">{t.id}</a>{" "}
                          {t.name}
                          {t.retired ? " (retired in current ATT&CK)" : ""}
                        </td>
                        <td>{t.score.toFixed(2)}</td>
                        <td>{t.sentence}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
          <section className="panel">
            <h2>Indicators (rules)</h2>
            {result.indicators.length === 0 ? (
              <p>None found.</p>
            ) : (
              <ul>{result.indicators.map((i) => <li key={`${i.kind}:${i.value}`}>{i.kind}: <code>{i.value}</code></li>)}</ul>
            )}
          </section>
        </>
      )}
      <p className="notice">
        Limits: 50 techniques only, English only, and no &ldquo;none&rdquo; class. On the held-out half, the default
        threshold gave 94% precision, 60% recall and 5% false alarms. Treat every row as a suggestion to verify.
      </p>
    </div>
  );
}
