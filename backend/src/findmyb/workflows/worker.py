"""Temporal worker process. Workflows and activities are registered here as milestones land."""

from __future__ import annotations

import asyncio

from prometheus_client import start_http_server
from temporalio.client import Client
from temporalio.worker import Worker

from findmyb.config import get_settings
from findmyb.logging import configure_logging, get_logger
from findmyb.workflows.bootstrap import BootstrapActivities, BootstrapWorkflow
from findmyb.workflows.deps import build_deps
from findmyb.workflows.ping import PingWorkflow, ping_activity

log = get_logger(__name__)


async def _connect(address: str, namespace: str, attempts: int = 30) -> Client:
    for attempt in range(1, attempts + 1):
        try:
            return await Client.connect(address, namespace=namespace)
        except RuntimeError as exc:
            log.warning("temporal_connect_retry", attempt=attempt, error=str(exc))
            await asyncio.sleep(2)
    raise RuntimeError(f"could not reach Temporal at {address}")


async def run() -> None:
    settings = get_settings()
    configure_logging(settings.log_level)
    start_http_server(9100)  # Prometheus scrape endpoint for worker metrics
    client = await _connect(settings.temporal_address, settings.temporal_namespace)
    deps = build_deps(settings)
    boot = BootstrapActivities(deps)
    worker = Worker(
        client,
        task_queue=settings.temporal_task_queue,
        workflows=[PingWorkflow, BootstrapWorkflow],
        activities=[ping_activity, boot.plan, boot.crawl_tile, boot.finish],
        max_concurrent_activities=8,
    )
    log.info("worker_started", task_queue=settings.temporal_task_queue)
    try:
        await worker.run()
    finally:
        await deps.aclose()


def main() -> None:
    asyncio.run(run())


if __name__ == "__main__":
    main()
