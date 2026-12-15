# Testing

How to run every check locally, what CI runs, and the latest measured results. Figures below were measured on **2026-12-15** in a Linux container (Python 3.13, Node.js 22). They have **not yet been reproduced by GitHub Actions**, because the branch has not been pushed; the first CI run will be the reference.

## Commands

Python (from the repository root):

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e "./onyx-core[dev]" -e ./onyx-api -e ./onyx-analyzers -e ./onyx-connectors -e ./onyx-crawlers -e ./onyx-pipeline pytest-cov

pytest onyx-core/tests onyx-api/tests onyx-analyzers/tests onyx-connectors/tests onyx-crawlers/tests onyx-pipeline/tests \
  --cov=onyx_core --cov=onyx_api --cov=onyx_analyzers --cov=onyx_connectors --cov=onyx_crawlers --cov=onyx_pipeline --cov-branch

coverage report --fail-under=95 \
  --include="*/onyx_core/intel/*,*/onyx_core/services/decay_engine.py,*/onyx_core/services/confidence_composite.py,*/onyx_pipeline/*"

ruff check onyx-core/onyx_core/intel onyx-pipeline
mypy --strict onyx-core/onyx_core/intel
(cd onyx-pipeline && mypy onyx_pipeline)
```

Web edition:

```bash
python -m onyx_pipeline build --out onyx-web/public/data   # needs network; add --offline to reuse the cache
cd onyx-web
npm ci
npm run typecheck && npm run lint && npm run test:coverage
NEXT_PUBLIC_BASE_PATH= npm run build
npx playwright install --with-deps chromium
npx playwright test
```

Playwright can also run in the official image without installing browsers locally:

```bash
docker run --rm -v "$PWD:/w" -w /w/onyx-web mcr.microsoft.com/playwright:v1.57.0-noble npx playwright test
```

Other checks:

```bash
python3 scripts/gen_env.py && docker compose config -q && rm .env
docker run --rm -v "$PWD:/repo" zricethezav/gitleaks:v8.30.0 git /repo --redact --no-banner
docker run --rm -v "$PWD:/repo" -w /repo rhysd/actionlint:latest -no-color
```

## What CI runs

| Job | Steps |
|---|---|
| `python` (3.12 and 3.13) | Editable install of six packages; Ruff check and format on the engines, their tests and the pipeline; mypy strict on the engines and the pipeline; pytest with line and branch coverage and JUnit output; 95% gate on the critical modules; rebuild of the original Signal Lab |
| `web` | Dataset built from the live sources (`--strict --allow-stale`, cached); `npm ci`; TypeScript; ESLint; Vitest with coverage thresholds (lines 85%, branches 75%); static build; Playwright on desktop and mobile Chromium |
| `compose` | `docker compose config -q` with generated secrets |
| `secrets` | Gitleaks over the full history |

The deploy workflow runs the pipeline tests and the web unit tests again before publishing, then a smoke test against the live site.

## Latest results (2026-12-15, local)

| Check | Result |
|---|---|
| pytest, six packages | **378 passed**, 0 failed |
| Critical engines (`intel/`, decay, confidence) | **98.5% lines, 95.8% branches** |
| Pipeline | **98.6% lines, 94.8% branches** (61 tests) |
| All measured Python code | 35.0% lines, 32.0% branches. `onyx-api` is at 7.8% lines: most routes need running databases and have no unit tests. |
| Ruff, Ruff format, mypy strict (engines and pipeline) | Clean |
| TypeScript strict, ESLint (web) | Clean |
| Vitest | 56 passed; statements 87.9%, branches 76.9%, lines 89.6% |
| Playwright (Chromium desktop and mobile, axe-core WCAG 2.0/2.1/2.2 A and AA tags) | 30 passed, 8 skipped (the screenshot jobs, run on demand) |
| `next build` | OK, static export with `.nojekyll` |
| `docker compose config -q` | OK |
| actionlint | No findings |
| Gitleaks v8.30.0 | No leaks (one documented false positive in `Makefile`, listed in `.gitleaksignore`) |

## Property-based tests (Hypothesis)

| File | Properties |
|---|---|
| `onyx-core/tests/unit/test_decay_engine.py` (9) | Decay stays in [0, 1] for every indicator family, decreases with time, the hash floor holds, every value maps to a state |
| `onyx-core/tests/unit/test_confidence_composite.py` (3) | Composite in [0, 1]; a better source scores higher; a fresher indicator scores higher with the same source |
| `onyx-core/tests/unit/test_intel_model.py` (1) | Freshness of the public model stays in [0, 1], never rises with time and respects the hash floor, for any type and half-life |
| `onyx-core/tests/unit/test_intel_scoring.py` (1) | For any number of sources, copies, ages and indicator types: the score stays inside its band and inside [0, 1], copies never add independent lineages, and more elapsed time never raises the score |
| `onyx-core/tests/unit/test_intel_indicators.py` (2) | IPv4 normalisation is idempotent; domains are case-insensitive |
| `onyx-pipeline/tests/test_validate.py` (2) | Text fields are bounded and cleaned; UTC dates round-trip |

## Accessibility

Every page is checked by axe-core with the WCAG 2.2 AA tag set, on desktop and on a mobile viewport. Keyboard tests cover the skip link and reading the Signal Lab chart with the keyboard. axe-core finds only a subset of WCAG failures; no manual screen-reader test has been done yet (see [limitations](limitations.md)).

## Not covered

- `onyx-nlp` (SciBERT, heavy models): no tests run in CI.
- `onyx-crawlers` network behaviour: only page extraction is unit-tested; crawlers are never run.
- The full platform end to end (login, databases, Celery, TAXII against a real client).
- The legacy dashboard has a type check but no tests.
