# Changelog

All notable changes to this project. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Dates are in UTC.

## [Unreleased]

Work on branch `feat/onyx-product-hardening`, compared with `6beaa4e` on `main`.

### Added

- **Public edition** (`onyx-web`): static, read-only Next.js 15 site for GitHub Pages with Overview, Signal Lab, Indicators, Vulnerabilities, Groups, ATT&CK and Methodology pages. Real open-source data with provenance; synthetic scenarios labelled.
- **Real engine in the browser**: the Python scoring engine runs in a Web Worker through a self-hosted Pyodide runtime, with a JSON bridge (`onyx_core/intel/bridge.py`).
- **Scoring algorithm 2.0.0** (`onyx_core/intel/`): independent lineages so copies count once, freshness from observation time, reliability-weighted contradictions, uncertainty band with reasons, input digest, score history, IDF-weighted group similarity.
- **OSINT pipeline** (`onyx-pipeline`): MITRE ATT&CK, CISA KEV, FIRST EPSS and abuse.ch Feodo Tracker, with an HTTPS host allowlist, size cap, retries with backoff, rate limiting, cache, field validation and a manifest recording licence, retrieval date and SHA-256 per source. Last good copy reused with a visible warning when a source is briefly down.
- **CI**: tests of six Python packages on 3.12 and 3.13 with line and branch coverage and a 95% gate on critical modules, Ruff, mypy strict, TypeScript, ESLint, Vitest, Playwright with axe-core WCAG 2.2 AA, `docker compose config`, Gitleaks on the full history.
- **Deployment**: GitHub Pages workflow on push, daily schedule and manual trigger, with a smoke test against the live site. Dependabot for Actions, npm and pip.
- **Documentation**: English README, architecture, methodology, data sources, threat model with OWASP ASVS 5.0.0 mapping, audit, testing, benchmark, deployment, hosting comparison, limitations, roadmap, demo script, legacy notes, five ADRs, CONTRIBUTING and SECURITY.

### Fixed

- Decay could exceed 1.0 for future timestamps and propagate NaN.
- Without an analyst decision, source and freshness were counted twice and displayed weights differed from applied ones.
- The API served its bundled seed file as live, verified intelligence when feeds failed; the fallback is now off by default and labelled.
- The legacy dashboard showed random numbers as real data.
- Real third-party addresses (including a GitHub Pages address and `scanme.nmap.org`) were presented as threat infrastructure; replaced by RFC 5737 documentation addresses and `.example` domains.
- A refresh token was accepted as an API access token.
- The event bus consumer stopped at the first Redis error because of a missing import.
- The pipeline followed redirects without re-checking the host allowlist.
- The local API and dashboard listened on every interface; they now bind to `127.0.0.1`.

### Changed

- Storage clients are imported lazily so the engines load without database drivers.
- The original Signal Lab page (`demo/`) is rebuilt from the current engines in CI.
- The two original engine modules pass Ruff and are linted in CI (no behaviour change).

### Known limitations

See [docs/limitations.md](docs/limitations.md). Notably: several read routes of the full platform are not authenticated yet, and the public site is not deployed until GitHub Pages is enabled.
