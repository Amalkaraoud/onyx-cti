# Scoring methodology

This document describes algorithm version **3.0.0** of `onyx_core.intel.scoring`, the public ONYX scoring model. Every parameter lives in `onyx-core/onyx_core/intel/model.py`. The same text, in shorter form, is on the website's Methodology page, and a test compares that page's constants with the Python module. If they ever differ, the code is right and this page is a bug.

The public edition (website, dataset builder and in-browser engine) uses only `onyx_core/intel/`. It does not import the original platform engines in `onyx_core/services/` (`decay_engine.py`, `confidence_composite.py`), which the self-hosted platform keeps for its own API. A test fails if a file shipped to the browser imports `onyx_core.services`. See [ADR 0006](adr/0006-independent-public-scoring-model.md).

The score is a **decision aid, not a calibrated probability**. A 0.70 does not mean "70% chance of being malicious". It means the evidence is recent, comes from reliable and independent sources, and nothing contradicts it.

## 1. Inputs

An indicator is scored from a list of **observations**. Supported types: `ipv4`, `ipv6`, `url`, `domain`, `email`, `ja3`, `sha256`, `sha1`, `md5`, `cve`. Each observation has:

| Field | Meaning |
|---|---|
| `source` | Who reports it, for example `abuse_ch_feodo` |
| `grade` | Optional Admiralty grade `A` to `F` stated for this source; otherwise the registry grade, otherwise `F` |
| `upstream` | If the source republishes another one, the original source. Optional. |
| `verdict` | `malicious` (supports), or `benign`, `false_positive`, `retracted` (contradicts) |
| `first_seen`, `last_seen` | When the source says it **observed** the indicator |
| `published` | When the source **published** the record |

Plus an optional half-life in hours (between 1 and 8760) that replaces the default for the type, a context relevance in [0, 1], an optional analyst decision (0 to 100, with an author), and an evaluation time.

## 2. Formula

```
composite = clamp( Σ effective_weight[k] × component[k] , 0, 1 ) × contradiction_multiplier
```

If no lineage still supports the indicator, `composite = 0`.

| Component | Default weight | How it is computed |
|---|---|---|
| Source reliability | 0.30 | Reliability of the grade of the **best original source** among supporting lineages (section 3) |
| Corroboration | 0.25 | `1 − 0.5^n`, where `n` is the number of **independent supporting lineages** |
| Freshness | 0.25 | `2^(−t / half-life)` since the reference time (section 4) |
| Context | 0.10 | Supplied by the caller; neutral prior **0.50** when nothing is known about the organisation |
| Analyst | 0.10 | Analyst decision / 100 |

Weights must be finite, non-negative and sum to 1, and the analyst weight must stay below 1. When there is no analyst decision, its weight is spread over the four other components in proportion to their weights, so the effective weights still sum to 1 and each displayed contribution is exact.

Independent corroboration weighs as much as freshness because counting lineages, not mentions, is the point of the model. Context weighs less because the public edition knows nothing about the visitor's organisation.

Corroboration examples: 1 lineage → 0.50, 2 → 0.75, 3 → 0.875, 5 → 0.97. Each new independent source closes half of the remaining gap.

## 3. Sources, grades, lineages and copies

A **lineage** is a source plus everything that republishes it. An observation with `upstream: demo-community-list` belongs to the `demo-community-list` lineage. Only the **latest verdict per lineage** counts, and each lineage counts once in corroboration. Four aggregators republishing one report add nothing; the result lists them under `copies_ignored`.

Reliability comes from the six source grades of the Admiralty (NATO) system, which analysts already use. ONYX does not rate commercial vendors.

| Grade | Meaning | Reliability |
|---|---|---|
| A | Completely reliable: the authoritative publisher of the data | 0.90 |
| B | Usually reliable: an established, curated feed | 0.75 |
| C | Fairly reliable | 0.60 |
| D | Not usually reliable | 0.45 |
| E | Unreliable, for example an aggregator that republishes others | 0.30 |
| F | Reliability cannot be judged | 0.20 |

Graded sources in this edition:

| Source | Grade | Why |
|---|---|---|
| `mitre_attack` | A | Publisher of the ATT&CK knowledge base |
| `cisa_kev` | A | Publisher of the Known Exploited Vulnerabilities catalogue |
| `abuse_ch_feodo` | B | Established, curated botnet C2 list |
| `demo-national-cert`, `demo-sector-isac`, `demo-sandbox-lab`, `demo-honeypot-net`, `demo-vendor-review`, `demo-community-list`, `demo-aggregator-1` to `4` | A to E | **Fictional** sources used only in the synthetic Signal Lab scenarios |

