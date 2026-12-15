# Limitations

What this project does not do, or has not proved yet. Status as of 2026-12-15.

## Not yet done or verified

| Item | Status |
|---|---|
| Public site online | **Not deployed yet.** The repository owner must merge the branch, set Pages to GitHub Actions and set the repository variable `ONYX_PUBLISH_PAGES` to `true` ([deployment](deployment.md)). Until then the live-demo links in the README return 404. |
| CI on GitHub | **Not run yet.** All checks pass locally (see [testing](testing.md)); the first GitHub Actions run is the reference. |
| EPSS and Feodo Tracker in the dataset | Their hosts were unreachable from the development environment, so they could not be tested live. The code handles them and is tested with recorded fixtures; the GitHub runner is expected to reach them. If not, the pages say "unavailable". |
| Full platform end to end | Login, PostgreSQL, Neo4j, Celery, TAXII against a real client, the nginx edge: written and unit-tested in parts, never run together. |
| Exports to real MISP, OpenCTI, Splunk | Tested against local stand-in HTTP servers only. |
| YARA rules | Generated and checked as text; not compiled with `yara`. |
| Screen-reader testing | Only automated axe-core checks and keyboard tests. |

## By design

- **Scores are not probabilities.** Grade reliabilities, half-lives and weights of the public model are judgements, not learned from labelled data. No precision or recall is claimed. See [methodology](methodology.md#10-known-limits).
- **Similarity is not attribution.** Group comparisons show shared techniques only.
- **Lineages rely on declared upstreams.** An aggregator that hides its source is counted as independent.
- **The public edition knows nothing about the visitor's organisation**, so context relevance is a neutral prior.
- **No geolocation** in the public edition (GeoLite2 cannot be redistributed).

## Technical limits of the public edition

- **First use of the Signal Lab engine downloads about 12 MB** (Pyodide). About 2.4 s to start on a fast machine after download; slower on phones.
- **CSP needs `'unsafe-inline'` for scripts** because GitHub Pages cannot send headers and the statically exported Next.js runtime uses inline scripts. `frame-ancestors` cannot be set. Impact is limited: no login, no form, no state-changing action.
- **GitHub Actions are pinned to major version tags**, not to commit SHAs.
- **Data freshness is daily**, not real time.
- **GitHub Pages terms** exclude commercial SaaS use; a commercial version needs another host.

## Full platform

- **Several read routes have no authentication** (IOCs, dashboard, MITRE, actors, NLP, agent, chat, reports, engines, WebSocket). The platform listens on `127.0.0.1` by default and must not be exposed until this is fixed.
- **Token revocation is kept in memory** and lost on restart.
- **`onyx-nlp` is not tested in CI** (SciBERT and other models are too heavy). No SciBERT weights are shipped; retrieval embeddings use a different model than extraction (see `docs/ARCHITECTURE_CONFORMITY.md`).
- **`onyx-crawlers` were never run** during this work, including the Tor crawler.
- **Legacy code quality:** with each package's own Ruff configuration, 144 findings remain in older `onyx_core` modules and 321 in `onyx-api`, outside the engines and pipeline (which are clean and checked in CI). Most are style, import order and modernisation; one real bug they revealed (a missing import in the event bus) was fixed. See [audit](audit.md).
- **Legacy dashboard** contains unused components with placeholder telemetry; see [legacy-dashboard.md](legacy-dashboard.md).
- **No Wazuh connector**; MISP, TAXII (OpenCTI, Elastic) and Splunk HEC exist.
- **Behavioural convergence threshold (0.65)** in the original engine was never reached on the available data and needs recalibration.

## Licences and ownership

- The code is © Amal Karaoud, all rights reserved ([LICENSE](../LICENSE)).
- Data stays under its publishers' terms ([data sources](data-sources.md)). MITRE ATT&CK requires its notice.
- Dependencies keep their own licences (for example Next.js and React under MIT, Pyodide under MPL 2.0). Redistributing the built site includes Pyodide's files under MPL 2.0.
- MaxMind GeoLite2 may not be redistributed; it is downloaded by each user with their own key.
