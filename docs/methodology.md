# Scoring methodology

This document describes algorithm version **2.0.0** of `onyx_core.intel.scoring`. The same text, in shorter form, is on the website's Methodology page. Every constant below is read from the code; if they ever differ, the code is right and this page is a bug.

The score is a **decision aid, not a calibrated probability**. A 0.70 does not mean "70% chance of being malicious". It means the evidence is recent, comes from reliable and independent sources, and nothing contradicts it.

## 1. Inputs

An indicator (IPv4/IPv6 address, domain, URL, file hash, e-mail, or host artefact) is scored from a list of **observations**. Each observation has:

| Field | Meaning |
|---|---|
| `source` | Who reports it, for example `abuse_ch_feodo` |
| `upstream` | If the source republishes another one, the original source. Optional. |
| `verdict` | `malicious` (supports), or `benign`, `false_positive`, `retracted` (contradicts) |
| `first_seen`, `last_seen` | When the source says it **observed** the indicator |
| `published` | When the source **published** the record |

Plus an optional decay profile (`host_type` for addresses, `tld` and `registrar_tier` for domains, and so on), a context relevance in [0, 1], an optional analyst decision (0 to 100, with an author), and an evaluation time.

## 2. Formula

```
composite = clamp( Σ effective_weight[k] × component[k] , 0, 1 ) × contradiction_multiplier
```

If no lineage still supports the indicator, `composite = 0`.

| Component | Default weight | How it is computed |
|---|---|---|
| Source reliability | 0.30 | Reliability of the **best original source** among supporting lineages (table below) |
| Corroboration | 0.20 | `1 − exp(−0.5 × n)`, where `n` is the number of **independent supporting lineages** |
| Freshness | 0.25 | Decay since the reference time (section 4) |
| Context | 0.15 | Supplied by the caller; neutral prior **0.4** when nothing is known about the organisation |
| Analyst | 0.10 | Analyst decision / 100 |

When there is no analyst decision, its weight is spread over the four other components in proportion to their weights, so the effective weights still sum to 1 and each displayed contribution is exact. Earlier versions filled the empty analyst slot with the average of source and freshness, so those two counted twice and the displayed weights did not match the applied ones; commit `2afaeb9` fixed it.

Corroboration examples: 1 lineage → 0.39, 2 → 0.63, 3 → 0.78, 5 → 0.92.

## 3. Sources, lineages and copies

A **lineage** is a source plus everything that republishes it. An observation with `upstream: blocklist_de` belongs to the `blocklist_de` lineage. Only the **latest verdict per lineage** counts, and each lineage counts once in corroboration. Four aggregators republishing one report add nothing; the result lists them under `copies_ignored`.

Source reliability (extract; full table in `onyx-core/onyx_core/services/confidence_composite.py`):

| Source | Reliability | | Source | Reliability |
|---|---|---|---|---|
| `mitre_attack` | 1.00 | | `circl_misp` | 0.78 |
| `cisa_advisory` | 0.95 | | `otx_alienvault` | 0.72 |
| `microsoft_mstic` | 0.89 | | `emerging_threats` | 0.60 |
| `abuse_ch_feodo` | 0.82 | | `firehol` | 0.52 |
| `spamhaus` | 0.80 | | `blocklist_de` | 0.50 |
| `abuse_ch_urlhaus` | 0.80 | | `unverified_community` | 0.20 |
| | | | `unknown` (not in the table) | 0.15 |

These values are expert estimates inherited from the original platform, inspired by the Admiralty scale. They are not measured accuracy rates. An unknown source triggers an uncertainty reason.

## 4. Freshness

Freshness uses **observation time**: the most recent `first_seen`/`last_seen` among supporting lineages. A feed that merely republishes an old indicator does not make it fresh again.

If no source gives an observation time, the earliest publication date per lineage is used, then the latest of those, and the result says "freshness uses the original publication date" (weaker evidence, wider band). With no date at all, freshness is 0. A timestamp in the future (clock skew) is treated as zero elapsed time and flagged.

Decay is exponential: `decay(t) = exp(−ln 2 × t / half_life)`, so the value is exactly 0.5 at the half-life.

| Indicator | Half-life |
|---|---|
| IP, public cloud (`cloud_legitimate`) | 6 h |
| IP, shared hosting | 18 h |
| IP, residential proxy | 24 h |
| IP, default or VPN | 36 h |
| IP, Tor exit | 48 h |
| IP, bulletproof hosting | 72 h |
| IP, dedicated criminal | 96 h |
| Domain | 3 days (`.tk`) to 45 days (`.org`), times a registrar modifier |
| File hash | 1 to 2 years, never below 0.30 (forensic value) |
| E-mail | 14 to 180 days depending on role |
| Host artefacts (mutex, registry key, pipe, user agent) | 45 to 90 days |

States: **valid** above 0.80, **degrading** above 0.50, **stale** above 0.15, **obsolete** otherwise. An indicator with no supporting lineage is **contested**.

## 5. Contradictions

A lineage whose latest verdict is `benign`, `false_positive` or `retracted` stops supporting the indicator and applies a multiplier:

```
ratio      = Σ reliability(contradicting lineages) / Σ reliability(all lineages)
multiplier = 1 − 0.60 × ratio
```

A reliable vendor saying "false positive" about an address reported by one weak feed therefore cuts the score sharply; one weak voice against several strong ones barely moves it.

## 6. Uncertainty band

Each score carries a heuristic band, **not a statistical confidence interval**. The half-width starts at 0.05 and grows with:

| Reason | Added |
|---|---|
| Only one independent source | +0.10 |
| Freshness from publication date / no date | +0.08 / +0.15 |
| Best source unknown | +0.05 |
| Contradictions | +0.15 × ratio |

It is capped at 0.35, and an analyst decision narrows it by 0.05 (minimum 0.03). Each addition appears as a sentence in `uncertainty_reasons`.

Confidence levels in the summary: **high** from 0.70, **moderate** from 0.45, **low** below.

## 7. Reproducibility

Every result includes `algorithm_version` and `inputs_digest`, a SHA-256 of the canonical JSON of the exact inputs (type, evaluation time, profile, context, analyst score, weights, sorted observations). The same inputs always give the same score and digest; `test_reproducible_digest` checks it.

## 8. Score history

`history.score_timeline` replays the observations in arrival order and re-scores at each event and at regular steps (at most 400 points). Each point says why the score changed: a new independent source, a copy that changed nothing, a contradiction, or plain ageing.

## 9. Group similarity

`convergence.py` compares MITRE ATT&CK groups by their techniques with a **weighted Jaccard** index. Each technique is weighted by its inverse document frequency across the compared groups (`ln((n+1)/(df+1)) + 1`), so techniques almost every group uses count less than rare ones. Comparison can be done at technique or parent-technique level. Profiles with fewer than 10 techniques get a coverage warning.

Similarity is **never attribution**. Shared techniques can come from shared tooling, imitation of public tradecraft, or uneven documentation. Every result carries that caveat.

## 10. Known limits

- Source reliabilities and half-lives are expert priors, not learned from labelled data. `decay_learning_worker.py` in the full platform lays groundwork for learned half-lives but is not used by the public edition.
- The score is not calibrated against ground truth; no precision or recall is claimed.
- Lineages depend on declared upstreams. An aggregator that does not say where it copied from is counted as independent.
- Context relevance is a neutral prior in the public edition, because the site knows nothing about the visitor's organisation.
