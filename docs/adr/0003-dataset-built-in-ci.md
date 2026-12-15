# ADR 0003: Build the dataset in CI and never commit it

Date: 2026-12-15. Status: accepted.

## Context

The site shows data from open feeds that change daily. Committing generated JSON would bloat the history, mix data changes with code changes, and require CI to push commits, which needs write permission and makes signed history harder.

## Decision

`onyx-web/public/data/` is ignored by Git. The deploy workflow builds the dataset at each run (on push to `main`, daily at 05:17 UTC, or on demand), with the source cache restored from the Actions cache. `--strict` fails the build if ATT&CK or KEV is unavailable; `--allow-stale` reuses the last good copy of a source that is briefly down and records a visible warning. CI never commits.

## Consequences

- The repository history contains only code and documentation, all written and signed by the author.
- Each deployment is reproducible from the code plus the source bytes, whose SHA-256 is in the manifest.
- If every source is down and the cache is empty, the deployment fails and the previous site stays online, which is the safe outcome.
- The data a visitor sees is at most about a day old under normal conditions; the smoke test checks the manifest is fresh after each deployment.
