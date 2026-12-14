# Architecture decisions

Each entry records a choice that differs from, or fills a gap in, the original spec. Newest entries go at the bottom.

## D-001: "Chat with a business" means contacting the business, not talking to an AI agent
**Decided by:** product owner, 2026-12-14.
The **Contact** action opens a sheet listing the contact channels the crawler found for the business: WhatsApp (`wa.me`), phone (`tel:`), email (`mailto:`), and a link to the business's own contact page. Each tap is logged as a `contact_click` interaction, which also feeds ranking.
**Removed from the spec:** the RAG agent, citations, agent tools, WebSocket streaming, the `conversations`/`messages`/`business_documents` tables, and the live-mode inbox. Claiming a listing stays, so owners can correct their details.
**Not done:** we never submit businesses' contact forms for users. That would hit CAPTCHAs, look like spam, and often breach the site's terms.

## D-002: No LLM is required
The LLM was only needed for chat (removed in D-001) and for quality extras. Replacements:
- **Categorization:** rules (OSM tags, schema.org `@type`), then embedding similarity against category descriptions. Low-confidence results go to the admin review queue.
- **Card summaries:** generated from a template using the structured fields.
- **Extraction:** JSON-LD, OpenGraph and HTML heuristics only.

`LLM_PROVIDER` defaults to `none`. The provider-agnostic interface is kept so LLM summaries or a categorization fallback can be switched on later without code changes.

## D-003: SeaweedFS replaces MinIO for S3-compatible storage
MinIO stopped publishing community Docker images in late 2025, and `minio/minio` tags can no longer be pulled. SeaweedFS (Apache-2.0) exposes the same S3 API. The app only uses a generic S3 client configured by `S3_ENDPOINT_URL`, so switching to MinIO, R2 or AWS S3 only means changing `.env`.

## D-004: Local embedding model, 384 dimensions
The default model is `intfloat/multilingual-e5-small`, run in-process (via fastembed/ONNX). It needs no API key and costs nothing per call. It handles Hindi/Hinglish business names well and is small enough for a laptop. The vector dimension (384) is fixed in the migration, so changing models means a new migration plus re-embedding everything.

## D-005: Temporal dev server in local compose
`temporal server start-dev` (SQLite-backed) ships the web UI on `:8233` and fits in a 4 GB Docker VM. Workflows are written against the normal Temporal SDK, so production can point `TEMPORAL_ADDRESS` at a full cluster or Temporal Cloud without code changes.

## D-006: Adaptive refresh windows
Every URL gets its own `next_crawl_at`:
- **Base interval:** 7 days for business sites (most small-business sites change rarely), 1 day for OSM replication diffs (cheap, and they're where new businesses appear).
- **After a change:** the interval is multiplied by `REFRESH_SHRINK_FACTOR` (0.5), with a minimum of 1 day.
- **After no change:** the interval is multiplied by `REFRESH_GROW_FACTOR` (1.5), with a maximum of 30 days. A page that never changes reaches the cap after about 4 crawls, which bounds wasted fetches.
- **Change rate:** tracked per URL as an exponentially weighted average (`alpha = 0.3`). It reacts within 2–3 observations without flapping on a single change.
- **Shop and product pages:** interval divided by `REFRESH_SHOP_PRIORITY_BOOST` (2), because prices and stock change faster than "About" pages.

All of these values are environment variables (see `.env.example`).

## D-007: Enum columns are text with CHECK constraints
Postgres enum types need an `ALTER TYPE` and can't drop values. Text with a CHECK constraint keeps adding a value to a one-line migration while still rejecting bad data.

## D-008: Custom async fetcher instead of Scrapy
**Decided by:** product owner, 2026-12-14.
Our workload is a few known pages from each of many small sites, scheduled from Postgres. Scrapy's Twisted reactor can't be restarted inside Temporal's async activities, its throttling is per process, and its scheduler and HTTP cache duplicate `crawl_urls`. Instead, an httpx fetcher with:
- `protego` for robots.txt (the same parser Scrapy uses)
- crawl-delay support and a Redis token bucket per domain, shared across workers
- exponential backoff with jitter on 429/5xx
- conditional GETs, plus redirect and size limits
- Playwright as the fallback for JS-heavy pages

Scrapy can still be added later, run as a subprocess, if we need deep crawls of large catalogs.

## D-009: Demo seed data is real Delhi OSM data
**Decided by:** product owner, 2026-12-14.
`make seed` loads about 500 real businesses from OpenStreetMap (Connaught Place, Khan Market, Hauz Khas), whose websites were crawled once by our own crawler. The result is committed under `data/seed/`, so seeding works offline. OSM data is © OpenStreetMap contributors under ODbL. The UI shows that attribution, and publishing the database would trigger share-alike.

## D-010: Users and hosting defaults
The product owner did not choose, so these are the suggested defaults:
- **Consumers are anonymous**, identified by a device ID cookie. Only business owners log in, using an email magic link, printed to the logs in dev. Claims need admin approval.
- **Local `docker compose` is the only deployment target for now.** Services read config from env vars only, so moving to a host later is a config job.

## D-011: Google Places data is never cached
Google's terms only allow storing `place_id` long term. When `ENABLE_PLACES_API=true`, we store `place_id` and fetch the other fields live. Foursquare fields are stored only where its licence allows.

## D-012: Official APIs follow their usage policies, not robots.txt
robots.txt governs crawlers of web pages. Overpass and Nominatim publish robots.txt files that disallow `/api/` for indexers, alongside separate API usage policies for clients. For those APIs the fetcher skips robots.txt and enforces each policy instead:
- **Overpass:** one query at a time, at least 2 s apart, backoff starting at 15 s on 429/5xx, well under 10k queries a day. `OVERPASS_URL` switches to another instance or a self-hosted one.
- **Nominatim:** at most 1 req/s, an identifying User-Agent, and no bulk geocoding. Known areas come from `data/areas.yaml`, so geocoding is rarely needed.

Business websites are always fetched with robots.txt enforced.

## D-013: Bootstrap tiles and checkpoints
The area is split into geohash-6 cells (about 1.2 × 0.6 km), and each cell is one Overpass query and one checkpoint. A tile's records and its `tiles_done` entry commit in the same transaction. A crash therefore loses at most one tile of work, and resuming repeats nothing. The workflow ID is `bootstrap-<area-slug>`, so re-running the command attaches to a crawl that's in flight, or resumes a failed one. A completed bootstrap is not repeated unless `--force` is given.

## D-014: Hosting on Render (supersedes the local-only default in D-010)
**Decided by:** product owner, 2026-12-14.
- **Blueprint:** `render.yaml`, in Singapore (the closest region to India). The cheapest paid plan everywhere comes to about $50/month; see `docs/DEPLOY.md`.
- **API access:** the browser calls the web app's own `/api/*`, and a Next.js route handler forwards to the API over the private network (`API_INTERNAL_URL`). There's no CORS, no public API URL baked into the client, and the API could be made private later.
- **Self-hosted pieces:** Temporal, Meilisearch and SeaweedFS run as private services with disks, so the stack has no third-party accounts besides Render. Each can be swapped for a managed service (Temporal Cloud, Meilisearch Cloud, R2/S3) by changing environment variables.
- **Shared images:** compose and Render use the same images (`infra/temporal`, `infra/objectstore`, and the backend built from the repo root so `data/` is included), so local runs match production.
- **Connection values:** settings accept what Render provides (`postgresql://` URLs, bare private hostnames) and add the asyncpg driver, scheme and default ports.
