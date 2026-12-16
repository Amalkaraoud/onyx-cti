# Known limitations

Stated plainly so that nobody over-reads the demonstration.

## Scope

- **A demonstration, not a production CTI platform.** No STIX/TAXII exchange, no
  connectors to commercial feeds, no case management, no SIEM integration.
- **Synthetic indicators only on the public instance.** The indicators in the
  workspace use documentation-reserved values (RFC 5737, RFC 3849, `.example`).
  Real data is limited to MITRE ATT&CK groups and the CISA KEV catalogue.
- **The score is a model.** It ranks indicators by evidence, independence and age.
  The weights are documented and testable, not calibrated against ground truth.
  See [methodology](methodology.md).

## Data

- **EPSS and the Feodo Tracker blocklist are missing from the bundled snapshot.**
  They could not be reached when the snapshot was built; the pipeline records
  them as unavailable in `data/snapshot/manifest.json`. The Pages workflow
  fetches them again on every run, so the static site carries them whenever the
  sources answer.
- **The API snapshot is fixed at build time.** Refreshing ATT&CK and KEV in the
  API means rebuilding the snapshot and redeploying, or running
  `python -m onyx_api load-snapshot` against the database.

## API

- **Rate limits are kept in memory, per instance.** They reset when the service
  restarts and are not shared between instances. That fits a single free instance.
- **No schema migrations.** Tables are created on start-up (`create_all`). A
  change to an existing table needs a migration tool (Alembic) before real data
  is stored.
- **The indicator list scores every indicator on each request.** That is fine for
  hundreds of indicators and is not designed for millions.
- **Tokens cannot be revoked individually.** They expire after 30 minutes by
  default; disabling a user takes effect at once because the user is reloaded
  from the database on each request.
- **No password reset or self-service sign-up.** Administrators create accounts.

## Hosting

- **Cold starts.** The free API sleeps after 15 minutes and takes about a minute
  to wake. See [hosting](hosting.md).
- **Hard monthly limits** on Render and Neon suspend the demonstration rather than
  bill for it.
- **No backups beyond Neon's short restore window.** The demonstration can be
  rebuilt from the repository at any time.

## Testing

- **Browser end-to-end tests run in GitHub Actions.** They need a Playwright
  browser, which is installed by CI.
- **Accessibility is checked by automated rules (axe) and keyboard tests.**
  Automated checks catch part of WCAG 2.2; a manual audit with a screen reader
  has not been done.
