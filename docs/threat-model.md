# Threat model

Scope: the public demonstration (static site on Render, API on Render,
PostgreSQL on Neon) and the local Docker deployment. Method: assets, trust
boundaries, STRIDE per component, then the control that answers each threat and
how it is tested.

## Assets

| Asset | Property | Where |
|---|---|---|
| Analyst accounts and tokens | Confidentiality, integrity | `users` table, browser memory |
| Signing secret (`ONYX_JWT_SECRET`) | Confidentiality | Render environment variable |
| Database connection string | Confidentiality | Render environment variable |
| Audit log | Integrity, accountability | `audit_log` table |
| Indicators, observations, decisions | Integrity | PostgreSQL |
| Availability of the demo | Availability | Free tiers with hard limits |
| Visitors' privacy | Confidentiality | No analytics, no cookies |

## Trust boundaries

1. Internet → Render static site (static files only).
2. Browser → API (public reads; writes need a bearer token).
3. API → PostgreSQL (TLS, credentials in the environment).
4. GitHub Actions → open sources (HTTPS allowlist; data parsed, never executed).
5. Maintainer → GitHub, Render, Neon accounts (two-factor authentication recommended).

## STRIDE

| Threat | Example | Control | Tested by |
|---|---|---|---|
| Spoofing | Forged or replayed token | HS256 with a secret of at least 32 bytes, issuer, audience and expiry checked, `alg: none` refused; 30-minute tokens | `test_security.py::test_token_rejects_tampering_other_secret_and_none_alg` |
| Spoofing | Default or guessable admin | No default account; first admin only from two environment variables, password of 12+ characters | `test_config.py::test_no_default_admin`, `test_auth_and_writes.py::test_no_admin_without_environment`, smoke test "no default admin/admin" |
| Spoofing | Password guessing | 5 attempts per minute per client and username; same answer and similar timing for unknown users (dummy hash) | `test_login_rate_limit`, `test_login_failure_is_generic_and_audited` |
| Tampering | Malformed or oversized input | Pydantic models with bounds and `extra=forbid`; canonicalisation of indicator values; 64 KB body limit | `test_what_if_validation`, `test_invalid_indicator_value`, `test_body_size_limit` |
| Tampering | SQL injection | SQLAlchemy bound parameters only; no raw SQL built from input | code review, bandit |
| Repudiation | An analyst denies a change | Every sign-in and write audited with actor, target and network | `test_analyst_flow_and_audit` |
| Information disclosure | Token theft through XSS | React escaping, strict CSP, token in memory only (no storage, no cookie) | `workspace.test.tsx` (storage never written) |
| Information disclosure | Cross-site reads of the API | CORS allowlist, no credentials mode | `test_cors_allowlist`, smoke test |
| Information disclosure | Secrets in the repository or images | `.env` ignored, Gitleaks in CI, secrets only in the hosting dashboard | CI `secrets` job |
| Information disclosure | Personal data in logs | No access log; audit stores the client network (/24, /48), not the address | `test_login_failure_is_generic_and_audited` |
| Denial of service | Flood of requests | Per-client rate limit (120/min), bounded pages (100 or 200 items), bounded bodies | `test_global_rate_limit` |
| Denial of service | Free-tier exhaustion | Documented limits; Neon suspends instead of deleting data; Render sleeps | [hosting](hosting.md) |
| Elevation of privilege | Analyst reads the audit log or creates users | Role checks on every admin route; role reloaded from the database | `test_analyst_flow_and_audit`, `test_disable_user_takes_effect_immediately` |
| Elevation of privilege | Container escape impact | Non-root user (uid 10001), read-only root filesystem, no capabilities, `no-new-privileges` | local container run (see testing) |

## Residual risks

- The rate limiter is in memory: it protects one instance, which is what the free tier runs.
- Swagger UI (`/api/docs`) loads its assets from a CDN with a relaxed CSP on that page only. It can be turned off by running the API read-only in production.
- The static site needs `'unsafe-inline'` for scripts (Next.js static export) and `'wasm-unsafe-eval'` (Pyodide).
- Free hosting gives no SLA and no backups on the free plan beyond Neon's 6-hour restore window.
- Synthetic data only: the demo must not be used to store real indicators.
