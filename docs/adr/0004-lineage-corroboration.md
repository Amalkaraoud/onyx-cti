# ADR 0004: Count corroboration by independent lineage, freshness by observation time

Date: 2026-12-15. Status: accepted; the choice to build on the original engines is superseded by [ADR 0006](0006-independent-public-scoring-model.md).

## Context

The original confidence engine counted every source that listed an indicator as a confirmation, and computed freshness from whatever date it was given. Aggregators republish each other: one abuse.ch report can appear in a dozen feeds. Counting each copy inflated corroboration, and a republication date made an old indicator look fresh.

## Decision

Version 2 of the scoring (`onyx_core.intel.scoring`, algorithm 2.0.0) keeps the original formulas and adds evidence handling around them:

1. Observations declare an optional `upstream`. Sources are grouped into lineages, the latest verdict per lineage counts, and each lineage counts once.
2. Freshness uses the latest observation time among supporting lineages. Publication dates are only a fallback, flagged as weaker evidence.
3. A lineage that now says benign, false positive or retracted applies a reliability-weighted penalty of up to 60%.
4. Each score carries a heuristic uncertainty band, its reasons, the algorithm version and an input digest.

## Consequences

- Five mentions of one report score like one confirmation; the Signal Lab shows it.
- Scores are explainable factor by factor, and reproducible.
- An aggregator that hides its upstream still counts as independent. The limitation is documented.
- The original engines and their tests are unchanged apart from two bug fixes (decay kept within [0, 1]; source and freshness no longer counted twice when there is no analyst decision).
