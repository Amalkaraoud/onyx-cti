# Data sources and licences

The public edition republishes data, so each source is used only if its terms allow republication. The registry of sources, with the date their terms were checked, is `onyx-pipeline/onyx_pipeline/provenance.py`. Every build copies it into `data/manifest.json`, and the Methodology page shows it.

Terms below were checked on **2026-12-15**. Terms can change: re-check them before relying on this table, and update `terms_checked_on` in the registry when you do.

## Sources used in the public edition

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
| MaxMind GeoLite2 | The licence forbids redistribution of the database. The full platform can download it with the user's own free key (`scripts/download_geolite2.py`); the public edition shows no geolocation. |
| AlienVault OTX, AbuseIPDB, VirusTotal, Shodan | Require personal API keys and their terms limit republication. Usable by the full platform for the key holder only. |
| Tor-only and dark-web sources (`onyx-crawlers`) | Never run for the public edition. No contact with suspicious infrastructure. |
| Anything from the internship host company | Not used. The public edition contains only open data and synthetic examples. |

## Synthetic data

The Signal Lab scenarios (`onyx_pipeline/scenarios.py`) and every example address in the legacy dashboard and demo use **documentation addresses** reserved by RFC 5737 (`192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24`) and the `.example` domain reserved by RFC 2606. They cannot point to a real host. Each synthetic scenario carries `"synthetic": true` and the website labels it.

An earlier version of the repository used real public addresses (including a GitHub Pages address and `scanme.nmap.org`) as fake threat infrastructure. They were replaced in commit `4442c94`; see [ADR 0005](adr/0005-seed-fallback-and-documentation-addresses.md).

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

The manifest also records the schema and algorithm versions, the generation time, and the SHA-256 and size of every data file it describes. The deploy workflow's smoke test fails if the deployed manifest is older than two hours or if ATT&CK or KEV is not `ok`.

## Handling rules

- HTTPS only, and only hosts in `ALLOWED_HOSTS`. Adding a source means adding it to the registry with its terms, to the allowlist, and to the tests.
- External content is untrusted: parsed as JSON, validated field by field (types, lengths, dates, ranges), never executed, rendered as escaped text.
- Duplicates are merged before scoring: one record per CVE in KEV, one record per address in Feodo Tracker (several ports for one address are merged).
- The pipeline identifies itself with the User-Agent `onyx-cti-pipeline/0.1 (+repository URL)` and waits at least one second between requests to the same host.
