# ADR 0005: Free hosting on GitHub Pages, Render and Neon

Date: 2026-12-15. Status: accepted.

## Context

The demonstration must be public over HTTPS, include a real backend and database,
and cost nothing. A private development environment (such as a Codespace) is not
a public host.

## Options considered

| Option | Why not chosen, or why chosen |
|---|---|
| GitHub Pages only | No backend or database |
| A free virtual machine | Usually needs a payment method; more to maintain and secure |
| Render free web service + Neon free PostgreSQL + Pages | No payment method; Docker deploys from the repository; managed TLS; data survives suspensions |

## Decision

- Web client on GitHub Pages, built by a workflow that is off until the
  `ONYX_PUBLISH_PAGES` variable is set.
- API on a Render free web service from `render.yaml` (Docker runtime,
  Frankfurt, deploy after CI passes).
- Database on Neon's free plan.

## Consequences

- Cold starts of about a minute after 15 idle minutes; the workspace says so and waits.
- Hard monthly limits suspend the demonstration instead of billing it.
- No preDeploy hook on Render's free plan: the schema is created at start-up.
- Facts and sources are kept, with their date, in [hosting](../hosting.md).
