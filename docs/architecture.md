# Architecture

ONYX has two editions that share one scoring engine.

| Edition | Purpose | Runtime | Data | Exposure |
|---|---|---|---|---|
| **Public edition** (`onyx-web`, `onyx-pipeline`) | Read-only demonstration for anyone with the link | Static files on GitHub Pages; Python engine in the browser through Pyodide | Real open-source data with provenance, plus labelled synthetic scenarios | Public, HTTPS, no login |
| **Full platform** (`onyx-api`, `onyx-dashboard`, workers, databases) | Analyst workstation: ingestion, enrichment, STIX/TAXII, rule generation, export | FastAPI, Celery, Redis, PostgreSQL, Neo4j, MongoDB, Elasticsearch, Qdrant via Docker Compose | Feeds that may need API keys; analyst data | Local or private network only |

The public edition never talks to the full platform. It has no backend, so there is nothing on the server side to authenticate, rate limit or patch.

## Public edition

```mermaid
flowchart TB
    subgraph CI["GitHub Actions (daily and on every push to main)"]
        F["fetch.py<br/>HTTPS allowlist, size cap,<br/>retry + backoff, rate limit, cache"] --> V["validate.py<br/>types, lengths, dates, ranges"]
        V --> B["dataset.py<br/>dedup, scoring, convergence"]
        B --> J["data/*.json + manifest.json"]
        J --> N["next build (static export)"]
        N --> O["onyx-web/out"]
    end
    O --> P["GitHub Pages (HTTPS)"]
    P --> Br["Visitor's browser"]
    Br --> WW["Web Worker: Pyodide + onyx_core.intel<br/>(same .py files as the pipeline)"]
```

### Layers

| Layer | Code | Responsibility |
|---|---|---|
| Engines | `onyx-core/onyx_core/intel/` (`model.py`, `scoring.py`, `history.py`, `convergence.py`, `indicators.py`, `bridge.py`), the public scoring model 3.0.0, independent of the original engines in `services/` ([ADR 0006](adr/0006-independent-public-scoring-model.md)) | Pure, standard-library Python. Deterministic for a given input and evaluation time. |
| Pipeline | `onyx-pipeline/onyx_pipeline/` | Reads authorised sources, validates every field, records provenance, runs the engines, writes the dataset. Standard library only. |
| Dataset | `onyx-web/public/data/` (built, never committed) | `manifest.json`, `attack.json`, `convergence.json`, `cves.json`, `indicators.json`, `scenarios.json` |
| Web | `onyx-web/app`, `components`, `lib` | Next.js 15 static export, TypeScript strict, Zod validation of every JSON file before use |
| Engine in the browser | `onyx-web/lib/engine*`, `scripts/prepare-assets.mjs` | Copies the `intel` engine files and a self-hosted Pyodide into `public/`, then runs them in a Web Worker through `bridge.handle(json)` |

### One engine, two runtimes

`bridge.py` exposes a single JSON entry point with four operations: `version`, `score`, `timeline` and `compare`. The pipeline imports the same functions directly. The browser posts the same JSON to the Web Worker, which calls `bridge.handle`. `scripts/prepare-assets.mjs` copies the engine files at build time and writes `engines/manifest.json` with their SHA-256, so a deployed site can be checked against the repository. See [ADR 0002](adr/0002-pyodide-same-engine.md).

### Data flow and failure handling

1. `fetch.py` refuses any host outside `ALLOWED_HOSTS` (`raw.githubusercontent.com`, `api.first.org`, `feodotracker.abuse.ch`) and any non-HTTPS URL, caps responses at 80 MiB, retries four times with exponential backoff and jitter, and spaces requests by at least one second per host.
2. Responses are cached under `.cache/onyx-pipeline`. With `--allow-stale`, a source that cannot be reached is served from its last good copy; its `retrieved_at` keeps the original date and the manifest carries a warning that the site displays.
3. With `--strict`, the build fails if a required source (ATT&CK, KEV) is unavailable, so a broken feed never silently publishes an empty page.
4. Every record goes through `validate.py`. Rejected records are counted per source in the manifest.
5. Collected content is treated as data only: it is parsed as JSON, never executed, and rendered by React, which escapes text.

### Security boundary

- Content Security Policy in a `<meta>` tag (GitHub Pages cannot send headers): `default-src 'self'`, `connect-src 'self'`, `object-src 'none'`, `form-action 'none'`, `base-uri 'self'`. `'wasm-unsafe-eval'` is needed by Pyodide; `'unsafe-inline'` for scripts is needed by the statically exported Next.js runtime. See [limitations](limitations.md).
- No cookie, no storage of visitor input, no analytics, no third-party request (checked by a Playwright test that fails on any request to another origin).
- Full threat model: [threat-model.md](threat-model.md).

## Full platform

```mermaid
flowchart LR
    subgraph Ingestion
        C["Connectors and crawlers<br/>(onyx-connectors, onyx-crawlers)"] --> Q["Redis Streams event bus"]
    end
    Q --> W["Celery workers<br/>enrichment, NLP, decay learning, persistence"]
    W --> PG[("PostgreSQL<br/>users, audit")]
    W --> N4[("Neo4j<br/>relationship graph")]
    W --> ES[("Elasticsearch<br/>search")]
    W --> QD[("Qdrant<br/>embeddings")]
    API["onyx-api (FastAPI)<br/>JWT, RBAC, rate limit, audit,<br/>TAXII 2.1, STIX export, rules"] --> PG
    API --> N4
    API --> ES
    DB["onyx-dashboard (Next.js 14)"] --> API
    EDGE["nginx TLS 1.3 edge (optional profile)"] --> API
```

The full platform is the original end-of-studies project, kept and hardened. Its status per component is in the [README](../README.md#repository-layout) and [audit](audit.md).

## Configuration profiles

| Profile | How to start | Data | Secrets | Intended use |
|---|---|---|---|---|
| **demo** | Public edition: `python -m onyx_pipeline build`, then `npm run build` in `onyx-web`. Legacy dashboard: `STANDALONE_MODE=true` | Open sources and labelled synthetic scenarios. The legacy seed fallback is off by default (`ONYX_SEED_FALLBACK=false`). | None | Public demonstration |
| **local** | `python3 scripts/gen_env.py && docker compose up -d` | Whatever the analyst ingests | Random values generated into `.env` (never committed) | Development on one machine |
| **production** | Same Compose file with `ONYX_ENV=production` and real secrets, optionally `--profile tls` | Analyst data | From the environment or a secret manager | Private deployment |

With `ONYX_ENV=production`, `security_policy.enforce()` aborts start-up on any critical finding: debug on, a missing, short or placeholder JWT or secret key, the JWT secret equal to the secret key, a service password left empty or at a repository default, or a wildcard CORS origin. In development the same findings are only warnings.
