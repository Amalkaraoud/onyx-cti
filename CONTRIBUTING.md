# Contributing

ONYX CTI is © Amal Karaoud, all rights reserved ([LICENSE](LICENSE)). Issues and suggestions are welcome. Code contributions need the author's prior written agreement, because the licence does not grant reuse or modification rights by default.

## Ground rules

- **Defensive use only.** No offensive tooling, no live malware, no contact with suspicious infrastructure from tests or CI.
- **Data must be republishable.** A new public source needs its terms checked and recorded in `onyx-pipeline/onyx_pipeline/provenance.py` (with the date), its host added to `ALLOWED_HOSTS`, and tests with a recorded fixture. See [docs/data-sources.md](docs/data-sources.md).
- **Examples use documentation values.** IPv4 from `192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24`; domains under `.example`. Never a real address presented as malicious.
- **No secrets** in code, tests, fixtures, screenshots or issues. Generate local secrets with `python3 scripts/gen_env.py`; `.env` is ignored.
- **Every displayed number is real, empty or labelled.** No placeholder counters.

## Development setup

See [docs/testing.md](docs/testing.md) for the full list of commands. In short:

```bash
pip install -e "./onyx-core[dev]" -e ./onyx-pipeline -e ./onyx-api -e ./onyx-analyzers -e ./onyx-connectors -e ./onyx-crawlers pytest-cov
pytest onyx-core/tests onyx-pipeline/tests onyx-api/tests
cd onyx-web && npm ci && npm run typecheck && npm run lint && npm test
```

## Changing the scoring engine

- Keep `onyx_core/intel/` on the **standard library only** and away from `onyx_core.services`: the website runs it in Pyodide, and the public model must stay independent of the original engines (`test_intel_browser_imports.py` enforces both).
- Any change to a formula, constant or weight changes results: bump `ALGORITHM_VERSION` in `scoring.py`, keep parameters in `intel/model.py`, update [docs/methodology.md](docs/methodology.md) and `onyx-web/lib/methodology.ts` (a Pyodide test compares them), and add a test that shows the new behaviour.
- Keep coverage of the critical modules at 95% lines or more (CI enforces it).

## Commits and pull requests

- Branch from `main`; one topic per pull request.
- Conventional commit subjects (`feat:`, `fix:`, `docs:`, `test:`, `ci:`, `refactor:`, `style:`), written in English, explaining why in the body.
- Commits on `main` are SSH-signed by the author.
- CI must be green: tests, coverage gate, Ruff, mypy, TypeScript, ESLint, Playwright, Gitleaks.
- Update `CHANGELOG.md` under "Unreleased".

## Style

- Python 3.12+, Ruff (line length 120 in the pipeline, 100 in `onyx-core`), mypy `--strict` for the engines and the pipeline.
- TypeScript strict, ESLint with the Next.js configuration.
- Interface: white background, black text; colour only for charts, shapes and states, never as the only cue; every page must pass the axe-core WCAG 2.2 AA checks.
