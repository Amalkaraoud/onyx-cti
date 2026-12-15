# ADR 0006: Give the public edition its own scoring model

Date: 2026-12-15. Status: accepted. Supersedes the part of ADR 0004 that built the public score on the original engines.

## Context

Algorithm 2.0.0 wrapped the original engines (`onyx_core/services/decay_engine.py` and `confidence_composite.py`) and shipped them to the browser. Those engines, their half-life tables and their source reliability table date from the end-of-studies project. Their publication rights have not been confirmed, and the reliability table rated named commercial vendors from expert estimates. The public demonstration must not depend on material whose publication is not cleared.

## Decision

1. The public edition uses a new model, `onyx_core/intel/model.py`, written for this release (algorithm 3.0.0). The lineage, contradiction, uncertainty and reproducibility rules of ADR 0004 stay.
2. Freshness is `2^(−t / half-life)` with one default half-life per indicator family, a floor of 0.25 for hashes and CVEs, and an optional caller half-life between 1 and 8760 hours. States are defined by the number of half-lives elapsed.
3. Reliability comes from the six Admiralty grades A to F. Only the sources the edition actually uses are graded; unknown sources get F and a wider band. No commercial vendor is rated.
4. The Signal Lab scenarios use fictional `demo-` sources and documentation IP ranges.
5. The website ships only `onyx_core/intel/` and a package marker written by `prepare-assets.mjs`. A Python test and a browser test fail if a file from `onyx_core/services/` is shipped or imported.

## Consequences

- Scores in the public edition differ from those of the self-hosted platform, which keeps the original engines for its API. Results carry `algorithm_version` so the two are never confused.
- The model is simpler to explain: every parameter is in one module and on the Methodology page.
- The parameters are still judgements, not calibrated values.
