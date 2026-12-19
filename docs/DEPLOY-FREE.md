# Free deploy (no card)

A split, zero-cost setup for previews. For the full stack see [DEPLOY.md](DEPLOY.md).

| Part | Where | Free-plan catch |
|---|---|---|
| Web (Next.js) | Render free web service `findmyb-web` | Sleeps after 15 min idle; first visit after that takes about a minute |
| API (FastAPI) | Hugging Face Spaces, Docker Space | Sleeps when unused |
| Postgres | Supabase free project | 500 MB; paused after about a week with little activity |
| Redis, Meilisearch, object store, Temporal | Switched off | Search runs in Postgres for now; crawls run from your own computer |

## How "switched off" works

Set any of `REDIS_URL`, `MEILI_URL`, `S3_ENDPOINT_URL` or `TEMPORAL_ADDRESS` to an empty value.
The API then starts without that service, its dev secret is no longer required in `ENV=prod`,
and `/health` reports it as `disabled` (still a 200). Postgres is always required.

## 1. Database on Supabase

1. Create a free project (pick the Mumbai or Singapore region).
2. Copy the **Session pooler** connection string (Connect > Session pooler). It works over IPv4.
   Don't use the transaction pooler (port 6543): asyncpg needs prepared statements.
3. Run the migrations once from your machine. They create the `postgis`, `vector`, `pg_trgm`
   and `fuzzystrmatch` extensions, all of which Supabase offers:

   ```bash
   cd backend
   DATABASE_URL='postgresql://postgres.<ref>:<password>@<host>:5432/postgres?sslmode=require' \
     uv run alembic upgrade head
   ```

   `postgres://`/`postgresql://` URLs and `sslmode=` are translated for asyncpg automatically.

## 2. API on Hugging Face Spaces

1. Create a **public** Space with the **Docker** SDK. A private Space needs a Hugging Face login
   for every request, so the web app couldn't call it. Secrets stay hidden either way.
2. Push this repo to the Space with `backend/Dockerfile` copied to the root as `Dockerfile`
   (its build context is the repo root), and this header at the top of the Space's `README.md`:

   ```yaml
   ---
   title: findmyb-api
   sdk: docker
   app_port: 8000
   ---
   ```

3. In the Space's **Settings > Variables and secrets**, add:

   | Name | Value |
   |---|---|
   | `ENV` | `prod` |
   | `DATABASE_URL` | the Supabase session pooler string (secret) |
   | `ADMIN_PASSWORD` | a long random value (secret) |
   | `TARGET_REGIONS` | `IN` |
   | `REDIS_URL`, `MEILI_URL`, `S3_ENDPOINT_URL`, `TEMPORAL_ADDRESS` | empty |

4. Check `https://<space-subdomain>.hf.space/health`. Every check should be `ok` or `disabled`.

## 3. Point the web app at the API

On Render, open `findmyb-web` > Environment and set
`API_INTERNAL_URL=https://<space-subdomain>.hf.space`. The `/api/*` route forwards there.
Then `https://findmyb-web.onrender.com/api/health` should return the API's health.

## Crawling

The crawl worker needs Temporal and Redis, which have no lasting free hosted plan.
For now, run Redis, Temporal and the worker on your own machine from the compose stack,
with the worker's `DATABASE_URL` set to the Supabase string, then run
`findmyb crawl-bootstrap --area "Connaught Place, Delhi"`. Results land in Supabase.
