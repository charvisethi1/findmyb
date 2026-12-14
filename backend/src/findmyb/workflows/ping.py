"""Smallest possible workflow: proves worker, Temporal and task queue are wired up."""

from __future__ import annotations

from datetime import timedelta

from temporalio import activity, workflow


@activity.defn
async def ping_activity(message: str) -> str:
    return f"pong: {message}"


@workflow.defn
class PingWorkflow:
    @workflow.run
    async def run(self, message: str) -> str:
        return await workflow.execute_activity(ping_activity, message, start_to_close_timeout=timedelta(seconds=10))
