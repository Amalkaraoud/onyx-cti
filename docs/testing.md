# Testing

Every claim in the documentation has a test or a check behind it. This page lists
them and how to run them.

| Layer | Tool | What it covers | Command |
|---|---|---|---|
| Engine | pytest, ruff, mypy (strict) | Scoring maths, lineage, freshness, canonicalisation, similarity, standard-library-only rule | `cd engine && pytest && ruff check . && mypy` |
| Pipeline | pytest, ruff | Parsers against recorded fixtures, validation, provenance, failure isolation | `cd pipeline && pytest && ruff check .` |
| API | pytest on SQLite and PostgreSQL 17, ruff, mypy (strict), bandit | Configuration guards, passwords and tokens, rate limits, public reads, analyst writes, audit, roles, CORS, security headers, body limit, database outage (503), seeding | `cd api && pytest` (set `ONYX_TEST_DATABASE_URL` for PostgreSQL) |
| Web unit | Vitest, Testing Library, jsdom | Data contracts (zod), components, workspace against recorded API responses, engine bundling | `cd web && npm test` |
| Web end-to-end | Playwright, axe-core | Every page loads with no console or CSP error and passes WCAG 2.2 AA rules; Signal Lab in the browser; keyboard use; no third-party request; workspace sign-in, write and audit against a real API | `cd web && npm run build && npm run e2e` |
| Deployed API | `scripts/smoke_api.py` (standard library) | Health, HTTPS headers, CSP, data, explanations, what-if, STIX export, TAXII discovery, writes refused without a token, no default admin, CORS allow and deny, optional signed-in write | `python scripts/smoke_api.py <url> --origin <site>` |
| Uptime | `uptime.yml` (every six hours) | API smoke checks and the main static pages of the deployed site | set `ONYX_API_URL` and `ONYX_WEB_URL` |
| Supply chain | pip-audit, npm audit, Gitleaks | Known vulnerabilities in pinned dependencies; secrets in the history | CI `security` job |

## Results recorded for version 4.0.0

Run on 2026-12-16 on Linux, Python 3.13 (engine, pipeline and API tests) and
Node 22. The API image itself uses Python 3.12. The start script ran under
PowerShell 7.4; Windows PowerShell 5.1 on a real Windows machine is checked by
the person who runs it.

| Suite | Result |
|---|---|
| Engine | 103 passed |
| Pipeline | 61 passed |
| API on SQLite | 58 passed, line coverage 91 % |
| API on PostgreSQL 17 | 58 passed |
| Interoperability (part of the API suites) | STIX 2.1 bundle and MISP event built from the live list; Sigma parsed as YAML; YARA; TAXII 2.1 discovery, collections, paging, filters, single object, manifest, 406 on a wrong media type |
| Web unit | 66 passed; line coverage 91 %, branch coverage 77 % |
| Web static build (as on Render) | 12 routes exported; Pyodide and third-party notices served |
| `Start-ONYX.ps1` from a clean clone | images built, database, API and web healthy, 14 demo indicators, CORS checked; `-Status`, `-Restart`, `-Stop`, `-Reset` (cancelled, then confirmed) |
| `smoke_api.py` against that stack | 20 of 20 checks, including sign-in as the generated administrator and an audited decision |
| Static pages on that stack | `/`, `/indicators/`, `/workspace/`, `/methodology/`, data manifest, `pyodide.mjs` (`text/javascript`), notices: all 200 |
| ruff, mypy (strict), bandit | clean; bandit reports one low finding (random jitter in retry delays, not used for security) |
| pip-audit (API lock file), npm audit | no known vulnerability |
| Licence gates | 16 shipped web packages and every Python runtime package accepted |
| Gitleaks (full history of both lines) | no leak; one reviewed false positive listed in `.gitleaksignore` |
| actionlint (all workflows) | clean |

Browser end-to-end tests run in GitHub Actions; their results are in the
workflow runs of the repository.

## Test data

- API tests seed the synthetic indicators and load the real snapshot in
  `data/snapshot/`.
- Web unit tests use API responses recorded from a local instance in
  `web/tests/fixtures/api/` (synthetic data only).
- The CI end-to-end administrator is created from throwaway values in the
  workflow; no production credential is used anywhere in tests.
