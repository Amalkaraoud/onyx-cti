# Data sources and licences

ONYX CTI republishes data, so each source is used only if its terms allow redistribution. The registry of sources, with the date their terms were checked, is [`pipeline/onyx_pipeline/provenance.py`](../pipeline/onyx_pipeline/provenance.py). Every build copies it into `manifest.json`, the API serves it at `/api/meta`, and the Methodology page shows it.

Terms below were checked on **2026-12-15**. Terms can change: re-check them before relying on this table, and update `terms_checked_on` in the registry when you do.

## Sources used

| Source | Publisher | What ONYX uses | Terms | Attribution shown |
|---|---|---|---|---|
| [MITRE ATT&CK Enterprise](https://attack.mitre.org/) (STIX 2.1, from `mitre-attack/attack-stix-data`) | The MITRE Corporation | Groups, techniques, tactics, group-to-technique links | [ATT&CK Terms of Use](https://attack.mitre.org/resources/legal-and-branding/terms-of-use/): royalty-free, notice required | "© The MITRE Corporation. This work is reproduced and distributed with the permission of The MITRE Corporation." |
| [CISA Known Exploited Vulnerabilities](https://www.cisa.gov/known-exploited-vulnerabilities-catalog) (from `cisagov/kev-data`) | CISA | Every catalogue entry: CVE, vendor, product, dates, ransomware use, required action | [CC0 1.0](https://github.com/cisagov/kev-data/blob/main/LICENSE) | Source named on every page that uses it |
| [FIRST EPSS](https://www.first.org/epss/) | FIRST | Exploitation probability and percentile for KEV CVEs | Free to use; attribution requested | "See EPSS at https://www.first.org/epss" |
| [abuse.ch Feodo Tracker](https://feodotracker.abuse.ch/) | abuse.ch | Botnet command-and-control IP blocklist | [abuse.ch terms](https://abuse.ch/terms-of-use/): CC0 for Feodo Tracker | Source named on the Indicators page |

## Sources deliberately excluded

| Source | Why |
|---|---|
| abuse.ch URLhaus, ThreatFox, MalwareBazaar | Their terms restrict redistribution and some require an API key tied to a person. Live malware URLs and sample hashes are also not suitable for a public demo. |
| MaxMind GeoLite2 | The licence forbids redistribution of the database. The project shows no geolocation. |
| AlienVault OTX, AbuseIPDB, VirusTotal, Shodan | Require personal API keys and their terms limit republication. |
| Tor-only and dark-web sources | Not used. The project never contacts suspicious infrastructure. |
| Private or commercial feeds, customer or employer data | Not used. The project contains only open data and synthetic examples. |

## Synthetic data

The Signal Lab scenarios ([`pipeline/onyx_pipeline/scenarios.py`](../pipeline/onyx_pipeline/scenarios.py)) and the workspace indicators seeded by the API ([`api/onyx_api/seed.py`](../api/onyx_api/seed.py)) use only values reserved for documentation: IPv4 ranges from RFC 5737 (`192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24`), the IPv6 prefix `2001:db8::/32` from RFC 3849, the `.example` top-level domain from RFC 2606, and hashes of labelled strings. They cannot point to a real host. Their sources are fictional and named `demo-…`. Every synthetic record is flagged (`"synthetic": true`) and labelled in the interface. A test checks these rules ([ADR 0004](adr/0004-documentation-only-synthetic-data.md)).

## Snapshot used by the API

`data/snapshot/` holds a copy of the pipeline output (ATT&CK, KEV, group similarity and the synthetic lab scenarios), with its `manifest.json` (digests, retrieval times, terms). The API loads ATT&CK and KEV into PostgreSQL on its first start, and the local web image serves the whole snapshot, so neither depends on the upstream sites being reachable. EPSS and Feodo Tracker were not reachable when the bundled snapshot was built; the manifest says so, and the static site build fetches them again at each deploy. Refresh it with `python -m onyx_pipeline build --out data/snapshot` and commit the result together with the updated manifest.

## What the manifest records

For each source and each build:

| Field | Meaning |
|---|---|
| `status` | `ok`, `unavailable` or `skipped` |
| `retrieved_at` | When the bytes were downloaded (kept from the original download when a cached copy is reused) |
| `raw_sha256`, `raw_bytes` | Digest and size of the exact bytes read |
| `records`, `rejected` | Records accepted, and records that failed validation |
| `warnings` | For example "Live download failed; the last good copy (retrieved …) was used instead." |
| `source` | Name, publisher, URL, licence, terms URL, attribution, date the terms were checked |

The manifest also records the schema and algorithm versions, the generation time, and the SHA-256 and size of every data file it describes. The live build runs with `--strict`: it fails, and falls back to the committed snapshot, if ATT&CK or KEV cannot be read.

## Handling rules

- HTTPS only, and only hosts in `ALLOWED_HOSTS`. Adding a source means adding it to the registry with its terms, to the allowlist, and to the tests.
- External content is untrusted: parsed as JSON, validated field by field (types, lengths, dates, ranges), never executed, rendered as escaped text.
- Duplicates are merged before scoring: one record per CVE in KEV, one record per address in Feodo Tracker (several ports for one address are merged).
- The pipeline identifies itself with the User-Agent `onyx-cti-pipeline/1.0 (+repository URL)` and waits at least one second between requests to the same host.
