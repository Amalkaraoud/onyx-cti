# Licensing

ONYX CTI is released under the [Apache License 2.0](../LICENSE).
This page records what else the repository and its deployments contain, under
which terms, and how the build keeps that true. The audit below was run on
2026-12-16 against `web/package-lock.json` and `api/requirements.lock`.

## Repository content

| Content | Origin | Terms |
| --- | --- | --- |
| Code, tests, documentation | Amal Karaoud and Mahdi Ghozzi (final-year project), later rework by Amal Karaoud | Apache-2.0 |
| `docs/images/irs-technology.png` | I. R. S. Technology | Company trademark, not licensed by this repository |
| `data/snapshot/attack.json` | MITRE ATT&CK Enterprise | ATT&CK terms of use, notice required |
| `data/snapshot/cves.json` | CISA KEV, FIRST EPSS when available | CC0 1.0; EPSS attribution requested |
| Indicators built by the pipeline | abuse.ch Feodo Tracker when available | CC0 |
| `data/snapshot/scenarios.json`, `api/onyx_api/seed.py` | Synthetic, written for this repository | Apache-2.0; documentation-reserved values only (RFC 5737, RFC 3849, RFC 2606) |

The notices are in [NOTICE](../NOTICE), on every page footer and in
[data sources](data-sources.md).

## What the web site ships

The static export contains the client runtime of the production npm
dependencies and the Pyodide runtime. At build time,
`web/scripts/third-party-notices.mjs` reads the lockfile, refuses any shipped
package whose licence is outside the allow-list, and writes
`THIRD-PARTY-NOTICES.txt` at the root of the site, linked from the footer.

| Package | Licence | Note |
| --- | --- | --- |
| next, react, react-dom, scheduler, styled-jsx, zod and their dependencies | MIT, ISC, Apache-2.0, BSD-3-Clause, 0BSD | Licence texts copied into the notice file |
| caniuse-lite | CC-BY-4.0 | Browser-support data used by the build; attributed in the notice file |
| pyodide 0.29.5 | MPL-2.0 | Shipped unmodified. MPL-2.0 is file-level copyleft: the notice says where the source is. The npm package has no licence file, so the notice carries the reference |
| CPython in Pyodide | PSF License 2 | Named in the notice file |

Not shipped: optional platform binaries such as `sharp` and `@img/sharp-libvips-*`
(LGPL-3.0-or-later; unused because images are not optimised in a static export)
and every development tool (Playwright, axe-core under MPL-2.0, lightningcss
under MPL-2.0, vitest, eslint).

## What the API runs

`scripts/check_python_licenses.py` checks every package pinned in
`api/requirements.lock` against the allow-list.

| Package | Licence | Note |
| --- | --- | --- |
| fastapi, pydantic, sqlalchemy, pyjwt, anyio and others | MIT, BSD-3-Clause, Apache-2.0, PSF-2.0 | Permissive |
| psycopg, psycopg-binary 3.3.10 | LGPL-3.0 | Used unmodified as a separately installed library, which the LGPL allows in an Apache-2.0 project. The binary wheel also bundles libpq (PostgreSQL License). If you publish a container image, keep its licence files, which the wheel installs |

The API image is built by the host from this repository; no image is published.

## Checks in CI

The `security` job runs both gates, next to gitleaks, pip-audit and npm audit.
`web/tests/unit/licences.test.ts` checks that the gate refuses a copyleft
production package and ignores development and optional ones.

## Limits

Licence fields come from package metadata, which can be wrong or incomplete.
This is an engineering check, not legal advice.
