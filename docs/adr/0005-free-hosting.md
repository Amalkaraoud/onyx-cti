# ADR 0005: Free hosting on Render and Neon

Date: 2026-12-15, revised 2026-12-16. Status: accepted.

## Context

The demonstration must be public over HTTPS, include a real backend and database,
and cost nothing. A private development environment (such as a Codespace) is not
a public host.

## Options considered

| Option | Why not chosen, or why chosen |
|---|---|
| GitHub Pages only | No backend or database |
| A free virtual machine | Usually needs a payment method; more to maintain and secure |
| Render free web service + Neon free PostgreSQL + Pages | Pages needs a public repository on GitHub Free; this one stays private (ADR 0006) |
| Render free web service + Render static site + Neon free PostgreSQL | No payment method; deploys from a private repository; managed TLS; data survives suspensions |

## Decision

- Web client on a Render static site (`onyx-cti-web` in `render.yaml`). The
  GitHub Pages workflow stays off until the repository can be public.
- API on a Render free web service from `render.yaml` (Docker runtime,
  Frankfurt, deploy after CI passes).
- Database on Neon's free plan.

## Consequences

- Cold starts of about a minute after 15 idle minutes; the workspace says so and waits.
- Hard monthly limits suspend the demonstration instead of billing it.
- No preDeploy hook on Render's free plan: the schema is created at start-up.
- An uptime workflow checks both services every six hours.
- Facts and sources are kept, with their date, in [hosting](../hosting.md).
