"use client";

import { type FormEvent, useCallback, useEffect, useState } from "react";
import { ScoreBreakdown } from "@/components/ScoreBreakdown";
import { ScrollRegion } from "@/components/ScrollRegion";
import { StateBadge } from "@/components/StateBadge";
import {
  ApiError, auditSchema, indicatorDetailSchema, indicatorListSchema, request, signIn, wake,
  type Health, type IndicatorDetail, type IndicatorSummary, type Session,
} from "@/lib/api";
import { API_URL, REPO_URL } from "@/lib/config";
import { formatDateTime } from "@/lib/format";
import { z } from "zod";

const KINDS = ["ipv4", "ipv6", "domain", "url", "email", "sha256", "sha1", "md5", "ja3", "cve"] as const;
const VERDICTS = ["malicious", "benign", "false_positive", "retracted"] as const;
const GRADES = ["", "A", "B", "C", "D", "E", "F"] as const;

type Phase = { kind: "waking"; seconds: number } | { kind: "ready"; health: Health } | { kind: "down"; error: string };

function message(e: unknown): string {
  return e instanceof ApiError ? e.message : "unexpected error";
}

/** Local datetime input value (no seconds) for "now". */
function nowLocal(): string {
  const d = new Date();
  d.setMinutes(d.getMinutes() - d.getTimezoneOffset());
  return d.toISOString().slice(0, 16);
}

function toIso(local: string): string | undefined {
  return local ? new Date(local).toISOString() : undefined;
}

export function Workspace() {
  const [phase, setPhase] = useState<Phase>({ kind: "waking", seconds: 0 });
  const [session, setSession] = useState<Session | null>(null);

  useEffect(() => {
    if (!API_URL) return;
    let cancelled = false;
    wake((s) => { if (!cancelled) setPhase({ kind: "waking", seconds: s }); })
      .then((health) => { if (!cancelled) setPhase({ kind: "ready", health }); })
      .catch((e: unknown) => { if (!cancelled) setPhase({ kind: "down", error: message(e) }); });
    return () => { cancelled = true; };
  }, []);

  if (!API_URL) {
    return (
      <div className="stack">
        <div className="notice" role="note">
          <strong>No API is connected to this build. </strong>
          The workspace needs the ONYX CTI Community API. Run the whole platform locally with one command:
        </div>
        <pre className="code">docker compose up --build{"\n"}# then open http://localhost:8080/workspace/</pre>
        <p>See <a href={`${REPO_URL}#run-it-locally`} rel="noopener noreferrer">the README</a> for details.</p>
      </div>
    );
  }

  return (
    <div className="stack">
      <p className="lead">
        Live indicators from the API, scored on every request by the same engine as the lab. Anyone can read; signed-in analysts
        record observations and decisions, and every write lands in the audit log.
      </p>
      <p className="notice synthetic" role="note">
        <strong>Synthetic indicators. </strong>
        The demo data uses documentation-only addresses (RFC 5737, RFC 3849), <span className="ioc">.example</span> names and fictional
        sources named demo-…. It describes no real infrastructure.
      </p>
      <ApiStatus phase={phase} />
      {phase.kind === "ready" && (
        <>
          <SignIn session={session} onChange={setSession} />
          <IndicatorExplorer session={session} readOnly={phase.health.read_only} />
          {session && !phase.health.read_only && <NewIndicator session={session} />}
          {session?.role === "admin" && <AuditLog session={session} />}
        </>
      )}
    </div>
  );
}

function ApiStatus({ phase }: { phase: Phase }) {
  if (phase.kind === "waking") {
    return (
      <p role="status" aria-live="polite" className="panel">
        Connecting to the API{phase.seconds > 0 ? `: it sleeps when idle on free hosting and is waking up (${phase.seconds} s, usually under a minute)` : ""}…
      </p>
    );
  }
  if (phase.kind === "down") {
    return <div className="notice" role="alert"><strong>The API is not reachable right now.</strong> <span className="small">{phase.error}. Try again in a few minutes.</span></div>;
  }
  return (
    <p role="status" className="small">
      API {phase.health.version} · scoring algorithm {phase.health.algorithm_version} · database {phase.health.database}
      {phase.health.read_only ? " · read-only instance" : ""}
    </p>
  );
}

