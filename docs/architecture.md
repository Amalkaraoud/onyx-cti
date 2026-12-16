# Architecture

ONYX CTI has four parts that share one scoring engine. The API also publishes what it holds in the formats other security tools read.

```mermaid
flowchart LR
  subgraph Sources["Open sources (HTTPS, allowlisted)"]
    ATT[MITRE ATT&CK]
    KEV[CISA KEV]
    EPSS[FIRST EPSS]
    FEO[abuse.ch Feodo]
  end
  subgraph Build["Build (Render, CI or local)"]
    PIPE[onyx-pipeline<br/>fetch, validate, score]
  end
  subgraph Static["Render static site"]
    WEB[Next.js export]
    PY[Pyodide + onyx_engine]
  end
  subgraph Render["Render free web service"]
    API[FastAPI onyx_api<br/>auth, audit, rate limits]
    ENG[onyx_engine]
  end
  DB[(Neon PostgreSQL)]
  Sources --> PIPE
  PIPE -->|JSON dataset + manifest| WEB
  PIPE -->|snapshot| API
  WEB -->|fetch, bearer token| API
  API --> DB
  API --- ENG
  WEB --- PY
  API -->|STIX 2.1, MISP, Sigma, YARA, TAXII 2.1| SOC[SOC tools]
```

| Part | Directory | Role | Runtime |
|---|---|---|---|
| Scoring engine | `engine/onyx_engine` | Explainable, lineage-aware scoring; indicator canonicalisation; group similarity | Python standard library only |
| Dataset builder | `pipeline/onyx_pipeline` | Downloads open sources, validates every field, records provenance, writes JSON | Python, GitHub Actions |
| API | `api/onyx_api` | REST API: public reads, analyst writes, accounts, audit log, live scoring, exports and a read-only TAXII 2.1 server | FastAPI, SQLAlchemy 2, PostgreSQL |
| Web client | `web/` | Static explorer, Signal Lab (engine in the browser), analyst workspace | Next.js static export, Pyodide |

## One engine, three runtimes

The engine imports nothing outside the standard library, so the same files run in
the API, in the pipeline and in the browser. A score shown on a page, returned by
the API and asserted in a test comes from the same code
([ADR 0002](adr/0002-same-engine-in-the-browser.md)). The API never stores a
score: it stores observations and decisions and computes the score on each
request, so a score never goes stale in the database.

## Data model

| Table | Content |
|---|---|
| `indicators` | Canonical value and type, title, tags, `synthetic` flag |
| `observations` | Who reported the indicator, whether it copies another source (`upstream`), verdict, Admiralty grade, observation and publication times |
| `decisions` | Analyst confidence (0-100) and note, with author and time |
| `vulnerabilities` | CISA KEV snapshot, with EPSS when available |
| `groups` | ATT&CK groups and their techniques |
| `users` | Username, scrypt hash, role (`admin` or `analyst`), disabled flag |
| `audit_log` | Every sign-in and every write: actor, action, target, truncated client network |
| `meta` | Schema version and dataset provenance |

## Request flow for an analyst write

1. The browser sends `POST /api/indicators/{id}/decisions` with `Authorization: Bearer <token>`.
2. Middleware: body size limit (64 KB), rate limit per client, CORS allowlist.
3. The token is verified (HS256, issuer, audience, expiry); the user is reloaded
   from the database, so a disabled account or a changed role takes effect at once.
4. The body is validated (bounded fields, no unknown keys).
5. The decision and an audit event are written in one transaction.
6. The response contains the recomputed score and its explanation.

## Deployment

| Environment | Web | API | Database |
|---|---|---|---|
| Local | `docker compose up --build` (nginx, port 8080) | container, port 8000 | PostgreSQL 17 container |
| Public demonstration | Render static site (`render.yaml`) | Render free web service (`render.yaml`) | Neon free plan |
| Tests | Vitest + jsdom; Playwright in CI | pytest with SQLite and PostgreSQL 17 | — |

## Interoperability

| Endpoint | Format | Content |
|---|---|---|
| `GET /api/export/indicators.stix.json` | STIX 2.1 bundle | Every exportable indicator; `confidence` is the ONYX score, `x_onyx_state` its freshness state |
| `GET /api/export/indicators.misp.json` | MISP event (file import) | Every indicator; only `valid` and `degrading` ones flagged for detection |
| `GET /api/export/rules.sigma.yml` | Sigma (YAML documents) | Rules for `valid` and `degrading` indicators (`?scope=all` for every one) |
| `GET /api/export/rules.yar` | YARA | One rule, same scope |
| `GET /taxii2/` and below | TAXII 2.1, read-only | One API root, one collection, paging, `added_after`, `match[id]`, `match[type]`, manifest |

Ids are deterministic, so a partner that imports twice updates the same objects.
The code is in `api/onyx_api/interop/` and `api/onyx_api/routers/interop.py`.

See [deployment](deployment.md) and [hosting](hosting.md).

## Report analysis

`nlp/onyx_nlp` holds the indicator rules and SciBERT inference. The model is optional:
without it the API answers 503 on `/api/nlp/analyze` and the rest is unaffected.
The free hosting tier is too small for the model, so the public demonstration runs it
in the visitor's browser. See [SciBERT](scibert.md) and [geolocation](geolocation.md).
