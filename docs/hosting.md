# Hosting comparison

Goal: host the public edition on HTTPS for free, with no payment card, no maintenance, and automatic updates. Each fact below comes from the provider's official documentation, **retrieved on 2026-12-15**. Free tiers change often; re-check the linked pages before relying on them.

## Summary

| Need | GitHub Pages | Cloudflare Pages | Render (free) | Hugging Face Spaces |
|---|---|---|---|---|
| Static site, free, no card | Yes | Yes (account needed) | Yes (static sites) | Static HTML Spaces only |
| Runs Python server code | No | No (Workers/Functions are JavaScript) | Yes, sleeps after 15 min | Docker Spaces need a paid plan to create |
| Database | No | No (D1/KV are separate products) | Free Postgres expires after 30 days | No persistent disk on the free tier |
| Cold start | None | None | About 1 minute after sleep | Sleeps when unused |
| Deploy from this repository's CI | Native (`actions/deploy-pages`) | Needs an API token secret | Needs an account and a deploy hook | Needs a token |
| New account for the author | No | Yes | Yes | Yes |

**Decision: GitHub Pages** for the public edition ([ADR 0001](adr/0001-static-site-on-github-pages.md)). It needs no new account, no secret and no card, has no cold start, and deploys from the existing workflow. If a backend demo is wanted later, Render's free web service is the only option above that runs the FastAPI code for free, with the caveats listed below.

## Provider facts

### GitHub Pages

Source: <https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits>

- Published site at most 1 GB; source repository recommended under 1 GB.
- Deployments time out after 10 minutes.
- Soft bandwidth limit of 100 GB per month; soft limit of 10 builds per hour, which does not apply when a custom GitHub Actions workflow builds and deploys the site (the case here).
- Requests may be rate limited (HTTP 429).
- Not intended for running an online business, e-commerce site or SaaS, or for sensitive transactions such as sending passwords or card numbers.
- HTTPS on `*.github.io` is automatic. Custom response headers are not supported, which is why the CSP is a `<meta>` tag.

### Cloudflare Pages (free plan)

Source: <https://developers.cloudflare.com/pages/platform/limits>

- 500 builds per month, one concurrent build.
- At most 20,000 files per site, 25 MiB per file.
- 100 custom domains per project.
- Supports a `_headers` file, so a stricter CSP with `frame-ancestors` would be possible. Requires a Cloudflare account and an API token stored as a GitHub secret.

### Render (free instance)

Source: <https://render.com/docs/free>

- Free web services spin down after 15 minutes without traffic and take about one minute to start again.
- 750 free instance hours per workspace per month.
- Free Postgres: one per workspace, 1 GB, **expires 30 days after creation** (14-day grace period, then deleted), no backups.
- Without a payment method on file, exceeding free limits suspends services; nothing is charged.

### Hugging Face Spaces

Source: <https://huggingface.co/docs/hub/en/spaces-overview>

- The free CPU Basic hardware has 2 vCPU, 16 GB RAM and 50 GB of non-persistent disk, and sleeps when unused.
- **Creating Docker and Gradio Spaces now requires a paid plan**; Static HTML Spaces stay free for everyone.
- Only ports 80, 443 and 8080 are exposed.

## Why not the others for the full platform

The full platform needs Redis, PostgreSQL, Neo4j, MongoDB, Elasticsearch and Qdrant running together. No free tier above runs that set permanently, and free databases that expire or have no backup are not suitable for analyst data. The full platform is therefore documented for a local or private deployment with Docker Compose ([deployment.md](deployment.md)).
