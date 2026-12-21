"""Dependency health probes, shared by the API `/health` endpoint and the CLI."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable

import httpx
from redis.asyncio import Redis
from sqlalchemy import text
from temporalio.client import Client

from findmyb.config import Settings
from findmyb.db.session import get_engine

Probe = Callable[[Settings], Awaitable[None]]


async def _postgres(_: Settings) -> None:
    async with get_engine().connect() as conn:
        exts = set((await conn.execute(text("SELECT extname FROM pg_extension"))).scalars())
    missing = {"vector", "postgis"} - exts
    if missing:
        raise RuntimeError(f"missing extensions: {sorted(missing)}")


async def _redis(s: Settings) -> None:
    client: Redis = Redis.from_url(s.redis_url)
    try:
        await client.ping()
    finally:
        await client.aclose()


async def _http_ok(url: str) -> None:
    async with httpx.AsyncClient(timeout=3.0) as client:
        (await client.get(url)).raise_for_status()


async def _meilisearch(s: Settings) -> None:
    await _http_ok(f"{s.meili_url}/health")


async def _objectstore(s: Settings) -> None:
    await _http_ok(f"{s.s3_endpoint_url}/healthz")


async def _temporal(s: Settings) -> None:
    client = await Client.connect(s.temporal_address, namespace=s.temporal_namespace)
    await client.service_client.check_health()


PROBES: dict[str, Probe] = {
    "postgres": _postgres,
    "redis": _redis,
    "meilisearch": _meilisearch,
    "objectstore": _objectstore,
    "temporal": _temporal,
}


# Postgres is always required; the rest can be switched off (Settings.enabled).
OPTIONAL = frozenset({"redis", "meilisearch", "objectstore", "temporal"})
DISABLED = "disabled"


async def check_all(settings: Settings, timeout_s: float = 5.0) -> dict[str, str]:
    """Probe every dependency. Switched-off services report "disabled" and count as healthy."""

    async def run(name: str, probe: Probe) -> tuple[str, str]:
        if name in OPTIONAL and not settings.enabled(name):
            return name, DISABLED
        try:
            await asyncio.wait_for(probe(settings), timeout=timeout_s)
            return name, "ok"
        except Exception as exc:  # noqa: BLE001 - report any failure as unhealthy
            return name, f"error: {type(exc).__name__}: {exc}"[:300]

    results = await asyncio.gather(*(run(n, p) for n, p in PROBES.items()))
    return dict(results)
