"""Bootstrap is resumable and idempotent (needs Postgres from `make up`; skipped otherwise)."""

from __future__ import annotations

from collections import Counter

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from findmyb.config import Settings
from findmyb.db.models import Business, BusinessContact, BusinessLocation, CrawlRun, CrawlUrl
from findmyb.geo.geohash import BBox, decode_bbox
from findmyb.pipeline.bootstrap import crawl_tile, finish_run, plan_bootstrap
from findmyb.pipeline.normalize import normalize_ref
from findmyb.pipeline.store import store_record
from findmyb.sources.base import Area, RawBusinessRef
from findmyb.sources.osm.overpass import OverpassSource

pytestmark = pytest.mark.db

AREA = Area(slug="test-cp", name="Test CP", bbox=BBox(28.6250, 77.2105, 28.6380, 77.2240))
SETTINGS = Settings(_env_file=None)  # type: ignore[call-arg]


class FakeTileSource:
    """Two businesses per tile, located inside the tile. Can be told to fail on one tile."""

    def __init__(self, fail_on: str | None = None) -> None:
        self.fail_on = fail_on
        self.calls: Counter[str] = Counter()

    async def fetch_tile(self, area: Area, tile: str) -> list[RawBusinessRef]:
        self.calls[tile] += 1
        if tile == self.fail_on:
            raise RuntimeError("simulated crash")
        b = decode_bbox(tile)
        lat, lon = (b.south + b.north) / 2, (b.west + b.east) / 2
        return [
            RawBusinessRef(source="osm", external_id=f"node/{tile}-{i}", name=f"Shop {tile} {i}", lat=lat, lon=lon,
                           phones=("011 2332 4403",), website=f"https://{tile}-{i}.example.in",
                           attributes={"shop": "bakery"})
            for i in range(2)
        ]  # fmt: skip


async def _count(sm: async_sessionmaker[AsyncSession], model: type) -> int:
    async with sm() as s:
        return int((await s.execute(select(func.count()).select_from(model))).scalar_one())


async def _run_until_failure(
    sm: async_sessionmaker[AsyncSession], source: FakeTileSource, plan_tiles: list[str], run_id: str
) -> None:
    for tile in plan_tiles:
        try:
            await crawl_tile(sm, SETTINGS, source, run_id, AREA, tile)
        except RuntimeError as exc:
            async with sm() as s, s.begin():
                await finish_run(s, run_id, error=str(exc))
            return
    async with sm() as s, s.begin():
        await finish_run(s, run_id)


async def test_killed_bootstrap_resumes_from_checkpoint(sessionmaker: async_sessionmaker[AsyncSession]) -> None:
    tiles = OverpassSource.tiles(AREA)
    assert len(tiles) >= 4
    crash_tile = tiles[len(tiles) // 2]

    # Run 1: crashes halfway.
    async with sessionmaker() as s, s.begin():
        plan = await plan_bootstrap(s, AREA)
    assert not plan.resumed and plan.pending_tiles == tiles
    first = FakeTileSource(fail_on=crash_tile)
    await _run_until_failure(sessionmaker, first, plan.pending_tiles, plan.run_id)
    async with sessionmaker() as s:
        run = await s.get(CrawlRun, plan.run_id)
        assert run is not None and run.status == "failed"
        done_after_crash = list(run.checkpoint["tiles_done"])
    assert len(done_after_crash) == tiles.index(crash_tile)
    assert await _count(sessionmaker, Business) == 2 * len(done_after_crash)

    # Run 2: resumes the same run and only fetches the remaining tiles.
    async with sessionmaker() as s, s.begin():
        plan2 = await plan_bootstrap(s, AREA)
    assert plan2.resumed and plan2.run_id == plan.run_id
    assert plan2.pending_tiles == [t for t in tiles if t not in done_after_crash]
    second = FakeTileSource()
    await _run_until_failure(sessionmaker, second, plan2.pending_tiles, plan2.run_id)
    assert set(second.calls) == set(plan2.pending_tiles)
    assert all(n == 1 for n in second.calls.values())

    async with sessionmaker() as s:
        run = await s.get(CrawlRun, plan.run_id)
        assert run is not None and run.status == "completed"
        assert run.diff_report == {"new": 2 * len(tiles), "updated": 0, "closed": 0, "unchanged": 0,
                                   "tiles_done": len(tiles), "tiles_total": len(tiles)}  # fmt: skip
    assert await _count(sessionmaker, Business) == 2 * len(tiles)
    assert await _count(sessionmaker, BusinessLocation) == 2 * len(tiles)
    assert await _count(sessionmaker, CrawlUrl) == 2 * len(tiles)  # websites queued for milestone 3

    # Run 3: a completed bootstrap is not repeated.
    async with sessionmaker() as s, s.begin():
        plan3 = await plan_bootstrap(s, AREA)
    assert plan3.already_completed and plan3.pending_tiles == []


async def test_store_is_idempotent_and_tracks_changes(sessionmaker: async_sessionmaker[AsyncSession]) -> None:
    ref = RawBusinessRef(source="osm", external_id="node/1", name="Wenger's", lat=28.63, lon=77.21,
                         phones=("+91 11 2332 4403",), whatsapp="98111 22233")  # fmt: skip
    outcomes = []
    for r in (ref, ref, RawBusinessRef(**{**ref.__dict__, "opening_hours": "Mo-Su 10:00-20:00"})):
        async with sessionmaker() as s, s.begin():
            outcomes.append(await store_record(s, SETTINGS, normalize_ref(r)))
    assert outcomes == ["new", "unchanged", "updated"]
    assert await _count(sessionmaker, BusinessContact) == 2  # phone + whatsapp, not duplicated

    async with sessionmaker() as s, s.begin():
        gone = RawBusinessRef(source="osm", external_id="node/1", name="Wenger's", deleted=True)
        assert await store_record(s, SETTINGS, normalize_ref(gone)) == "closed"
    async with sessionmaker() as s:
        biz = (await s.execute(select(Business))).scalar_one()
        assert biz.status == "closed" and biz.closed_at is not None  # soft delete keeps history
