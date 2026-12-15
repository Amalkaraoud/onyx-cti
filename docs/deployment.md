# Deployment and operations

## Public edition (GitHub Pages)

### One-time setup (repository owner)

Publication is switched off by default: until the owner turns it on, a push to `main` builds and tests the site but uploads and publishes nothing, and the daily run is skipped.

1. In **Settings → Pages**, set **Source** to **GitHub Actions**.
2. In **Settings → Secrets and variables → Actions → Variables**, add the repository variable `ONYX_PUBLISH_PAGES` with the value `true`.
3. Run **Actions → deploy-pages → Run workflow** on `main` (or merge into `main`).
4. The site is published at <https://amalkaraoud.github.io/CTI-Platform-/>.

With the GitHub CLI, steps 1 to 3 are:

```
gh api -X POST repos/Amalkaraoud/CTI-Platform-/pages -f build_type=workflow
gh variable set ONYX_PUBLISH_PAGES --body true --repo Amalkaraoud/CTI-Platform-
gh workflow run deploy-pages --ref main --repo Amalkaraoud/CTI-Platform-
```

To stop publishing, delete the variable or set it to anything other than `true`; the site already published stays online until Pages is disabled.

No secret, token or paid service is needed. The workflow uses the built-in `GITHUB_TOKEN` with `pages: write` and `id-token: write` on the deploy job only.

### How deployments happen

| Trigger | When |
|---|---|
| Push to `main` | Every merge (publishes only when `ONYX_PUBLISH_PAGES` is `true`) |
| Schedule | Every day at 05:17 UTC (fresh data), only when `ONYX_PUBLISH_PAGES` is `true` |
| Manual | **Actions → deploy-pages → Run workflow** |

The workflow:

1. runs the pipeline tests;
2. restores the source cache, then builds the dataset with `--strict --allow-stale` (fails if ATT&CK or KEV cannot be obtained at all, reuses the last good copy of a source that is briefly down and shows a warning);
3. installs the web dependencies with `npm ci`, runs the unit tests, builds the static site with `NEXT_PUBLIC_BASE_PATH=/CTI-Platform-`;
4. uploads `onyx-web/out` and deploys it;
5. runs a smoke test against the live URL: the manifest must be less than two hours old with ATT&CK and KEV `ok`, and every page plus the engine files must answer HTTP 200.

### Environment variables

| Variable | Where | Purpose |
|---|---|---|
| `NEXT_PUBLIC_BASE_PATH` | web build | Path prefix of the site (`/CTI-Platform-` on GitHub Pages, empty locally) |
| `ONYX_REQUIRE_DATA` | web build in CI | `1` makes the build fail if the dataset is missing |

Nothing secret is used by the public edition.

### Monitoring

- The **deploy-pages** badge in the README shows the last run. A failed smoke test turns it red.
- When a scheduled run fails, GitHub notifies the person who last set the workflow's schedule, according to their notification settings (Settings → Notifications → Actions).
- The Methodology page shows each source's status and retrieval date, so stale data is visible to visitors too.

### Rollback

Each deployment is an artifact of a workflow run. To roll back:

1. Revert the faulty commit on `main` (a normal `git revert`, no history rewrite) and let the workflow redeploy, or
2. open an earlier successful **deploy-pages** run and choose **Re-run all jobs**. The data will be rebuilt for today with the older code.

If the build fails, nothing is deployed and the previous site stays online.

### Backups

The public edition has no database. Everything needed to rebuild it is the Git repository plus the open sources. The manifest of each deployment records the SHA-256 of every source file, so a deployed dataset can be checked against the raw bytes. Keep a clone of the repository; GitHub's own durability covers the rest.

### Updates

Dependabot opens weekly pull requests for GitHub Actions, npm (`onyx-web`) and pip (`onyx-core`, `onyx-api`). CI runs on each one; merge when green. The data updates itself daily.

### Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| Deploy job fails with "Pages not enabled" | Source not set to GitHub Actions | Settings → Pages → Source: GitHub Actions |
| Build succeeds but nothing is published, deploy and smoke are skipped | `ONYX_PUBLISH_PAGES` is not `true` | Add the repository variable, then run the workflow |
| Build fails at the pipeline step with `--strict` | ATT&CK or KEV unreachable and no cache | Re-run later; the previous site stays online |
| Page shows "Live download failed; the last good copy … was used" | A source was down during the build | Nothing to do; the next daily build retries |
| Smoke test fails on manifest age | The CDN served an old copy | Re-run the smoke job after a few minutes |
| Pages load without styles locally | Base path set for GitHub Pages | Build with `NEXT_PUBLIC_BASE_PATH=` (empty) |

## Full platform (local or private)

```bash
python3 scripts/gen_env.py      # writes .env with random secrets; never commit it
docker compose up -d            # API on 127.0.0.1:8000, dashboard on 127.0.0.1:3000
docker compose --profile tls up -d   # optional nginx TLS 1.3 edge on 443
```

The API and dashboard listen on `127.0.0.1` only. Several read routes are not authenticated yet, so do not expose the full platform to the internet ([threat model](threat-model.md)).

For production, set `ONYX_ENV=production`, real secrets (or a secret manager), explicit `ONYX_API_CORS_ORIGINS`, and mount TLS certificates for the edge. Start-up is refused if a critical setting is unsafe.

Without Docker:

```bash
pip install -r requirements.txt
pip install -e onyx-core -e onyx-api
cd onyx-api && uvicorn onyx_api.main:app --host 127.0.0.1 --port 8000
```

`STANDALONE_MODE=true` runs the API without the full infrastructure. On Windows, `start_ONYX_demo.bat` starts the API and the dashboard.

### GeoIP (optional)

Geolocation uses MaxMind GeoLite2-City, which may not be redistributed and is therefore not in the repository. Create a free MaxMind account, put `MAXMIND_ACCOUNT_ID` and `MAXMIND_LICENSE_KEY` in `.env`, then run `python scripts/download_geolite2.py`. Without it, the API uses illustrative locations.

### Backups (full platform)

Back up the PostgreSQL volume (`pg_dump`) for accounts and the audit trail, and the Neo4j volume for the graph. Elasticsearch and Qdrant can be rebuilt from the collected data. No automated backup is configured in the Compose file.

### OSINT keys (full platform only)

| No key needed | Free key needed |
|---|---|
| CISA KEV, MITRE ATT&CK, GDELT, OpenPhish, Tor exit list, NVD, CIRCL, ReliefWeb | abuse.ch (URLhaus, ThreatFox, MalwareBazaar), AlienVault OTX, AbuseIPDB, VirusTotal |

Keys belong in `.env`. Data obtained with personal keys must not be republished.