Any other source gets grade **F**, and the band widens with the reason "The reliability of source '…' cannot be judged (grade F)." A caller can state another grade on each observation; the stated grade is part of the input digest.

## 4. Freshness

Freshness uses **observation time**: the most recent `first_seen`/`last_seen` among supporting lineages. A feed that merely republishes an old indicator does not make it fresh again.

If no source gives an observation time, the earliest publication date per lineage is used, then the latest of those, and the result says "freshness uses the original publication date" (weaker evidence, wider band). With no date at all, freshness is 0. A timestamp in the future (clock skew) is treated as zero elapsed time and flagged.

Decay halves at every half-life: `freshness(t) = 2^(−t / half_life)`.

| Indicator type | Default half-life |
|---|---|
| `ipv4`, `ipv6`, `url` | 72 hours |
| `domain` | 14 days |
| `email` | 30 days |
| `ja3` | 90 days |
| `sha256`, `sha1`, `md5`, `cve` | 365 days, never below **0.25** (a hash keeps identifying its file) |

A caller may set any half-life between 1 hour and 8760 hours (one year).

States depend on how many half-lives have passed, so they mean the same thing for every type:

| State | Half-lives elapsed | Freshness |
|---|---|---|
| **valid** | under 0.5 | above 2^−0.5 ≈ 0.707 |
| **degrading** | 0.5 to 1.5 | above 2^−1.5 ≈ 0.354 |
| **stale** | 1.5 to 4 | above 2^−4 = 0.0625 |
| **obsolete** | 4 or more | 0.0625 or less |

An indicator with no supporting lineage is **contested**.

## 5. Contradictions

A lineage whose latest verdict is `benign`, `false_positive` or `retracted` stops supporting the indicator and applies a multiplier:

```
ratio      = Σ reliability(contradicting lineages) / Σ reliability(all lineages)
multiplier = 1 − 0.60 × ratio
```

A reliable source saying "false positive" about an address reported by one weak feed therefore cuts the score sharply; one weak voice against several strong ones barely moves it.

## 6. Uncertainty band

Each score carries a heuristic band, **not a statistical confidence interval**. The half-width starts at 0.05 and grows with:

| Reason | Added |
|---|---|
| Only one independent source | +0.10 |
| Freshness from publication date / no date | +0.08 / +0.15 |
| Best source of grade F | +0.05 |
| Contradictions | +0.15 × ratio |

It is capped at 0.35, and an analyst decision narrows it by 0.05 (minimum 0.03). Each addition appears as a sentence in `uncertainty_reasons`.

Confidence levels in the summary: **high** from 0.70, **moderate** from 0.45, **low** below.

## 7. Reproducibility

Every result includes `algorithm_version` and `inputs_digest`, a SHA-256 of the canonical JSON of the exact inputs (type, evaluation time, half-life, context, analyst score, weights, sorted observations with their grades). The same inputs always give the same score and digest; `test_reproducible_digest` checks it.

## 8. Score history

`history.score_timeline` replays the observations in arrival order and re-scores at each event and at regular steps (at most 400 points). Each point says why the score changed: a new independent source, a copy that changed nothing, a contradiction, or plain ageing.

## 9. Group similarity

`convergence.py` compares MITRE ATT&CK groups by their techniques with a **weighted Jaccard** index. Each technique is weighted by its inverse document frequency across the compared groups (`ln((n+1)/(df+1)) + 1`), so techniques almost every group uses count less than rare ones. Comparison can be done at technique or parent-technique level. Profiles with fewer than 10 techniques get a coverage warning.

Similarity is **never attribution**. Shared techniques can come from shared tooling, imitation of public tradecraft, or uneven documentation. Every result carries that caveat.

## 10. Known limits

- Grade reliabilities, half-lives and weights are judgements, not learned from labelled data. They are parameters to calibrate.
- A grade describes a source in general, not each report it makes.
- The score is not calibrated against ground truth; no precision or recall is claimed.
- Lineages depend on declared upstreams. An aggregator that does not say where it copied from is counted as independent.
- Context relevance is a neutral prior in the public edition, because the site knows nothing about the visitor's organisation.
