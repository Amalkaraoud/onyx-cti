# ADR 0004: Synthetic examples use only documentation-reserved values

Date: 2026-12-15. Status: accepted.

## Context

A threat-intelligence demonstration needs malicious-looking indicators. Using
real addresses or domains would present third parties as threat infrastructure,
which is wrong and could harm them. Real indicator feeds may also carry terms
that limit redistribution.

## Decision

- Every synthetic indicator uses RFC 5737 IPv4 ranges, the RFC 3849 IPv6 prefix,
  `.example` domains (RFC 2606) or hashes of labelled strings.
- Synthetic sources are named `demo-…`. Every synthetic record carries
  `synthetic: true` and is labelled in the interface.
- Real data is limited to sources whose terms allow redistribution with
  attribution (MITRE ATT&CK, CISA KEV, FIRST EPSS, abuse.ch Feodo Tracker); see
  [data sources](../data-sources.md).
- Tests in the pipeline and the API check these rules.

## Consequences

- No page presents a real third party as malicious.
- A visitor can always tell real data (with source and date) from synthetic data.
- The public workspace must not be used to store real indicators.
