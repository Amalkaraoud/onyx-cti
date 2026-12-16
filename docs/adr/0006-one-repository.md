# ADR 0006: One repository that keeps the prototype's history

Date: 2026-12-16. Status: accepted. Replaces the first version of this ADR
(2026-12-15, "an independent repository with a clean history").

## Context

ONYX CTI was rebuilt in December 2026 from a prototype developed in the same
repository since April 2026. The rebuild was first prepared as a separate
repository so that it could be published with a clean history. Keeping two
repositories splits the project's story, its issues and its address.

The prototype's history holds two files that were later removed from the tree
and must not be republished: an internal architecture document that was not
written for publication, and a third-party geolocation database whose licence
does not clearly allow redistribution.

## Options considered

| Option | Why not chosen, or why chosen |
|---|---|
| Keep two repositories | Two addresses and two histories for one project |
| Rewrite the history to remove the two files, then publish | Changes every commit id and every signature since April 2026; refused |
| One repository, merge commit joining both histories, repository kept private | Keeps every commit and signature; the demo can still be public |

## Decision

- `CTI-Platform-` is the only repository. A signed merge commit joins the
  prototype's history (first parent) and the rebuilt platform's history (second
  parent). Where both define the same thing, the rebuilt platform wins;
  [history](../history.md) lists what was kept, ported or retired, and why.
- The prototype stays reachable at the signed tag `v3-prototype`.
- Every new commit is signed by the author. No history is rewritten and nothing
  is force-pushed.
- The repository stays private. The public demonstration is deployed from it
  (Render and Neon, see [deployment](../deployment.md)).
- The code is released under the Apache License 2.0. Third-party data keeps its
  own terms, listed in `NOTICE` and [data sources](../data-sources.md).

## Consequences

- Visitors to the deployed demo see the current version; the source stays private
  until its history is cleared for publication.
- Making the repository public would republish the two files above. That needs
  either the owners' written permission or a history rewrite, which is a separate
  decision with its own backup and signing plan.
- GitHub Pages is not available for a private repository on GitHub Free, so the
  web client is a Render static site.
