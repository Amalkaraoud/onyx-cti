<div align="center">

<p>
  <img src="docs/images/logo-fss.png" alt="Logo de la Faculté des Sciences de Sfax" width="88" align="middle">
  &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;
  <img src="docs/images/irs-technology.png" alt="I. R. S. Technology" width="220" align="middle">
</p>

# ONYX CTI

**Explainable threat-intelligence scoring: know why an indicator deserves trust, and when it stops deserving it.**

[![CI](https://github.com/Amalkaraoud/onyx-cti/actions/workflows/ci.yml/badge.svg)](https://github.com/Amalkaraoud/onyx-cti/actions/workflows/ci.yml)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-334155.svg)](LICENSE)

</div>

ONYX CTI was co-developed by **Amal Karaoud** and **Mahdi Ghozzi** as their final-year project (PFE) at
**I. R. S. Technology**, for the Bachelor's degree in Computer Systems Engineering,
Faculty of Sciences of Sfax (2025-2026). The code here has been reworked since the defence.

**[Live demo](https://amalkaraoud.github.io/onyx-cti/)** · try the
[SciBERT report analyzer](https://amalkaraoud.github.io/onyx-cti/analyzer/), which runs in your browser
(111 MB model download on first use). The demo is a static site rebuilt daily from open sources. The analyst
workspace needs the API, which is not hosted: it starts locally with one command (see [Run it locally](#run-it-locally)).

![Signal Lab: two indicators with the same starting score diverge as evidence changes](docs/images/signal-lab-divergence.png)

## The problem

Threat feeds repeat each other, scores never age, and most confidence numbers are
black boxes. An address listed by five aggregators is often one report copied
four times. A blocklist entry from last year still looks "high confidence" today.
Analysts block stale infrastructure and cannot explain why a score is what it is.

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
  runs the real code.
- **Reads reports.** Rules extract indicators; a SciBERT model (from MITRE CTID's TRAM, not trained
  here) suggests ATT&CK techniques for an analyst to check: [method and measures](docs/scibert.md).
- **Speaks the formats SOC tools read.** STIX 2.1 and MISP exports, Sigma and YARA
  rules, and a read-only TAXII 2.1 server.

## Features

| Area | What you can do |
|---|---|
| **Overview** | Dataset counts, freshness of the open sources, score distribution and recent KEV additions |
| **Signal Lab** | Edit the evidence of an indicator and watch the score move, computed in your browser by the real engine |
| **Report analyzer** | Paste a report: indicators and suggested ATT&CK techniques, computed in your browser (the model is a 111 MB download) |
| **Indicators** | Search and filter by kind and state; every score opens its explanation |
| **Vulnerabilities** | CISA Known Exploited Vulnerabilities with FIRST EPSS, ransomware use, due dates, filters and sorting |
| **Groups and ATT&CK** | MITRE ATT&CK groups, their techniques on the matrix, and the groups closest by behaviour (with the caveat that similarity is not attribution) |
| **Analyst workspace** | A real API and PostgreSQL database: sign-in, admin and analyst roles, new indicators, observations and decisions, an audit log, and exports |
| **Interoperability** | `/api/export/indicators.stix.json`, `indicators.misp.json`, `rules.sigma.yml`, `rules.yar`, and TAXII 2.1 at `/taxii2/` |

![Analyst workspace with a score explanation](docs/images/workspace.png)

## A concrete scenario

The demo database holds synthetic indicators (documentation-only addresses,
fictional sources). One of them, `203.0.113.77`, is listed by four feeds.

1. **Naive view.** Four mentions: most tools would call it well corroborated.
2. **ONYX view.** Three of the four feeds declare that they copy
   `demo-community-list`. They form one lineage, so ONYX counts **one**
   independent source and lists the three copies as ignored.
3. **The score**, computed by the API (algorithm 3.0.0) two days after the last
   observation. With no analyst decision, the analyst weight (0.10) is spread over
   the other four, so the effective weights are 0.333, 0.278, 0.278 and 0.111.

   | Factor | Value | How | Contribution |
   |---|---|---|---|
   | Source reliability | 0.60 | best original source graded C | 0.333 × 0.60 = 0.200 |
   | Corroboration | 0.50 | `1 − 0.5^1`, one lineage | 0.278 × 0.50 = 0.139 |
   | Freshness | 0.63 | `2^(−48 h / 72 h)` for an IPv4 address | 0.278 × 0.63 = 0.175 |
   | Context | 0.50 | neutral prior, nothing known about your organisation | 0.111 × 0.50 = 0.056 |
   | **Composite** | | | **0.57, moderate, band 0.42 to 0.72** |

   The band is wider than usual because only one independent source supports it.
   Compare `198.51.100.23`, seen by three independent sources a few hours ago:
   **0.86, high**.
4. **What happens next.** The state is `degrading` today. Without a new
   observation it becomes `stale` after 4.5 days and `obsolete` after 12, and it
   drops out of the Sigma and YARA exports, which only include `valid` and
   `degrading` indicators. An analyst can record a decision; it is audited and
   enters the score with weight 0.10.

The full method, with every constant and why it was chosen, is in
[methodology](docs/methodology.md).

## Architecture

```mermaid
flowchart LR
  S[Open sources<br/>ATT&CK · KEV · EPSS · Feodo] --> P[Pipeline<br/>validate · dedupe · provenance]
  P --> SN[(data/snapshot)]
  SN --> W[Static web client<br/>Render static site + Pyodide]
  SN --> A
  W -->|HTTPS, bearer token| A[FastAPI API<br/>Render, Docker]
  A --> D[(PostgreSQL<br/>Neon)]
  A -->|STIX · MISP · Sigma · YARA · TAXII 2.1| T[SOC tools]
  E[onyx_engine<br/>standard library only] -.-> P & W & A
```

| Directory | Content |
|---|---|
| [`engine/`](engine) | Scoring engine: lineage, freshness, disputes, canonicalisation, group similarity |
| [`pipeline/`](pipeline) | Dataset builder: allowlisted HTTPS fetches, strict validation, provenance manifest |
| [`api/`](api) | FastAPI service: public reads, analyst writes, exports, TAXII, scrypt passwords, JWT, rate limits, audit log |
| [`nlp/`](nlp) | Indicator rules and SciBERT inference, model build and evaluation |
| [`web/`](web) | Next.js static export: overview, explorer, Signal Lab, workspace |
| [`data/snapshot/`](data/snapshot) | Pipeline output committed as a snapshot and loaded by the API and the site |

More in [architecture](docs/architecture.md) and the [decision records](docs/adr).

## Technologies

Python 3.12, FastAPI, SQLAlchemy 2, PostgreSQL 17, PyJWT, scrypt · Next.js 15
(static export), React, TypeScript, zod, Pyodide · Docker, Docker Compose,
nginx (unprivileged) · GitHub Actions, Render, Neon · pytest, Hypothesis, mypy,
ruff, bandit, Vitest, Playwright, axe-core, Gitleaks, pip-audit.

## Run it locally

Windows, with Docker Desktop running:

```powershell
git clone https://github.com/Amalkaraoud/onyx-cti.git
cd onyx-cti
.\Start-ONYX.ps1            # -Stop, -Restart, -Reset; prints the addresses when healthy
```

Linux or macOS:

```bash
git clone https://github.com/Amalkaraoud/onyx-cti.git
cd onyx-cti
python3 scripts/gen_env.py   # creates .env with random secrets
docker compose up --build --wait
```

Web client: <http://localhost:8080> · API documentation: <http://localhost:8000/api/docs>
(use `localhost`: the API accepts calls from `http://localhost:8080`).
`Start-ONYX.ps1` creates an administrator with a random password and prints it once.
Other options are in [deployment](docs/deployment.md).

## Test results

Recorded on 2026-12-16; details and commands in [testing](docs/testing.md).

| Suite | Result |
|---|---|
| Engine | 103 passed |
| Pipeline | 61 passed |
| API on SQLite / on PostgreSQL 17 | 58 passed on each; line coverage 91 % |
| Web unit | 66 passed; line coverage 91 %, branch coverage 77 %; type check, lint and static build clean |
| Docker Compose stack, external smoke test | Started from a clean clone with `Start-ONYX.ps1`; 20 of 20 smoke checks, including sign-in and an audited write |
| Gitleaks, pip-audit, npm audit, licence gates, actionlint | no leak; no known vulnerability (pip-audit, npm audit); licences accepted; actionlint clean |

Browser end-to-end tests (desktop and mobile, WCAG 2.2 AA rules) run in GitHub
Actions on every push.

## Security

- No default account; the first administrator comes from two environment variables.
- Passwords hashed with scrypt; short-lived signed tokens kept in memory only.
- Rate limits on sign-in and on every route; 64 KB request limit; strict input models.
- Every sign-in and write is audited, with client addresses truncated to their network.
- Strict security headers and CSP on the API and the site; CORS allowlist.
- Exports and TAXII are read-only; the API never connects to an address a caller supplies.
- Container runs as a non-root user with a read-only filesystem and no capabilities.
- CI runs Gitleaks, pip-audit, npm audit, bandit and licence gates.

Read the [threat model](docs/threat-model.md). To report a vulnerability, see [SECURITY.md](SECURITY.md).

## Limits

This is a demonstration on free hosting, not a production service: cold starts,
monthly limits, synthetic indicators in the workspace, and scores that are
heuristic confidence estimates rather than probabilities. Generated Sigma and YARA
rules are a starting point to review, not tested detections. Read
[known limitations](docs/limitations.md) and [what the free tiers allow](docs/hosting.md).

## Data, licences and credits

The code is released under the [Apache License 2.0](LICENSE). IP geolocation is optional and uses a database that [you download yourself](docs/geolocation.md).
Data keeps its owners' terms: MITRE ATT&CK (royalty-free, notice required),
CISA KEV (CC0 1.0), FIRST EPSS (free to use, attribution requested), abuse.ch Feodo
Tracker (CC0). The browser engine runs on Pyodide (MPL-2.0). Synthetic indicators
use only documentation-reserved values. See [NOTICE](NOTICE),
[data sources](docs/data-sources.md) and [licensing](docs/licensing.md).

## Authors and credits

- **Amal Karaoud** and **Mahdi Ghozzi**: platform, as their final-year project.
- **I. R. S. Technology**: host company of the project. Its name and logo belong to it and are not covered by the licence below.
- **SciBERT** (Allen Institute for AI) and **TRAM** (MITRE Center for Threat-Informed Defense): the language model.

Maintained by [Amal Karaoud](https://github.com/Amalkaraoud).
