# ADR 0003: Count corroboration by independent lineage, freshness by observation time

Date: 2026-12-15. Status: accepted.

## Context

Threat feeds republish each other. One report can appear in a dozen aggregators.
Counting each copy as a confirmation inflates confidence, and using a
republication date makes an old indicator look fresh.

## Decision

1. An observation may declare the source it copies (`upstream`). Sources are
   grouped into lineages; the latest verdict per lineage counts, and each lineage
   counts once.
2. Freshness uses the latest observation time among supporting lineages.
   Publication dates are a fallback, flagged as weaker evidence.
3. A lineage that now says benign, false positive or retracted applies a
   reliability-weighted penalty.
4. Every score carries its factors, an uncertainty band with reasons, the
   algorithm version and a digest of its inputs.

## Consequences

- Four mentions of one report score like one confirmation; a seeded indicator and
  a Signal Lab scenario show it.
- Scores are explainable factor by factor and reproducible.
- An aggregator that hides its upstream still counts as independent. This is a
  documented limitation.
