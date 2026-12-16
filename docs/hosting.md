# Free hosting: what it allows

Facts checked on 2026-12-15 against each provider's own documentation. Free
tiers change: check the linked pages again before relying on them.

## Render (API)

Source: <https://render.com/docs/free> and <https://render.com/docs/blueprint-spec>.

| Fact | Effect on the demonstration |
|---|---|
| A free web service spins down after 15 minutes without inbound traffic | The first request after a pause waits for the service to start |
| Starting again takes about one minute | The workspace shows "waking the API" and polls `/api/health` for up to two minutes |
| 750 free instance hours per workspace per month | Enough for one service running all month; a second always-on free service would not fit |
| Usage beyond the free limits suspends free services until the next month | The demo stops; it is not billed |
| The filesystem is ephemeral | All state is in PostgreSQL; the image only carries code and the snapshot |
| `preDeployCommand` is not available on the free plan | The schema is created when the API starts (`create_all`) |
| No payment method required for free instances | — |

## Neon (PostgreSQL)

Source: <https://neon.com/docs/introduction/plans>.

| Fact | Effect on the demonstration |
|---|---|
| 1 GB of storage per project on the free plan; writes fail at the cap | The demo database uses a few megabytes |
| Compute scales to zero after 5 minutes idle | The first query after a pause adds a short delay |
| 100 CU-hours per project per month (about 400 hours at 0.25 CU) | Exceeding it suspends compute until the next month; data is kept |
| 5 GB of public network transfer per month | Exceeding it suspends compute; the API then answers 503 on data routes |
| Restore window of up to 6 hours on the free plan | Not a backup; the dataset can be rebuilt from the snapshot and the synthetic seed |

## GitHub Pages (web)

Source: <https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits>.

| Fact | Effect on the demonstration |
|---|---|
| Pages on GitHub Free needs a public repository | The community repository is public |
| Published sites up to 1 GB; soft bandwidth limit of 100 GB per month | The site is about 15 MB, mostly the Python runtime |
| Static files only | The API runs elsewhere; the site works read-only without it |

## Consequences

- The public demonstration is a showcase, not a service: no SLA, cold starts, and
  hard monthly limits.
- Use synthetic data only on the public instance.
- For anything beyond a demonstration, run the Docker Compose stack on a host you
  control, or move the API and database to paid plans.
