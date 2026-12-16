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
| Deployed API | `scripts/smoke_api.py` (standard library) | Health, HTTPS headers, CSP, data, explanations, what-if, writes refused without a token, no default admin, CORS allow and deny, optional signed-in write | `python scripts/smoke_api.py <url> --origin <site>` |
| Supply chain | pip-audit, npm audit, Gitleaks | Known vulnerabilities in pinned dependencies; secrets in the history | CI `security` job |

## Results recorded for version 1.0.0

Run on 2026-12-15 on Linux, Python 3.13 (engine, pipeline and API tests) and
Node 22. The API image itself uses Python 3.12.

| Suite | Result |
|---|---|
| Engine | 103 passed |
| Pipeline | 61 passed |
| API on SQLite | 35 passed |
| API on PostgreSQL 17 | 35 passed |
| Web unit | 65 passed; line coverage 91 %, branch coverage 77 % |
| API container (read-only filesystem, no capabilities) against PostgreSQL 17 | `smoke_api.py`: 18 of 18 checks passed, data kept across a restart |
| bandit (API) | no issue |
| pip-audit (API lock file) | no known vulnerability |

Browser end-to-end tests and the Gitleaks scan run in GitHub Actions; their
results are in the workflow runs of the repository.

## Test data

- API tests seed the synthetic indicators and load the real snapshot in
  `data/snapshot/`.
- Web unit tests use API responses recorded from a local instance in
  `web/tests/fixtures/api/` (synthetic data only).
- The CI end-to-end administrator is created from throwaway values in the
  workflow; no production credential is used anywhere in tests.
