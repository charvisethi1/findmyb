"""`findmyb` command-line entry point (used by the Makefile)."""

from __future__ import annotations

import asyncio
import json
from typing import Any

import typer

from findmyb.config import get_settings
from findmyb.health import DISABLED, check_all

app = typer.Typer(no_args_is_help=True, add_completion=False)


@app.command()
def health() -> None:
    """Check every backing service and exit non-zero if any switched-on service is down."""
    checks = asyncio.run(check_all(get_settings()))
    typer.echo(json.dumps(checks, indent=2))
    if any(v not in ("ok", DISABLED) for v in checks.values()):
        raise typer.Exit(1)


@app.command("crawl-bootstrap")
def crawl_bootstrap(
    area: str = typer.Option(None, help="Area name ('Connaught Place, Delhi') or 'bbox:s,w,n,e'"),
    force: bool = typer.Option(False, help="Bootstrap again even if a completed bootstrap exists"),
    wait: bool = typer.Option(True, help="Wait for the crawl to finish and print the report"),
) -> None:
    """Run the resumable bootstrap crawl for an area. Re-running resumes an interrupted crawl."""
    asyncio.run(_crawl_bootstrap(area or get_settings().default_area, force, wait))


async def _crawl_bootstrap(area_text: str, force: bool, wait: bool) -> None:
    from temporalio.client import Client
    from temporalio.common import WorkflowIDConflictPolicy

    from findmyb.geo.areas import AreaNotFoundError, resolve_area
    from findmyb.workflows.bootstrap import BootstrapInput, BootstrapWorkflow
    from findmyb.workflows.deps import build_deps

    s = get_settings()
    deps = build_deps(s)
    try:
        area = await resolve_area(area_text, s.target_regions, s.data_dir, deps.fetcher, s.nominatim_url)
    except AreaNotFoundError as exc:
        typer.echo(f"Could not resolve area: {exc}", err=True)
        raise typer.Exit(1) from exc
    finally:
        await deps.aclose()

    client = await Client.connect(s.temporal_address, namespace=s.temporal_namespace)
    handle = await client.start_workflow(
        BootstrapWorkflow.run,
        BootstrapInput(area=area_text, force=force),
        id=f"bootstrap-{area.slug}",
        task_queue=s.temporal_task_queue,
        id_conflict_policy=WorkflowIDConflictPolicy.USE_EXISTING,  # attach to an in-flight crawl
    )
    b = area.bbox
    typer.echo(f"Bootstrap '{area.name}' bbox=({b.south},{b.west},{b.north},{b.east}) workflow={handle.id}")
    if not wait:
        return
    result = await _wait_with_progress(handle)
    typer.echo(json.dumps(result, indent=2))


async def _wait_with_progress(handle: Any) -> Any:
    """Poll instead of one long-poll RPC (which can hit server deadlines on long crawls)."""
    from sqlalchemy import select
    from temporalio.client import WorkflowExecutionStatus

    from findmyb.db.models import CrawlRun
    from findmyb.db.session import get_sessionmaker

    last = ""
    while True:
        desc = await handle.describe()
        if desc.status != WorkflowExecutionStatus.RUNNING:
            return await handle.result()
        async with get_sessionmaker()() as session:
            run = (
                (
                    await session.execute(
                        select(CrawlRun).where(CrawlRun.workflow_id == handle.id).order_by(CrawlRun.started_at.desc())
                    )
                )
                .scalars()
                .first()
            )
        if run is not None:
            cp, outcomes = run.checkpoint, run.stats.get("outcomes", {})
            line = f"tiles {len(cp.get('tiles_done', []))}/{len(cp.get('tiles', []))}  " + "  ".join(
                f"{k}={v}" for k, v in sorted(outcomes.items())
            )
            if line != last:
                typer.echo(line)
                last = line
        await asyncio.sleep(5)


@app.command("crawl-refresh")
def crawl_refresh() -> None:
    """Run the incremental refresh and print the diff report (milestone 5)."""
    typer.echo("crawl-refresh is implemented in milestone 5", err=True)
    raise typer.Exit(2)


@app.command()
def seed() -> None:
    """Load the demo dataset (milestone 9)."""
    typer.echo("seed is implemented in milestone 9", err=True)
    raise typer.Exit(2)


if __name__ == "__main__":
    app()
