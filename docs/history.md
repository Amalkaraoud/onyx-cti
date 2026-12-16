# History: from the prototype to the platform

ONYX CTI started in April 2026 as a prototype with many services. In December
2026 it was rebuilt around one rule: every feature on screen is tested, explained
and runs on free hosting. Both histories are kept in this repository
([ADR 0006](adr/0006-one-repository.md)); the prototype is at the tag
`v3-prototype`.

## What happened to each part of the prototype

| Prototype part | Now | Why |
|---|---|---|
| Scoring, decay and confidence (`onyx-core`) | `engine/` (algorithm 3.0.0): freshness half-lives per kind, Admiralty source grades, lineage-aware corroboration, analyst override, explanation of every factor | One standard-library engine, shared by the API and the browser |
| Behavioural convergence | `engine/onyx_engine/convergence.py`, group similarity in the API and the actor pages | Kept, with the "similarity is not attribution" caveat |
| OSINT collection and ETL (`onyx-pipeline`, enrichment) | `pipeline/`: ATT&CK, CISA KEV, FIRST EPSS and open feeds, normalised, validated, deduplicated, with retrieval dates and last good copies | Authorised sources only |
| Web client (`onyx-web`, `onyx-dashboard`) | `web/`: dashboard, indicators, vulnerabilities, ATT&CK matrix, actors, Signal Lab, workspace | One static client; the old Next.js 14 dashboard is retired |
| Accounts and roles (`accounts`, `user_store`) | API sign-in with short-lived tokens, admin and analyst roles, audit log | No default credentials; no public sign-up |
| YARA and Sigma generation (`onyx-analyzers`) | `api/onyx_api/interop/rules.py` and `/api/export/rules.*` | Ported with its tests; documentation address ranges now produce rules |
| STIX 2.1 and MISP export (`onyx-connectors`) | `api/onyx_api/interop/stix.py` and `/api/export/indicators.*` | Ported with its tests; ids stay deterministic |
| TAXII router | Read-only TAXII 2.1 server at `/taxii2/` | Partner tools pull; the API opens no outbound connection |
| TAXII, MISP and Splunk push senders | Retired | They would let the API connect to any address a caller gives |
| Dark-web crawlers (`onyx-crawlers`, Tor) | Retired | Never run in a test environment; not an authorised source for a public demo |
| Entity extraction with SciBERT (`onyx-nlp`), RAG question answering, chat and agent | Retired | Need large models or a third-party AI key; their output cannot be explained factor by factor like the engine's |
| MongoDB, Elasticsearch, Neo4j, Redis, Celery, WebSocket hub | One PostgreSQL database | Free hosting runs one database; none of them had a tested feature that needed it |
| IP geolocation | Retired | The database file's licence does not clearly allow redistribution |
| Report generation | Exports (STIX, MISP, Sigma, YARA) | Formats that other tools read |
| Windows batch launchers, Codespace and Tor infrastructure | `Start-ONYX.ps1` and Docker Compose | One command on Windows, Linux or macOS |

Code of the retired parts stays readable at `v3-prototype`. Bringing one back
means meeting the same bar: a test, an explanation on screen and a place on free
hosting.
