# FindMyB

Business discovery platform for Delhi NCR (region configurable):

- **Ingestion engine:** discovers businesses from OpenStreetMap and their websites, normalizes and dedupes them, sorts them into categories, then keeps them fresh with adaptive incremental crawls.
- **Consumer app:** a mobile-first vertical feed, search, contact links and buy links.

> Status: milestone 2 of 10 (OSM bootstrap crawl). A full README with an architecture diagram arrives in milestone 10.

## Quick start

```bash
make up          # docker compose up -d --build (creates .env from .env.example)
make health      # every backing service should report "ok"
open http://localhost:3000   # web app
open http://localhost:8000/docs   # API docs (the web app proxies /api/* to it)
open http://localhost:8233   # Temporal UI
```

## Crawling an area

```bash
make crawl-bootstrap AREA="Connaught Place, Delhi"   # resumable; re-run to resume after a crash
make crawl-bootstrap AREA="bbox:28.55,77.19,28.56,77.21"
```

Named areas live in `data/areas.yaml`; others are geocoded via Nominatim (rate-limited).

## Services

| Service | Port | Purpose |
|---|---|---|
| web | 3000 | Next.js app |
| api | 8000 | FastAPI (`/health`, `/metrics`) |
| worker | 9100 (metrics) | Temporal worker for crawl workflows |
| postgres | 5432 | Postgres 16 + PostGIS + pgvector + pg_trgm |
| redis | 6379 | rate limiting, caches |
| meilisearch | 7700 | keyword search |
| objectstore | 9000 | S3-compatible storage (SeaweedFS) for raw HTML snapshots |
| temporal | 7233 / 8233 | workflow engine / UI |

## Deploying

Production runs on Render from [`render.yaml`](render.yaml); every push to `main` redeploys. Setup and costs: [docs/DEPLOY.md](docs/DEPLOY.md). A free, no-card split (Render web, Supabase, Hugging Face): [docs/DEPLOY-FREE.md](docs/DEPLOY-FREE.md).

## Development

```bash
make check       # ruff + eslint + mypy --strict + tsc + all tests
make fmt         # auto-format the backend
make help        # all commands
```

Design decisions and deviations from the original spec: [docs/DECISIONS.md](docs/DECISIONS.md).

Map data © OpenStreetMap contributors, ODbL.
