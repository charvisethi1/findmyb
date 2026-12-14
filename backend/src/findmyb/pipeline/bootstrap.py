"""Bootstrap crawl logic (plain async functions; Temporal activities are thin wrappers).

Resumability: the area is split into geohash tiles. A tile's records and its entry in
`crawl_runs.checkpoint.tiles_done` are committed in the same transaction, so a run killed
at any point resumes with exactly the tiles that never committed.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Protocol

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.orm.attributes import flag_modified

from findmyb.config import Settings
from findmyb.db.models import CrawlRun
from findmyb.geo.geohash import BBox
from findmyb.logging import get_logger
from findmyb.metrics import PIPELINE_RECORDS
from findmyb.pipeline.normalize import normalize_ref
from findmyb.pipeline.store import store_record
from findmyb.sources.base import Area, RawBusinessRef
from findmyb.sources.osm.overpass import OverpassSource

log = get_logger(__name__)


class TileSource(Protocol):
    async def fetch_tile(self, area: Area, tile: str) -> list[RawBusinessRef]: ...


@dataclass
class BootstrapPlan:
    run_id: str
    area: Area
    pending_tiles: list[str]
    total_tiles: int
    resumed: bool
    already_completed: bool = False


@dataclass
class TileResult:
    tile: str
    counts: dict[str, int] = field(default_factory=dict)
    skipped: bool = False


def area_to_json(area: Area) -> dict[str, Any]:
    b = area.bbox
    return {"slug": area.slug, "name": area.name, "region": area.region, "bbox": [b.south, b.west, b.north, b.east]}


def area_from_json(d: dict[str, Any]) -> Area:
    return Area(slug=d["slug"], name=d["name"], bbox=BBox(*d["bbox"]), region=d["region"])


async def plan_bootstrap(
    session: AsyncSession, area: Area, *, force: bool = False, workflow_id: str | None = None
) -> BootstrapPlan:
    tiles = OverpassSource.tiles(area)
    runs = (
        (
            await session.execute(
                select(CrawlRun)
                .where(CrawlRun.type == "bootstrap", CrawlRun.area == area.slug)
                .order_by(CrawlRun.started_at.desc())
                .with_for_update()
            )
        )
        .scalars()
        .all()
    )
    unfinished = next((r for r in runs if r.status in ("running", "failed", "cancelled")), None)
    completed = next((r for r in runs if r.status == "completed"), None)

    if completed and not unfinished and not force:
        return BootstrapPlan(str(completed.id), area, [], len(tiles), resumed=False, already_completed=True)

    if unfinished:
        run, resumed = unfinished, True
        run.status, run.error, run.finished_at = "running", None, None
    else:
        run, resumed = CrawlRun(type="bootstrap", status="running", area=area.slug), False
        session.add(run)

    run.workflow_id = workflow_id or run.workflow_id
    done = set(run.checkpoint.get("tiles_done", [])) if resumed else set()
    run.checkpoint = {"area": area_to_json(area), "tiles": tiles, "tiles_done": sorted(done)}
    if not resumed:
        run.stats = {}
    flag_modified(run, "checkpoint")
    await session.flush()
    pending = [t for t in tiles if t not in done]
    log.info("bootstrap_planned", run_id=str(run.id), area=area.slug, tiles=len(tiles), pending=len(pending))
    return BootstrapPlan(str(run.id), area, pending, len(tiles), resumed=resumed)


async def crawl_tile(
    sessionmaker: async_sessionmaker[AsyncSession],
    settings: Settings,
    source: TileSource,
    run_id: str,
    area: Area,
    tile: str,
) -> TileResult:
    async with sessionmaker() as session:
        run = await session.get(CrawlRun, run_id)
        if run is None:
            raise ValueError(f"unknown crawl run {run_id}")
        if tile in run.checkpoint.get("tiles_done", []):
            return TileResult(tile, skipped=True)

    refs = await source.fetch_tile(area, tile)  # network I/O outside any DB transaction

    counts: Counter[str] = Counter()
    async with sessionmaker() as session, session.begin():
        run = (await session.execute(select(CrawlRun).where(CrawlRun.id == run_id).with_for_update())).scalar_one()
        if tile in run.checkpoint.get("tiles_done", []):  # a concurrent retry beat us to it
            return TileResult(tile, skipped=True)
        for ref in refs:
            outcome = await store_record(session, settings, normalize_ref(ref, area.region))
            counts[outcome] += 1
            PIPELINE_RECORDS.labels(stage="store", outcome=outcome).inc()
        run.checkpoint["tiles_done"] = sorted({*run.checkpoint.get("tiles_done", []), tile})
        stats = Counter(run.stats.get("outcomes", {}))
        stats.update(counts)
        run.stats = {
            **run.stats,
            "outcomes": dict(stats),
            "elements_seen": run.stats.get("elements_seen", 0) + len(refs),
        }
        flag_modified(run, "checkpoint")
    log.info("tile_done", run_id=run_id, tile=tile, **counts)
    return TileResult(tile, dict(counts))


async def finish_run(session: AsyncSession, run_id: str, *, error: str | None = None) -> dict[str, Any]:
    run = (await session.execute(select(CrawlRun).where(CrawlRun.id == run_id).with_for_update())).scalar_one()
    run.finished_at = datetime.now(UTC)
    tiles = run.checkpoint.get("tiles", [])
    done = run.checkpoint.get("tiles_done", [])
    if error:
        run.status, run.error = "failed", error[:2000]
    else:
        run.status = "completed"
    outcomes = run.stats.get("outcomes", {})
    run.diff_report = {
        "new": outcomes.get("new", 0),
        "updated": outcomes.get("updated", 0),
        "closed": outcomes.get("closed", 0),
        "unchanged": outcomes.get("unchanged", 0),
        "tiles_done": len(done),
        "tiles_total": len(tiles),
    }
    return {"run_id": run_id, "status": run.status, "area": run.area, **run.diff_report}