function SignIn({ session, onChange }: { session: Session | null; onChange: (s: Session | null) => void }) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  if (session) {
    return (
      <div className="panel spread">
        <span>Signed in as <strong>{session.username}</strong> ({session.role}) until {formatDateTime(session.expiresAt)}.</span>
        <button type="button" className="btn btn-quiet" onClick={() => onChange(null)}>Sign out</button>
      </div>
    );
  }
  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      onChange(await signIn(username.trim(), password));
      setPassword("");
    } catch (err) {
      setError(message(err));
    } finally {
      setBusy(false);
    }
  }
  return (
    <details className="panel">
      <summary><strong>Analyst sign-in</strong> <span className="small">(accounts are created by the administrator; there is no public sign-up)</span></summary>
      <form className="filters" onSubmit={submit} aria-describedby="signin-help">
        <label className="field">Username
          <input name="username" autoComplete="username" required maxLength={64} value={username} onChange={(e) => setUsername(e.target.value)} />
        </label>
        <label className="field">Password
          <input name="password" type="password" autoComplete="current-password" required maxLength={256} value={password} onChange={(e) => setPassword(e.target.value)} />
        </label>
        <button className="btn" type="submit" disabled={busy}>{busy ? "Signing in…" : "Sign in"}</button>
      </form>
      <p id="signin-help" className="small">The access token stays in this tab’s memory only and expires after 30 minutes.</p>
      {error && <p role="alert" className="notice">{error}</p>}
    </details>
  );
}

function IndicatorExplorer({ session, readOnly }: { session: Session | null; readOnly: boolean }) {
  const [items, setItems] = useState<IndicatorSummary[] | null>(null);
  const [error, setError] = useState("");
  const [kind, setKind] = useState("");
  const [query, setQuery] = useState("");
  const [selected, setSelected] = useState<number | null>(null);
  const [tick, setTick] = useState(0);

  useEffect(() => {
    const p = new URLSearchParams({ limit: "100" });
    if (kind) p.set("kind", kind);
    if (query.trim()) p.set("q", query.trim().slice(0, 100));
    const t = setTimeout(() => {
      request(indicatorListSchema, `/api/indicators?${p}`)
        .then((r) => { setItems(r.items); setError(""); })
        .catch((e: unknown) => setError(message(e)));
    }, 250);
    return () => clearTimeout(t);
  }, [kind, query, tick]);

  const refresh = useCallback(() => setTick((n) => n + 1), []);

  return (
    <section aria-labelledby="ws-indicators" className="stack">
      <h2 id="ws-indicators">Indicators</h2>
      <form className="filters" role="search" onSubmit={(e) => e.preventDefault()}>
        <label className="field">Search value or title
          <input type="search" value={query} maxLength={100} onChange={(e) => setQuery(e.target.value)} placeholder="e.g. example" />
        </label>
        <label className="field">Type
          <select value={kind} onChange={(e) => setKind(e.target.value)}>
            <option value="">Any</option>
            {KINDS.map((k) => <option key={k} value={k}>{k}</option>)}
          </select>
        </label>
      </form>
      {error && <p role="alert" className="notice">{error}</p>}
      {items === null ? <p role="status">Loading indicators…</p> : (
        <ScrollRegion label="Workspace indicators">
          <table>
            <caption className="sr-only">Indicators sorted by score, highest first</caption>
            <thead>
              <tr><th scope="col">Indicator</th><th scope="col">Type</th><th scope="col" className="num">Score</th><th scope="col">State</th><th scope="col" className="num">Independent</th><th scope="col" className="num">Copies ignored</th><th scope="col">Details</th></tr>
            </thead>
            <tbody>
              {items.map((i) => (
                <tr key={i.id} aria-selected={selected === i.id}>
                  <td><span className="ioc">{i.display}</span><br /><span className="small">{i.title}</span></td>
                  <td>{i.kind}</td>
                  <td className="num">{i.score}</td>
                  <td><StateBadge state={i.state} /></td>
                  <td className="num">{i.independent_lineages}</td>
                  <td className="num">{i.copies_ignored}</td>
                  <td><button type="button" className="btn btn-quiet" aria-pressed={selected === i.id} onClick={() => setSelected(i.id)}>Explain<span className="sr-only"> {i.display}</span></button></td>
                </tr>
              ))}
            </tbody>
          </table>
        </ScrollRegion>
      )}
      {items?.length === 0 && <p>No indicator matches.</p>}
      {selected !== null && <IndicatorPanel id={selected} session={session} readOnly={readOnly} onChanged={refresh} />}
    </section>
  );
}

