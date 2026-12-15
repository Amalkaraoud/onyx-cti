# ONYX CTI

**Explainable cyber threat intelligence.** ONYX scores indicators of compromise from open sources and shows why each score moves: which sources really confirm it, how old the evidence is, and what contradicts it.

[![ci](https://github.com/Amalkaraoud/CTI-Platform-/actions/workflows/ci.yml/badge.svg)](https://github.com/Amalkaraoud/CTI-Platform-/actions/workflows/ci.yml)
[![deploy-pages](https://github.com/Amalkaraoud/CTI-Platform-/actions/workflows/deploy-pages.yml/badge.svg)](https://github.com/Amalkaraoud/CTI-Platform-/actions/workflows/deploy-pages.yml)

**Live demo:** https://amalkaraoud.github.io/CTI-Platform-/ (public, read-only, no login)

![Landing page of the public edition](docs/images/home.png)

## Why it exists

Most threat feeds say an address is malicious. They rarely say whether that claim is still worth acting on, or whether five feeds listing it are five confirmations or one report copied four times. Analysts then block stale addresses, miss contradictions, and cannot explain a score to the person who asks.

ONYX answers three questions for every indicator:

| Question | How ONYX answers it |
|---|---|
| Is it still fresh? | Freshness decays from the last time a source *observed* it, and halves at every half-life, which depends on the kind of indicator (three days for an address, a year for a file hash). |
| How many sources really confirm it? | Sources are grouped into lineages. An aggregator that republishes abuse.ch is the same evidence, so ten copies count once. |
| Does anything contradict it? | A source that later says *benign*, *false positive* or *retracted* lowers the score, with a visible reason. |

Every score comes with its factors, an uncertainty band, the algorithm version and a digest of its inputs, so the same evidence always gives the same, reproducible result.

## What you can try in the demo

| Page | What it shows | Data |
|---|---|---|
| [Overview](https://amalkaraoud.github.io/CTI-Platform-/dashboard/) | Known exploited vulnerabilities, ransomware use, threat groups | Real, from the open sources below |
| [Signal Lab](https://amalkaraoud.github.io/CTI-Platform-/lab/) | Two indicators that start with the same score and diverge; five feed mentions that are only one confirmation. Edit the evidence and the real Python engine recomputes in your browser. | Synthetic, labelled, documentation addresses (RFC 5737) |
| [Indicators](https://amalkaraoud.github.io/CTI-Platform-/indicators/) | Botnet command-and-control addresses scored by the engine, with their breakdown | Real, abuse.ch Feodo Tracker |
| [Vulnerabilities](https://amalkaraoud.github.io/CTI-Platform-/vulnerabilities/) | CISA KEV catalogue with EPSS when available, search, filters | Real |
| [Groups](https://amalkaraoud.github.io/CTI-Platform-/actors/) and [ATT&CK](https://amalkaraoud.github.io/CTI-Platform-/attack/) | Technique overlap between groups (weighted Jaccard), never presented as attribution | Real, MITRE ATT&CK |
| [Methodology](https://amalkaraoud.github.io/CTI-Platform-/methodology/) | Formula, weights, source grades (Admiralty scale), half-lives, limits, and every source with its licence and retrieval date | Real |

![Signal Lab: two scenarios, the real engine recomputing in the browser](docs/images/signal-lab-copies.png)

A five-minute walkthrough for reviewers is in [docs/demo-script.md](docs/demo-script.md).

## How it works

```mermaid
flowchart LR
    S["Open sources<br/>MITRE ATT&CK · CISA KEV<br/>FIRST EPSS · abuse.ch Feodo"] --> P["onyx-pipeline<br/>allowlist, retry, rate limit,<br/>validation, provenance"]
    P --> D["Versioned JSON dataset<br/>+ manifest (SHA-256, dates, licences)"]
    E["onyx_core.intel<br/>scoring engines (Python)"] --> P
    E --> W["Pyodide in a Web Worker<br/>(same Python code in the browser)"]
    D --> UI["onyx-web<br/>Next.js static site"]
    W --> UI
    UI --> GH["GitHub Pages (HTTPS)"]
```

- **One engine, two runtimes.** The scoring code in `onyx-core/onyx_core/intel` is standard-library Python. The pipeline runs it at build time; the website runs the very same files in the browser through a self-hosted Pyodide runtime, so the Signal Lab is not a JavaScript imitation of the engine.
- **No server to attack.** The public edition is a static site with a strict Content Security Policy, no login, no form, no cookie and no third-party request. Nothing a visitor does is stored.
- **Rebuilt every day.** A scheduled GitHub Actions workflow rebuilds the dataset from the sources and redeploys. If a feed is briefly down, the last good copy is reused and the page says so with its original date.

Details: [architecture](docs/architecture.md), [scoring methodology](docs/methodology.md), [data sources and licences](docs/data-sources.md), [decisions (ADRs)](docs/adr/).

## Repository layout

| Folder | Role | Status |
|---|---|---|
| `onyx-core/` | STIX models, the public scoring model (`intel/`), the original platform engines (`services/`), storage clients | Engines: tested, strictly typed |
| `onyx-pipeline/` | Builds the public dataset from authorised open sources | Tested |
| `onyx-web/` | Public read-only website (Next.js 15, static export) | Tested; deployed to GitHub Pages by CI |
| `onyx-api/` | FastAPI backend of the full platform (JWT, RBAC, TAXII 2.1, STIX export, rules) | Unit-tested; not deployed publicly |
| `onyx-analyzers/`, `onyx-connectors/` | YARA and Sigma generation; MISP, TAXII and Splunk export | Unit-tested against local stand-ins |
| `onyx-nlp/` | SciBERT-based extraction and TTP mapping | Not covered by CI (heavy models) |
| `onyx-crawlers/` | Clear-web and Tor crawlers | Not run; never part of the public edition |
| `onyx-dashboard/` | Original analyst dashboard (Next.js 14) | Legacy, see [notes](docs/legacy-dashboard.md) |
| `demo/` | Original Signal Lab (stdlib Python + HTML) | Kept, rebuilt in CI |

## Run it locally

Public edition (needs Python 3.12+ and Node.js 22):

```bash
python -m pip install -e ./onyx-core -e ./onyx-pipeline
python -m onyx_pipeline build --out onyx-web/public/data
cd onyx-web
npm ci
npm run dev            # http://localhost:3000
```

Full platform with Docker Compose (Redis, PostgreSQL, Neo4j, MongoDB, Elasticsearch, Qdrant, API, dashboard):

```bash
python3 scripts/gen_env.py   # writes .env with random secrets; never commit it
docker compose up -d
```

More in [docs/deployment.md](docs/deployment.md) and [docs/testing.md](docs/testing.md).

## Quality gates

Every pull request runs:

| Check | Scope |
|---|---|
| pytest with line and branch coverage (Python 3.12 and 3.13) | all Python packages except `onyx-nlp`; at least 95% on the scoring engines and the pipeline |
| Hypothesis property tests | public scoring model, original decay and confidence engines, indicator parsing, validation |
| Ruff and mypy `--strict` | scoring engines and pipeline |
| TypeScript strict, ESLint, Vitest with coverage | web edition |
| Playwright on desktop and mobile, axe-core WCAG 2.2 AA | every page, the in-browser engine, keyboard use, no third-party request |
| Gitleaks | whole Git history |
| `docker compose config` | Compose file |

Latest measured figures, and what is *not* tested, are in [docs/testing.md](docs/testing.md) and [docs/limitations.md](docs/limitations.md).

## Security

The public edition has no backend, no account and no user input that leaves the browser. The full platform's controls (JWT, RBAC, rate limiting, audit trail, TLS 1.3 edge) and their verification status are in the [threat model](docs/threat-model.md). Report a vulnerability as described in [SECURITY.md](SECURITY.md).

## Data and licences

Only sources whose terms allow republication are used in the public edition: MITRE ATT&CK (with its notice), CISA KEV (CC0), FIRST EPSS (attribution), abuse.ch Feodo Tracker (CC0). Every build records each source's URL, licence, retrieval time and SHA-256 in `data/manifest.json`, shown on the Methodology page. Sources with restrictive terms (for example URLhaus, ThreatFox, MalwareBazaar, GeoLite2) are excluded. See [docs/data-sources.md](docs/data-sources.md).

## Project documents

[Architecture](docs/architecture.md) · [Methodology](docs/methodology.md) · [Data sources](docs/data-sources.md) · [Threat model](docs/threat-model.md) · [Audit, before and after](docs/audit.md) · [Testing](docs/testing.md) · [Benchmark](docs/benchmark.md) · [Deployment and operations](docs/deployment.md) · [Hosting comparison](docs/hosting.md) · [Limitations](docs/limitations.md) · [Roadmap](docs/roadmap.md) · [Demo script](docs/demo-script.md) · [Legacy dashboard](docs/legacy-dashboard.md) · [Decisions](docs/adr/) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Changelog](CHANGELOG.md)

## Licence and author

Copyright (c) 2026 Amal Karaoud. All rights reserved, see [LICENSE](LICENSE). Prior written authorisation is required to reuse original work owned by Amal Karaoud. Third-party rights and previously granted licences remain unaffected; data and dependencies stay under their own terms ([data sources](docs/data-sources.md), [limitations](docs/limitations.md#licences-and-ownership)).
