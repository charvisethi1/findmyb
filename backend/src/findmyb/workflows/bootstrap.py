"""BootstrapWorkflow: crawl an area once, tile by tile, resumably."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
from typing import Any

from temporalio import activity, workflow
from temporalio.common import RetryPolicy
from temporalio.exceptions import ActivityError

with workflow.unsafe.imports_passed_through():
    from findmyb.geo.areas import resolve_area
    from findmyb.pipeline import bootstrap as svc
    from findmyb.workflows.deps import Deps


@dataclass
class BootstrapInput:
    area: str
    force: bool = False


@dataclass
class PlanResult:
    run_id: str
    area: dict[str, Any]
    pending_tiles: list[str]
    total_tiles: int
    resumed: bool
    already_completed: bool


@dataclass
class TileInput:
    run_id: str
    area: dict[str, Any]
    tile: str


@dataclass
class FinishInput:
    run_id: str
    error: str | None = None


class BootstrapActivities:
    def __init__(self, deps: Deps) -> None:
        self.d = deps

    @activity.defn(name="bootstrap.plan")
    async def plan(self, inp: BootstrapInput) -> PlanResult:
        s = self.d.settings
        area = await resolve_area(inp.area, s.target_regions, s.data_dir, self.d.fetcher, s.nominatim_url)
        async with self.d.sessionmaker() as session, session.begin():
            p = await svc.plan_bootstrap(session, area, force=inp.force, workflow_id=activity.info().workflow_id)
        return PlanResult(
            p.run_id, svc.area_to_json(p.area), p.pending_tiles, p.total_tiles, p.resumed, p.already_completed
        )

    @activity.defn(name="bootstrap.crawl_tile")
    async def crawl_tile(self, inp: TileInput) -> dict[str, int]:
        res = await svc.crawl_tile(
            self.d.sessionmaker, self.d.settings, self.d.overpass, inp.run_id, svc.area_from_json(inp.area), inp.tile
        )
        return {"skipped": 1} if res.skipped else res.counts

    @activity.defn(name="bootstrap.finish")
    async def finish(self, inp: FinishInput) -> dict[str, Any]:
        async with self.d.sessionmaker() as session, session.begin():
            return await svc.finish_run(session, inp.run_id, error=inp.error)


_TILE_RETRY = RetryPolicy(initial_interval=timedelta(seconds=15), backoff_coefficient=2.0, maximum_attempts=5)


@workflow.defn(name="BootstrapWorkflow")
class BootstrapWorkflow:
    @workflow.run
    async def run(self, inp: BootstrapInput) -> dict[str, Any]:
        plan: PlanResult = await workflow.execute_activity(
            "bootstrap.plan",
            inp,
            result_type=PlanResult,
            start_to_close_timeout=timedelta(minutes=2),
            retry_policy=RetryPolicy(maximum_attempts=3),
        )
        if plan.already_completed:
            return {"run_id": plan.run_id, "status": "already_completed", "area": plan.area["slug"]}

        try:
            for tile in plan.pending_tiles:
                await workflow.execute_activity(
                    "bootstrap.crawl_tile",
                    TileInput(plan.run_id, plan.area, tile),
                    start_to_close_timeout=timedelta(minutes=5),
                    retry_policy=_TILE_RETRY,
                )
                if workflow.info().is_continue_as_new_suggested():
                    workflow.continue_as_new(inp)  # resumes from the DB checkpoint
        except ActivityError as err:
            cause = err.cause or err
            await workflow.execute_activity(
                "bootstrap.finish", FinishInput(plan.run_id, str(cause)), start_to_close_timeout=timedelta(minutes=1)
            )
            raise

        result: dict[str, Any] = await workflow.execute_activity(
            "bootstrap.finish", FinishInput(plan.run_id), start_to_close_timeout=timedelta(minutes=1)
        )
        return {**result, "resumed": plan.resumed}
