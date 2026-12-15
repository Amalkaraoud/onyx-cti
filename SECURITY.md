# Security policy

## Reporting a vulnerability

Please report security issues privately through GitHub's
[private vulnerability reporting](https://github.com/Amalkaraoud/onyx-cti-community/security/advisories/new).
Do not open a public issue. You can expect a first answer within seven days.

Please do not test against the public demonstration with automated scanners or
load tests: it runs on free hosting tiers and is shared with other visitors. Run
the platform locally with `docker compose up --build` instead.

## Scope

In scope: the API (`api/`), the scoring engine (`engine/`), the dataset builder
(`pipeline/`), the web client (`web/`), the container and deployment files.

Out of scope: the third-party data itself, the hosting providers, and findings
that need physical access or a compromised maintainer account.

## What the project does to stay safe

The [threat model](docs/threat-model.md) lists the assets, trust boundaries and
controls, and how each control is tested. In short: no default credentials,
short-lived tokens kept in memory only, scrypt password hashes, audited writes,
strict CORS allowlist, rate limits, bounded request bodies, security headers,
non-root read-only containers, secret scanning and dependency audits in CI.
