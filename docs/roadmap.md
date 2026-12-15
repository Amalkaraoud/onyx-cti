# Roadmap

Ordered by risk reduction first, then value for analysts. Priorities match the [audit](audit.md).

## Next (P1)

| Item | Acceptance criterion |
|---|---|
| Authenticate every read route of the full platform | Every router except health and login depends on `get_current_user` with a role check; a test calls each route without a token and gets 401 |
| First green CI run on GitHub and first deployment | Both workflow badges green; smoke test passes against the live URL |
| Persistent token revocation | Revoked JTIs stored in Redis with their expiry; a test shows revocation survives a restart of the app object |

## Soon (P2)

| Item | Acceptance criterion |
|---|---|
| Pin GitHub Actions to commit SHAs | Every `uses:` has a 40-character SHA with the tag in a comment; Dependabot keeps them updated |
| End-to-end test of the full platform in CI | A job starts the Compose stack, logs in, creates an indicator, reads it back over TAXII |
| Calibrate source reliabilities and half-lives | Reliabilities and half-lives fitted on a labelled set (for example indicators later retracted by their source); calibration curve published |
| Learned half-lives per infrastructure type | `decay_learning_worker.py` output used by the engine when enough observations exist, with the learned value shown in the explanation |
| Clean the remaining Ruff findings in `onyx_core` and `onyx-api` | Ruff clean with each package's configuration; the CI lint step covers both packages |

## Later (P3)

| Item | Acceptance criterion |
|---|---|
| Hash-based CSP without `'unsafe-inline'` | Build step computes script hashes; Playwright CSP test still passes |
| SBOM | CycloneDX files for npm and Python attached to each CI run |
| STIX 2.1 export of a scored indicator from the public edition | Download a valid STIX bundle with the score as an `x_onyx_confidence` extension; validated with the OASIS validator |
| Sigma and YARA generation shown in the public edition with synthetic indicators | Generated rules validated with `sigma-cli` and `yara` in CI |
| Remove or rewrite unused legacy dashboard components | Unused `omega/` components deleted after the author's review; dashboard build still passes |
| Manual accessibility review | Screen reader pass (NVDA) on the Signal Lab and Vulnerabilities pages, findings fixed |
