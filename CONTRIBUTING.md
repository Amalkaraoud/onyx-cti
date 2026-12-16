# Contributing

Thank you for your interest. Issues and pull requests are welcome.

## Ground rules

- Use only data whose licence allows redistribution, and record its terms in
  `pipeline/onyx_pipeline/sources/`. Never commit indicators collected from
  private feeds, customer data or anything you do not have the right to publish.
- Example indicators must use documentation values: `192.0.2.0/24`,
  `198.51.100.0/24`, `203.0.113.0/24`, `2001:db8::/32`, `*.example`.
- A change to the scoring model needs a test that shows the behaviour, and an
  update to [docs/methodology.md](docs/methodology.md).
- No secrets in the repository, ever. CI runs Gitleaks on every push.

## Development

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e "engine[dev]" -e "pipeline[dev]" -e "api[dev]"
(cd engine && pytest) && (cd pipeline && pytest) && (cd api && pytest)

cd web && npm ci && npm run prepare-assets && npm test && npm run lint && npm run typecheck
```

Run the API tests against PostgreSQL with
`ONYX_TEST_DATABASE_URL=postgresql://user:pass@localhost:5432/onyx_test pytest`.

## Commits

Use [Conventional Commits](https://www.conventionalcommits.org/) (`feat:`,
`fix:`, `docs:`, `test:`, `ci:`, `chore:`), and sign your commits.
