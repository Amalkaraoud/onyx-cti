# ADR 0005: Turn off silent seed data and use documentation addresses for examples

Date: 2026-12-15. Status: accepted.

## Context

The original platform fell back to a bundled cache of sample indicators when live feeds failed, without telling the user, and several dashboard components showed invented counters and values. Some sample "malicious" addresses were real public addresses belonging to third parties, including a GitHub Pages address and `scanme.nmap.org`. Showing them as threat infrastructure is wrong and could harm their owners.

## Decision

- The seed fallback is off by default (`ONYX_SEED_FALLBACK=false`). When enabled, every seeded record is marked as unverified sample data.
- Invented values in the legacy dashboard are removed or labelled; see [legacy-dashboard.md](../legacy-dashboard.md).
- Every example address uses the documentation ranges of RFC 5737 (`192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24`) and every example domain uses `.example` (RFC 2606). The mapping was applied consistently across the repository in commit `4442c94`. An address quoted in a SUNBURST fact sheet in `LaboratoireIA.tsx`, whose attribution could not be checked against the original advisory, was replaced too. Well-known public resolvers (8.8.8.8, 1.1.1.1, 9.9.9.9) used as benign examples and the test value 1.2.3.4 were left as they are.

## Consequences

- No public page or sample presents a real third-party address as malicious.
- A visitor can always tell real data (with its source and date) from synthetic data (labelled).
- The old values remain in Git history, which is not rewritten because published history must be preserved.
