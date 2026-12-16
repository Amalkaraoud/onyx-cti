# ADR 0001: A static web client and a separate API

Date: 2026-12-15. Status: accepted.

## Context

The demonstration has to show both a public, always-available view of open
threat data and an authenticated analyst workflow with a database. It must run
on free hosting with no payment method.

## Decision

- The public views are a Next.js static export served by a static host (a Render static site; GitHub Pages works too). They read a
  JSON dataset built in CI and work without the API.
- The analyst workspace talks to a FastAPI service with PostgreSQL. The service is
  stateless; all state is in the database.
- The client knows the API address at build time (`NEXT_PUBLIC_API_URL`), which
  also goes into the page's Content Security Policy (`connect-src`).

## Consequences

- The public site stays up when the free API sleeps or is suspended.
- Two deployments to keep in step: the API version is shown in the workspace.
- Cross-origin requests need a CORS allowlist; tokens travel in an
  `Authorization` header, never in cookies, so there is no CSRF surface.
