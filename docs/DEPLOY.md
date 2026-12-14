# Deploying to Render

The whole stack is described in [`render.yaml`](../render.yaml) (a Render Blueprint).

## One-time setup (about 10 minutes)

1. Sign in at https://dashboard.render.com and add a payment method. Background workers and private services aren't available on the free tier.
2. **New → Blueprint**, connect GitHub, and pick the `findmyb` repo with branch `main`.
3. Render lists the 8 resources it will create and their price. Review it, then fill in the one prompted value:
   - `CRAWLER_USER_AGENT`: `FindMyBBot/0.1 (+https://<your findmyb-web URL>/bot)`. You can set it after the first deploy, once you know the URL. Until it's set, don't run crawls from Render.
4. Click **Apply**. The first build takes about 10 minutes.
5. Check `https://<findmyb-web URL>/api/health`. It should report every check as `ok`.

After this, **every push to `main` redeploys automatically**. A service only rebuilds when files under its `buildFilter` paths change.

## What runs where

| Render resource | Type | Plan | ~Cost/mo |
|---|---|---|---|
| findmyb-web | web (Next.js, public) | 0.5c-512mb | $7 |
| findmyb-api | web (FastAPI). Runs `alembic upgrade head` before each deploy | 0.5c-512mb | $7 |
| findmyb-worker | background worker (Temporal activities) | 0.5c-512mb | $7 |
| findmyb-temporal | private service + 1 GB disk | 0.5c-512mb | $7.25 |
| findmyb-meilisearch | private service + 1 GB disk | 0.5c-512mb | $7.25 |
| findmyb-objectstore | private service + 5 GB disk (SeaweedFS S3) | 0.5c-512mb | $8.25 |
| findmyb-db | Postgres 16 (PostGIS, pgvector) | 0.1c-256mb | $6+ |
| findmyb-kv | Key Value | free | $0 |

**Total: about $50/month** at December 2026 prices. The browser only talks to `findmyb-web`. Its `/api/*` route forwards requests to the API over Render's private network. Postgres and Key Value accept private-network connections only.

## Running commands on Render

Open a shell on `findmyb-api` in the dashboard, or use the Render CLI with `render ssh`:

```bash
findmyb health
findmyb crawl-bootstrap --area "Connaught Place, Delhi"
```

## Secrets

Render generates every secret (`ADMIN_PASSWORD`, `MEILI_MASTER_KEY`, the S3 keys) and shares them between services via `fromService`. You can read `ADMIN_PASSWORD` on the findmyb-api Environment page. With `ENV=prod`, the app refuses to start if any secret still has its development default.

## Scaling notes

- The worker is the first thing to outgrow 512 MB, once the local embedding model arrives in milestone 4. Expect to move it to `1c-2g` ($25).
- Temporal runs as a single-node dev server on SQLite. For production at scale, point `TEMPORAL_ADDRESS` at Temporal Cloud and delete `findmyb-temporal`.
- Switching object storage to Cloudflare R2 or S3 only means changing `S3_ENDPOINT_URL`, `S3_ACCESS_KEY` and `S3_SECRET_KEY`, then deleting `findmyb-objectstore`.
