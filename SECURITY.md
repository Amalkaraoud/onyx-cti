# Security policy

## Supported versions

| Component | Supported |
|---|---|
| Public edition (`onyx-web`, `onyx-pipeline`, `onyx_core.intel`) on `main` | Yes |
| Full platform (`onyx-api`, workers, `onyx-dashboard`) on `main` | Best effort; intended for private networks only |
| Older branches and tags | No |

## Reporting a vulnerability

Please use **GitHub private vulnerability reporting** (repository **Security → Report a vulnerability**) if it is enabled. Otherwise, open an issue that says only that you have a security report and how to reach you, without technical details, and the author will contact you.

Please include the affected component and commit, the steps to reproduce, and the impact you observed. Do not test against systems you do not own, and do not access other people's data.

Expected handling (best effort, single maintainer):

| Step | Target |
|---|---|
| Acknowledgement | 7 days |
| Assessment and severity | 14 days |
| Fix for critical and high issues in supported components | 30 days |
| Fix for medium and low issues | Next planned release |

These targets also apply to vulnerable third-party components reported by Dependabot.

## Scope notes

- The public edition is a static, read-only site with no account, form or backend. Findings that need a server-side component do not apply to it.
- The full platform must not be exposed to the internet in its current state: several read routes are not authenticated yet. This is a known, documented limitation ([docs/threat-model.md](docs/threat-model.md)), not a new finding.
- Example addresses use documentation ranges (RFC 5737) and `.example` domains. If you find a real third-party address presented as malicious anywhere in the repository, please report it.

## What is in place

Content Security Policy, no third-party requests, HTTPS-only source allowlist with redirect checks, field-level validation of all external data, Gitleaks on the full Git history, Dependabot, production start-up refused on unsafe configuration, rate limiting and audit trail on the API. Details and verification status: [docs/threat-model.md](docs/threat-model.md).
