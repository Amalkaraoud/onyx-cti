# ONYX CTI Community

**Explainable threat-intelligence scoring: know why an indicator deserves trust, and when it stops deserving it.**

[![CI](https://github.com/Amalkaraoud/onyx-cti-community/actions/workflows/ci.yml/badge.svg)](https://github.com/Amalkaraoud/onyx-cti-community/actions/workflows/ci.yml)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-black.svg)](LICENSE)

**Live demonstration:** <https://amalkaraoud.github.io/onyx-cti-community/>
(the analyst workspace wakes a free API on first use, which takes about a minute)

![Signal Lab: two indicators with the same starting score diverge as evidence changes](docs/images/signal-lab-divergence.png)

## The problem

Threat feeds repeat each other, scores never age, and most confidence numbers are
black boxes. An address listed by five aggregators is often one report copied
four times. A blocklist entry from last year still looks "high confidence" today.
Analysts end up blocking stale infrastructure and cannot explain why a score is
what it is.

## What ONYX does

- **Counts independent evidence, not mentions.** Sources that copy one another are
  grouped into lineages, and each lineage counts once.
- **Lets evidence age.** Freshness comes from when an indicator was last *observed*,
  not when a feed republished it. Each indicator type decays at its own rate.
- **Shows every factor.** Each score comes with its source reliability,
  corroboration, freshness, disputes, analyst decision, an uncertainty band, the
  algorithm version and a digest of its inputs.
- **Runs the same engine everywhere.** One standard-library Python package scores
  in the API, in the data pipeline and in your browser (Pyodide), so the demo
  proves the real code.

## Try it

| | |
|---|---|
| **Signal Lab** | Edit the evidence and watch the score move, computed in your browser |
| **Vulnerabilities** | CISA Known Exploited Vulnerabilities, searchable, with EPSS when available |
| **Groups and ATT&CK** | 170+ MITRE ATT&CK groups compared by the techniques they use, with the caveats of such comparisons |
| **Analyst workspace** | A real API and database: score explanations, observations, decisions, roles and an audit log. Indicators there are synthetic |

![Analyst workspace with a score explanation](docs/images/workspace.png)

## Run it locally

```bash
git clone https://github.com/Amalkaraoud/onyx-cti-community.git
cd onyx-cti-community
python scripts/gen_env.py   # creates .env with random secrets
docker compose up --build
```

Web client: <http://127.0.0.1:8080> · API documentation: <http://127.0.0.1:8000/api/docs>.
Other options are in [deployment](docs/deployment.md).

## Architecture

```mermaid
flowchart LR
  S[Open sources<br/>ATT&CK · KEV · EPSS · Feodo] --> P[Pipeline<br/>GitHub Actions]
  P --> W[Static web client<br/>GitHub Pages + Pyodide]
  W -->|HTTPS, bearer token| A[FastAPI API<br/>Render]
  A --> D[(PostgreSQL<br/>Neon)]
  E[onyx_engine<br/>stdlib only] -.-> P & W & A
```

| Directory | Content |
|---|---|
| [`engine/`](engine) | Scoring engine: lineage, freshness, disputes, canonicalisation, group similarity |
| [`pipeline/`](pipeline) | Dataset builder: allowlisted HTTPS fetches, strict validation, provenance manifest |
| [`api/`](api) | FastAPI service: public reads, analyst writes, scrypt passwords, JWT, rate limits, audit log |
| [`web/`](web) | Next.js static export: explorer, Signal Lab, workspace |
| [`data/snapshot/`](data/snapshot) | Pipeline output committed as a snapshot: loaded by the API and by the local web image; Pages rebuilds it live |

More in [architecture](docs/architecture.md) and the
[decision records](docs/adr).

## Security

- No default account; the first administrator comes from two environment variables.
- Passwords hashed with scrypt; short-lived signed tokens kept in memory only.
- Rate limits on sign-in and on every route; 64 KB request limit; strict input models.
- Every sign-in and write is audited, with client addresses truncated to their network.
- Strict security headers and CSP on the API and the site; CORS allowlist.
- Container runs as a non-root user with a read-only filesystem and no capabilities.
- CI runs Gitleaks, pip-audit, npm audit and bandit.

Read the [threat model](docs/threat-model.md). To report a vulnerability, see [SECURITY.md](SECURITY.md).

## Quality

Engine, pipeline and API tests (the API on SQLite and PostgreSQL), strict typing,
web unit tests with coverage thresholds, and browser end-to-end tests with
automated WCAG 2.2 AA checks. Details and recorded results: [testing](docs/testing.md).

## Data and licences

The code is released under the [Apache License 2.0](LICENSE).
Data keeps its owners' terms: MITRE ATT&CK (royalty-free, notice required),
CISA KEV (CC0 1.0), FIRST EPSS (free to use, attribution requested), abuse.ch Feodo
Tracker (CC0). Synthetic indicators use only documentation-reserved values.
See [NOTICE](NOTICE), [data sources](docs/data-sources.md) and [licensing](docs/licensing.md),
which records the dependency licence audit checked in CI.

## Limits

This is a demonstration on free hosting, not a production service. Read
[known limitations](docs/limitations.md) and [what the free tiers allow](docs/hosting.md).

## Author

Amal Karaoud — network, systems and cloud security.
[GitHub](https://github.com/Amalkaraoud)