function IndicatorPanel({ id, session, readOnly, onChanged }: { id: number; session: Session | null; readOnly: boolean; onChanged: () => void }) {
  const [detail, setDetail] = useState<IndicatorDetail | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    setDetail(null);
    request(indicatorDetailSchema, `/api/indicators/${id}`).then(setDetail).catch((e: unknown) => setError(message(e)));
  }, [id]);

  if (error) return <p role="alert" className="notice">{error}</p>;
  if (!detail) return <p role="status">Loading the explanation…</p>;
  const update = (d: IndicatorDetail) => { setDetail(d); onChanged(); };
  return (
    <article className="panel stack" aria-labelledby="ws-detail">
      <h3 id="ws-detail"><span className="ioc">{detail.display}</span></h3>
      <p>{detail.title} {detail.tags.map((t) => <span key={t} className="tag">{t}</span>)}</p>
      <ScoreBreakdown score={detail.explanation} />
      <ScrollRegion label="Observations">
        <table>
          <caption>Observations ({detail.observations.length})</caption>
          <thead><tr><th scope="col">Source</th><th scope="col">Copies</th><th scope="col">Verdict</th><th scope="col">Last seen</th><th scope="col">Published</th><th scope="col">Recorded by</th></tr></thead>
          <tbody>
            {detail.observations.map((o) => (
              <tr key={o.id}>
                <td>{o.source}{o.grade ? ` (${o.grade})` : ""}</td><td>{o.upstream ?? "—"}</td><td>{o.verdict}</td>
                <td>{o.last_seen ? formatDateTime(o.last_seen) : "—"}</td><td>{o.published ? formatDateTime(o.published) : "—"}</td><td>{o.created_by}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </ScrollRegion>
      {detail.decisions.length > 0 && (
        <div>
          <h4>Analyst decisions</h4>
          <ul>{detail.decisions.map((d) => <li key={d.id}><strong>{d.score}/100</strong> by {d.author}{d.at ? `, ${formatDateTime(d.at)}` : ""}{d.note ? `: ${d.note}` : ""}</li>)}</ul>
        </div>
      )}
      {session && !readOnly ? (
        <div className="grid grid-2">
          <AddObservation id={id} session={session} onDone={update} />
          <AddDecision id={id} session={session} onDone={update} />
        </div>
      ) : (
        <p className="small">{readOnly ? "This instance is read-only." : "Sign in as an analyst to add an observation or a decision."}</p>
      )}
    </article>
  );
}

function ObservationFields({ prefix }: { prefix: string }) {
  return (
    <>
      <label className="field">Source (lower case)
        <input name="source" required pattern="[a-z0-9][a-z0-9._\-]{1,63}" maxLength={64} placeholder="demo-sector-isac" aria-describedby={`${prefix}-src-help`} />
      </label>
      <span id={`${prefix}-src-help`} className="small">Letters, digits, dot, dash or underscore.</span>
      <label className="field">Copies another source (optional)
        <input name="upstream" pattern="[a-z0-9][a-z0-9._\-]{1,63}" maxLength={64} />
      </label>
      <label className="field">Verdict
        <select name="verdict" defaultValue="malicious">{VERDICTS.map((v) => <option key={v} value={v}>{v}</option>)}</select>
      </label>
      <label className="field">Source grade (Admiralty, optional)
        <select name="grade" defaultValue="">{GRADES.map((g) => <option key={g} value={g}>{g || "Registry default"}</option>)}</select>
      </label>
      <label className="field">Last seen
        <input name="last_seen" type="datetime-local" required defaultValue={nowLocal()} />
      </label>
    </>
  );
}

function observationFrom(form: FormData) {
  const s = (k: string) => String(form.get(k) ?? "").trim();
  return {
    source: s("source"),
    ...(s("upstream") ? { upstream: s("upstream") } : {}),
    verdict: s("verdict") || "malicious",
    ...(s("grade") ? { grade: s("grade") } : {}),
    last_seen: toIso(s("last_seen")),
  };
}

function useSubmit(onDone: (d: IndicatorDetail) => void) {
  const [state, setState] = useState<{ busy: boolean; error: string; ok: string }>({ busy: false, error: "", ok: "" });
  const run = async (fn: () => Promise<IndicatorDetail>, ok: string, form: HTMLFormElement) => {
    setState({ busy: true, error: "", ok: "" });
    try {
      onDone(await fn());
      form.reset();
      setState({ busy: false, error: "", ok });
    } catch (e) {
      setState({ busy: false, error: message(e), ok: "" });
    }
  };
  return [state, run] as const;
}

function Feedback({ error, ok }: { error: string; ok: string }) {
  return (
    <p role="status" aria-live="polite" className="small">
      {error ? <span role="alert">{error}</span> : ok}
    </p>
  );
}

function AddObservation({ id, session, onDone }: { id: number; session: Session; onDone: (d: IndicatorDetail) => void }) {
  const [state, run] = useSubmit(onDone);
  return (
    <form className="stack" onSubmit={(e) => {
      e.preventDefault();
      const form = e.currentTarget;
      void run(() => request(indicatorDetailSchema, `/api/indicators/${id}/observations`, { method: "POST", token: session.token, body: observationFrom(new FormData(form)) }), "Observation added; the score was recomputed.", form);
    }}>
      <h4>Add an observation</h4>
      <ObservationFields prefix={`obs-${id}`} />
      <button className="btn" type="submit" disabled={state.busy}>Add observation</button>
      <Feedback {...state} />
    </form>
  );
}

function AddDecision({ id, session, onDone }: { id: number; session: Session; onDone: (d: IndicatorDetail) => void }) {
  const [state, run] = useSubmit(onDone);
  return (
    <form className="stack" onSubmit={(e) => {
      e.preventDefault();
      const form = e.currentTarget;
      const f = new FormData(form);
      const body = { score: Number(f.get("score")), note: String(f.get("note") ?? "").trim() };
      void run(() => request(indicatorDetailSchema, `/api/indicators/${id}/decisions`, { method: "POST", token: session.token, body }), "Decision recorded.", form);
    }}>
      <h4>Record your decision</h4>
      <label className="field">Your confidence (0–100)
        <input name="score" type="number" min={0} max={100} required defaultValue={50} />
      </label>
      <label className="field">Note
        <textarea name="note" maxLength={1000} rows={3} />
      </label>
      <button className="btn" type="submit" disabled={state.busy}>Record decision</button>
      <Feedback {...state} />
    </form>
  );
}

function NewIndicator({ session }: { session: Session }) {
  const [created, setCreated] = useState<IndicatorDetail | null>(null);
  const [state, run] = useSubmit(setCreated);
  return (
    <section aria-labelledby="ws-new" className="panel stack">
      <h2 id="ws-new">Record a new indicator</h2>
      <p className="small">Please use documentation values (for example 192.0.2.10 or something.example) on this public demo.</p>
      <form className="grid grid-3" onSubmit={(e) => {
        e.preventDefault();
        const form = e.currentTarget;
        const f = new FormData(form);
        const tags = String(f.get("tags") ?? "").split(",").map((t) => t.trim().toLowerCase()).filter(Boolean).slice(0, 10);
        const body = {
          kind: String(f.get("kind")),
          value: String(f.get("value") ?? "").trim(),
          title: String(f.get("title") ?? "").trim(),
          tags,
          observations: [observationFrom(f)],
        };
        void run(() => request(indicatorDetailSchema, "/api/indicators", { method: "POST", token: session.token, body }), "Indicator recorded.", form);
      }}>
        <label className="field">Type
          <select name="kind" defaultValue="ipv4">{KINDS.map((k) => <option key={k} value={k}>{k}</option>)}</select>
        </label>
        <label className="field">Value (defanged values are accepted)
          <input name="value" required maxLength={2048} className="ioc" placeholder="192.0.2.10" />
        </label>
        <label className="field">Title
          <input name="title" maxLength={200} />
        </label>
        <label className="field">Tags, comma separated
          <input name="tags" maxLength={200} placeholder="phishing, demo" />
        </label>
        <ObservationFields prefix="new" />
        <div><button className="btn" type="submit" disabled={state.busy}>Record indicator</button></div>
      </form>
      <Feedback {...state} />
      {created && <p>Created <span className="ioc">{created.display}</span> with a score of {created.score}/100 ({created.state}).</p>}
    </section>
  );
}

const auditList = auditSchema;
type AuditItems = z.infer<typeof auditList>["items"];

function AuditLog({ session }: { session: Session }) {
  const [items, setItems] = useState<AuditItems | null>(null);
  const [error, setError] = useState("");
  const load = useCallback(() => {
    request(auditList, "/api/audit?limit=50", { token: session.token }).then((r) => setItems(r.items)).catch((e: unknown) => setError(message(e)));
  }, [session.token]);
  useEffect(load, [load]);
  return (
    <section aria-labelledby="ws-audit" className="stack">
      <div className="spread"><h2 id="ws-audit">Audit log</h2><button type="button" className="btn btn-quiet" onClick={load}>Refresh</button></div>
      <p className="small">Visible to administrators only. Client addresses are truncated to their network (/24 or /48).</p>
      {error && <p role="alert" className="notice">{error}</p>}
      {items && (
        <ScrollRegion label="Audit log">
          <table>
            <thead><tr><th scope="col">When</th><th scope="col">Who</th><th scope="col">Action</th><th scope="col">Target</th><th scope="col">Network</th></tr></thead>
            <tbody>{items.map((e) => <tr key={e.id}><td>{e.at ? formatDateTime(e.at) : "—"}</td><td>{e.actor}</td><td>{e.action}</td><td className="ioc">{e.target}</td><td>{e.client}</td></tr>)}</tbody>
          </table>
        </ScrollRegion>
      )}
    </section>
  );
}
