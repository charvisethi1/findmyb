# FindMyB

Business discovery platform for Delhi NCR (region configurable):

- **Ingestion engine:** discovers businesses from OpenStreetMap and their websites, normalizes and dedupes them, sorts them into categories, then keeps them fresh with adaptive incremental crawls.
- **Consumer app:** a mobile-first vertical feed, search, contact links and buy links.

> Status: milestone 1 of 10 (scaffold). A full README with an architecture diagram arrives in milestone 10.

## Quick start

```bash
make up          # docker compose up -d --build (creates .env from .env.example)
make health      # every backing service should report "ok"
open http://localhost:3000   # web app
open http://localhost:8000/docs   # API docs
open http://localhost:8233   # Temporal UI
```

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

## Development

```bash
make check       # ruff + eslint + mypy --strict + tsc + all tests
make fmt         # auto-format the backend
make help        # all commands
```

Design decisions and deviations from the original spec: [docs/DECISIONS.md](docs/DECISIONS.md).

Map data © OpenStreetMap contributors, ODbL.
