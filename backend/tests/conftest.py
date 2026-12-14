"""Shared fixtures. DB tests use a throwaway `findmyb_test` database on the compose Postgres."""

from __future__ import annotations

import asyncio
import os
import subprocess
import sys
from collections.abc import AsyncIterator
from pathlib import Path

import asyncpg
import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

ADMIN_DSN = os.environ.get("TEST_PG_ADMIN_DSN", "postgresql://findmyb:findmyb@localhost:5432/postgres")
TEST_DB = "findmyb_test"
TEST_URL = f"postgresql+asyncpg://findmyb:findmyb@localhost:5432/{TEST_DB}"
BACKEND = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
async def db_url() -> AsyncIterator[str]:
    try:
        conn = await asyncpg.connect(ADMIN_DSN, timeout=3)
    except (OSError, asyncpg.PostgresError) as exc:
        pytest.skip(f"Postgres not reachable ({exc}); run `make up`")
    try:
        await conn.execute(f'DROP DATABASE IF EXISTS "{TEST_DB}" WITH (FORCE)')
        await conn.execute(f'CREATE DATABASE "{TEST_DB}"')
    finally:
        await conn.close()
    # alembic's env.py calls asyncio.run(), so it must run outside this event loop.
    await asyncio.to_thread(
        subprocess.run,
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=BACKEND,
        env={**os.environ, "DATABASE_URL": TEST_URL},
        check=True,
        capture_output=True,
    )
    yield TEST_URL


@pytest.fixture
async def sessionmaker(db_url: str) -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    engine = create_async_engine(db_url)
    async with engine.begin() as conn:  # isolate tests: wipe data, keep schema
        await conn.exec_driver_sql(
            "TRUNCATE businesses, business_sources, crawl_runs, crawl_urls, categories, users RESTART IDENTITY CASCADE"
        )
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()
