# Threat model

Scope: the **public edition** (static site on GitHub Pages, built by GitHub Actions) and the **full platform** (FastAPI, workers and databases run with Docker Compose on a private machine or network). Method: assets, trust boundaries, STRIDE per component, then a mapping to [OWASP ASVS 5.0.0](https://github.com/OWASP/ASVS/tree/v5.0.0) (May 2025) at level 1, with level 2 items where they matter.

Statuses used below:

- **Verified**: an automated test or a reproducible check in this repository proves it.
- **Partial**: implemented, but only part is tested, or a known gap remains.
- **Not verified**: written but never run end to end.
- **Gap**: known missing control.
- **N/A**: does not apply to this component.

Last reviewed: 2026-12-15.

## 1. Assets

| Asset | Why it matters | Where |
|---|---|---|
| Integrity of published scores and data | Visitors and recruiters judge the project on them; a wrong "malicious" label can harm a third party | Dataset, site |
| Provenance and licence compliance | Republishing data against its terms is a legal risk | `manifest.json`, `provenance.py` |
| Repository and CI | Whoever controls them controls the site | GitHub |
| Third parties' reputation | Example addresses must never point to real hosts | Code, demo, docs |
| Full platform: analyst accounts, audit trail, collected intelligence | Confidentiality and accountability | PostgreSQL, Neo4j, Elasticsearch |
| Secrets (JWT key, service passwords, API keys) | Full compromise of the platform | `.env` (never committed) |

## 2. Trust boundaries

```mermaid
flowchart LR
    subgraph Internet
        V["Visitor browser"]
        S["Open sources<br/>(untrusted data)"]
    end
    subgraph GitHub
        R["Repository"] --> A["Actions runner"]
        A --> P["Pages CDN"]
    end
    S -- "HTTPS, allowlist" --> A
    P -- "HTTPS, static files" --> V
    subgraph Private["Private machine or network"]
        API["onyx-api"] --> DB[("Databases")]
        D["onyx-dashboard"] --> API
    end
    S -. "feeds, optional API keys" .-> API
```

The public edition and the full platform share code but no runtime, network path or data store.

## 3. STRIDE: public edition

| Threat | Example | Controls | Status |
|---|---|---|---|
| **Spoofing** | A look-alike site claims to be the demo | Canonical URL in the README; HTTPS with GitHub's certificate | Partial (no custom domain) |
| **Tampering** with data in transit from sources | Modified feed, malicious redirect | HTTPS only, host allowlist, redirect targets re-checked (`test_redirects_are_checked_against_the_allowlist`), credentials in URLs refused, 80 MiB cap, field-by-field validation, SHA-256 of raw bytes in the manifest | Verified |
| **Tampering** with a feed's content | A source publishes HTML or script in a field | Content parsed as JSON only, never executed; strings length-limited; React escapes text; no `dangerouslySetInnerHTML` on data | Verified (validation tests; ESLint) |
| **Tampering** with the deployed site | Compromised workflow or dependency | Workflows with `contents: read` by default; only the deploy job gets `pages: write` and `id-token: write`; `npm ci` and pinned versions; Dependabot; Gitleaks on full history | Partial: actions pinned to major tags, not commit SHAs |
| **Repudiation** | Who changed the scoring and when | Signed commits by the author; algorithm version and input digest in every result; engine file digests in `engines/manifest.json` | Partial (signing done locally by the author) |
| **Information disclosure** | Secrets or personal data in the site or repo | No backend, no cookie, no analytics, no form; Gitleaks (no leaks in history); no data from the internship host company; documentation addresses for examples | Verified |
| **Information disclosure** to third parties | Visitor IP sent to a CDN or font host | `connect-src 'self'`, self-hosted Pyodide, system fonts only; a Playwright test fails if the main pages make any request to another origin; `referrer: no-referrer` | Verified |
| **Denial of service** | Heavy computation in the browser | Engine runs in a Web Worker; timeline capped at 400 points; inputs bounded in the UI and in `bridge.py` | Verified (tests on bounds) |
| **Denial of service** of the build | Feed down or rate limited | Retry with backoff, last good copy with a visible warning, `--strict` keeps the previous site online if required sources fail | Verified |
| **Elevation of privilege** | Script injection | CSP `default-src 'self'`, `object-src 'none'`, `base-uri 'self'`, `form-action 'none'` | Partial: `'unsafe-inline'` for scripts (static Next.js runtime), no `frame-ancestors` (needs a header) |

## 4. STRIDE: full platform

The full platform is designed for a private network. **It must not be exposed to the internet in its current state** (see the gaps below). Compose and the Windows scripts bind the API and dashboard to `127.0.0.1`; the optional `tls` profile adds an nginx edge for deliberate exposure.

| Threat | Controls | Status |
|---|---|---|
| Spoofing a user | bcrypt password check with the same cost whether or not the user exists; no default account (bootstrap accounts only from environment variables); JWT HS256 with a 60-minute access token | Partial: unit-tested helpers; login flow not run end to end |
| Using a refresh token as an access token | Refresh tokens are refused on API routes (`test_token_types.py`) | Verified |
| Weak or default secrets in production | `security_policy.enforce()` aborts start-up in production on weak or placeholder secrets, debug mode, wildcard CORS | Verified (`test_security_policy.py`) |
| Tampering through injection | Parameterised Cypher builders (`test_graph_queries.py`); export destinations from environment only; rule generation inputs validated | Partial |
| Repudiation | JSON audit trail of logins, mutating requests, internal and TAXII calls, with secrets scrubbed; optional PostgreSQL table | Verified at unit level (`test_ratelimit_audit.py`, `test_user_store.py` on SQLite) |
| Information disclosure | CORS from configuration only; `/_internal/seed` requires admin; seed data labelled unverified and off by default | Partial |
| **Information disclosure: unauthenticated read routes** | Routes for IOCs, dashboard, MITRE, actors, NLP, agent, chat, reports, engines and the WebSocket hub have no authentication dependency | **Gap** (P1 in the [audit](audit.md)) |
| Denial of service | Sliding-window rate limit per client, stricter on `/auth`; bounded inputs on `/engines` | Verified at unit level |
| Token revocation | Revocation list kept in process memory, lost on restart | **Gap** |
| Elevation of privilege | RBAC roles (admin, analyst, viewer, api_key) on TAXII write, rules and internal routes | Partial |
| Crawlers contacting hostile infrastructure | `onyx-crawlers` (Tor) is never run in CI or for the public edition | N/A for the public edition; not reviewed |

## 5. OWASP ASVS 5.0.0 mapping (level 1, selected level 2)

| ASVS | Requirement (short) | Public edition | Full platform |
|---|---|---|---|
| V1.2.1 | Context-aware output encoding | Verified: React escaping, no raw HTML from data | Partial |
| V1.2.4 | Parameterised queries | N/A | Partial: Cypher builders tested |
| V1.3.2 | No `eval` or dynamic code from data | Verified: data is never executed; Pyodide runs only the repository's engine files | Not verified |
| V1.3.6 (L2) | SSRF protection | Verified: allowlist and redirect re-check in the pipeline | Partial: export destinations from environment only |
| V2.2.1 | Input validated against expectations | Verified: `validate.py`, Zod on every JSON file | Partial |
| V3.4.1 | HSTS | Partial: provided by GitHub Pages for `github.io`, not configurable | Partial: nginx edge (not run) |
| V3.4.3 (L2) | Content Security Policy | Partial: `<meta>` CSP, `'unsafe-inline'` scripts | Not verified |
| V3.4.5 (L2) | Referrer policy | Verified: `no-referrer` | Not verified |
| V3.4.6 (L2) | `frame-ancestors` | Gap: impossible without headers on GitHub Pages; the site has no state-changing action, so clickjacking impact is low | Not verified |
| V6.2.1 | Password length at least 8 | N/A | Partial |
| V6.3.1 | Brute-force protection | N/A | Verified at unit level: stricter rate limit on `/auth` |
| V6.4.1 | Initial passwords random | N/A | Verified: random admin password generated in development, none in production unless configured |
| V8 | Authorisation on every route | N/A (no route) | **Gap**: read routes unauthenticated |
| V9.1.2 | Token algorithm allowlist | N/A | Verified: `algorithms=["HS256"]` on decode |
| V9.2.2 (L2) | Token type checked | N/A | Verified: refresh tokens refused on API routes |
| V12.1.1 | TLS 1.2+ only | Verified by the host (GitHub Pages) | Partial: nginx edge refuses below TLS 1.3 (configuration reviewed, not run) |
| V12.2.1 | TLS for all client traffic | Verified: HTTPS only | Partial |
| V12.3.2 (L2) | TLS clients validate certificates | Verified: Python default certificate validation in `fetch.py` | Not verified |
| V13.2.4 (L2) | Allowlist of outbound resources | Verified: `ALLOWED_HOSTS` | Gap |
| V13.3.1 (L2) | Secrets management | Verified: no runtime secret | Partial: `.env` generated with random values, not a vault |
| V13.4.1 | No source control metadata deployed | Verified: only `onyx-web/out` is uploaded | N/A |
| V13.4.2 (L2) | Debug off in production | N/A | Verified: production refuses debug |
| V14.2.3 (L2) | No sensitive data to trackers | Verified: no tracker, no cross-origin request | N/A |
| V15.1.1 | Remediation time frames for vulnerable components | Partial: Dependabot weekly; time frames in [SECURITY.md](../SECURITY.md) | Partial |
| V15.1.2 (L2) | SBOM | Gap: lock files only (`package-lock.json`, pinned Python ranges) | Gap |
| V15.2.3 (L2) | Production contains only what is needed | Verified: static export, no dev server | Partial: legacy dead code in the dashboard |
| V16.3.1 (L2) | Authentication events logged | N/A | Verified at unit level |

## 6. Security changes made during the hardening

From the original project, kept and tested:

- No hardcoded account or default password. Bootstrap accounts come from `ONYX_BOOTSTRAP_ADMIN_PASSWORD[_HASH]` and `ONYX_BOOTSTRAP_ANALYST_PASSWORD[_HASH]`; in development a random admin password is generated and logged once; in production there is none unless configured.
- The login bypass under `STANDALONE_MODE=true` was removed: the same bcrypt check runs whether or not the user exists and failure always returns 401.
- CORS origins come from configuration with explicit methods and headers; `/_internal/seed` requires the admin role.
- Service credentials come from the environment; Compose refuses to start without them (`python3 scripts/gen_env.py` generates random values).
- `ONYX_DEBUG` defaults to false; a weak or missing JWT secret aborts start-up in production.
- Rate limiting (`onyx_core/ratelimit.py`) and the audit trail (`onyx_core/audit.py`), with `ONYX_RATE_LIMIT`, `ONYX_AUTH_RATE_LIMIT`, `ONYX_AUDIT_LOG`.
- Optional nginx TLS 1.3 edge (`docker compose --profile tls up`), certificates mounted, never committed.

Added in this hardening:

- Refresh tokens refused as API credentials.
- Pipeline redirects re-checked against the allowlist.
- API and dashboard bound to `127.0.0.1` in Compose and the Windows scripts.
- Event bus consumer fixed so a Redis error no longer stops it.
- Seed fallback off by default and labelled; invented dashboard values removed.
- Real third-party addresses replaced by documentation addresses.
- Gitleaks on the full history in CI.

## 7. Residual risks and next steps

| Risk | Plan |
|---|---|
| Full platform read routes unauthenticated | Add `Depends(get_current_user)` per router with role checks, update the dashboard client, test each route (P1) |
| In-memory token revocation | Store revoked JTIs in Redis with their expiry (P2) |
| Actions pinned to major tags | Pin to commit SHAs and let Dependabot update them (P2) |
| `'unsafe-inline'` scripts in the CSP | Hash-based CSP generated at build time, or a host that sends headers (P3) |
| No SBOM | Generate CycloneDX for npm and Python in CI (P3) |
