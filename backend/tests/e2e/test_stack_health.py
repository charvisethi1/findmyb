"""Requires `docker compose up` (or `make up`). Skipped automatically when services are down."""

import pytest

from findmyb.config import get_settings
from findmyb.health import check_all

pytestmark = pytest.mark.e2e


async def test_all_services_healthy() -> None:
    checks = await check_all(get_settings())
    if checks["postgres"] != "ok":
        pytest.skip(f"stack not running: {checks}")
    assert checks == {name: "ok" for name in checks}, checks


async def test_worker_runs_ping_workflow() -> None:
    import uuid

    from temporalio.client import Client

    from findmyb.workflows.ping import PingWorkflow

    s = get_settings()
    try:
        client = await Client.connect(s.temporal_address, namespace=s.temporal_namespace)
    except RuntimeError:
        pytest.skip("temporal not running")
    result = await client.execute_workflow(
        PingWorkflow.run, "hi", id=f"ping-{uuid.uuid4()}", task_queue=s.temporal_task_queue
    )
    assert result == "pong: hi"
