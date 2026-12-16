# Changelog

All notable changes are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [1.0.0] - 2026-12-15

First public release.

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
  workflows, external smoke test for a deployed API.
- Documentation: architecture, threat model, deployment, hosting limits,
  limitations, testing and decision records.
- Licence gates for the pinned API runtime and for the code the web site ships,
  a generated third-party notice file linked from every page, and
  [licensing](docs/licensing.md).
