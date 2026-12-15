# ADR 0001: Host the public edition as a static site on GitHub Pages

Date: 2026-12-15. Status: accepted.

## Context

The project needs a public HTTPS demo that recruiters and reviewers can open without an account, that costs nothing, needs no payment card, and stays up without maintenance. The full platform needs Redis, PostgreSQL, Neo4j, Elasticsearch and more, which no free host runs permanently. Free container hosts sleep after inactivity (Render: after 15 minutes, about a minute to wake), and their free databases expire (Render Postgres: 30 days). Hugging Face now requires a paid plan to create Docker Spaces. Details and sources: [hosting.md](../hosting.md).

## Decision

The public edition is a static export of a Next.js site, deployed to GitHub Pages by a GitHub Actions workflow. Everything a visitor sees is either precomputed at build time or computed in the browser. There is no server-side code.

## Consequences

- Free, no card, HTTPS by default, no cold start, served from a CDN.
- No server to attack: no authentication, no database, no secrets at runtime.
- GitHub Pages cannot set HTTP headers, so the Content Security Policy is a `<meta>` tag and `frame-ancestors` cannot be enforced (see [threat model](../threat-model.md)).
- GitHub's terms say Pages is not for running an online business or SaaS. This fits a portfolio demo; a commercial version would need another host.
- Nothing dynamic can be stored. Collaborative features (accounts, saved investigations) belong to the full platform, which stays private.
