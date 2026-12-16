# Known limitations

Stated plainly so that nobody over-reads the demonstration.

## Scope

- **A demonstration, not a production CTI platform.** No connectors to commercial
  feeds, no case management, no SIEM integration. Partner tools can pull indicators
  from the read-only TAXII 2.1 collection or download STIX, MISP, Sigma and YARA
  files; nothing is pushed to them (see Interoperability below).
- **Synthetic indicators in the workspace.** The indicators stored in the API use
  documentation-reserved values (RFC 5737, RFC 3849, `.example`). Real data comes
  only from MITRE ATT&CK, CISA KEV, FIRST EPSS and the abuse.ch Feodo Tracker
  blocklist, shown with its source and retrieval date on the public pages.
- **The score is a model.** It ranks indicators by evidence, independence and age.
  The weights are documented and testable, not calibrated against ground truth.
  See [methodology](methodology.md).

## Data

- **EPSS and the Feodo Tracker blocklist are missing from the bundled snapshot.**
  They could not be reached when the snapshot was built; the pipeline records
  them as unavailable in `data/snapshot/manifest.json`. The static site's build
  fetches them again at each deploy, so the site carries them whenever the
  sources answer; the API's vulnerability table keeps the snapshot's values.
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

## Interoperability

- **Exports are checked for structure, not run in the target tools.** Sigma output
  is parsed as YAML and YARA output is checked for structure and escaping in the
  tests; neither has been run in a Sigma backend, a SIEM or a YARA engine.
- **JA3 fingerprints and CVE identifiers are not in STIX exports.** STIX 2.1
  patterning has no indicator form for them.
- **The TAXII server is read-only and minimal.** One API root and one collection;
  no versions endpoint, no write, no status resources. Error bodies outside
  TAXII-specific checks use the API's usual JSON shape.
- **No CVSS scores.** The vulnerability views use CISA KEV and FIRST EPSS; CVSS
  vectors are not collected.

## Not included

| Capability | Why |
|---|---|
| Dark-web collection (Tor crawlers) | Needs an isolated environment, legal authorisation and testing before it can be offered |
| Question answering, chat and autonomous agent | Need a large or third-party model; answers cannot be traced factor by factor |
| Named-entity recognition with a neural model | No labelled data or trained model for it |
| Pushing to TAXII, MISP or Splunk servers | The API would open connections to addresses a caller chooses |
| Graph, search and queue databases | No tested feature needs them |
