# Changelog

All notable changes are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [4.0.0] - 2026-12-16

One repository: the rebuilt platform joins the prototype's history in
`CTI-Platform-` ([ADR 0006](docs/adr/0006-one-repository.md),
[history](docs/history.md)). Version 4 follows the prototype's 3.x.

### Added

- STIX 2.1 and MISP exports, Sigma and YARA rules, and a read-only TAXII 2.1
  server, built from the same scores as the indicator list. The rule generator
  and STIX builder are ported from the prototype with their tests; the analyst
  workspace links to each download.
- Render static site for the web client in `render.yaml`, building the dataset
  live with a fallback to the committed snapshot.
- Scheduled uptime check of the deployed demo (`.github/workflows/uptime.yml`).
- `Start-ONYX.ps1`: the whole platform on Windows with one command.

### Changed

- Project name, links, package names and token issuer follow the repository
  (`CTI-Platform-`, `onyx-cti-*`).
- The prototype's push senders (TAXII, MISP, Splunk), dark-web crawlers, NLP and
  AI chat assistant, extra databases and old dashboard are retired; the reasons are in
  [history](docs/history.md).

## [1.0.0] - 2026-12-15

First release of the rebuilt platform, prepared in a separate repository and
merged here in 4.0.0.

### Added

- `onyx_engine` 3.0.0: lineage-aware, explainable scoring with per-type decay,
  disputes, analyst decisions, uncertainty bands and input digests; indicator
  canonicalisation; ATT&CK group similarity. Standard library only.
- `onyx_pipeline`: dataset builder for MITRE ATT&CK, CISA KEV, FIRST EPSS and
  abuse.ch Feodo Tracker, with an HTTPS allowlist, strict validation and a
  provenance manifest.
- `onyx_api` 1.0.0: FastAPI service on PostgreSQL with public reads, live scoring,
  analyst writes, administrator and analyst roles, scrypt passwords, signed
  short-lived tokens, rate limits, an audit log and synthetic demonstration data.
- Web client: overview, Signal Lab running the engine in the browser,
  indicators, vulnerabilities, groups, ATT&CK matrix, methodology and the analyst
  workspace.
- Docker images, Docker Compose stack, Render Blueprint, CI and GitHub Pages
  workflows (Pages unused while the repository is private), external smoke test for a deployed API.
- Documentation: architecture, threat model, deployment, hosting limits,
  limitations, testing and decision records.
- Licence gates for the pinned API runtime and for the code the web site ships,
  a generated third-party notice file linked from every page, and
  [licensing](docs/licensing.md).
