"""Long-lived dependencies shared by activities in one worker process."""

from __future__ import annotations

from dataclasses import dataclass

from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from findmyb.config import Settings
from findmyb.db.session import get_sessionmaker
from findmyb.fetch.client import PoliteFetcher
from findmyb.fetch.ratelimit import DomainRateLimiter
from findmyb.sources.osm.overpass import OverpassSource


@dataclass
class Deps:
    settings: Settings
    redis: Redis
    sessionmaker: async_sessionmaker[AsyncSession]
    fetcher: PoliteFetcher
    overpass: OverpassSource

    async def aclose(self) -> None:
        await self.fetcher.aclose()
        await self.redis.aclose()


def build_deps(settings: Settings) -> Deps:
    redis: Redis = Redis.from_url(settings.redis_url)
    fetcher = PoliteFetcher(settings, DomainRateLimiter(redis), redis)
    return Deps(
        settings=settings,
        redis=redis,
        sessionmaker=get_sessionmaker(),
        fetcher=fetcher,
        overpass=OverpassSource(fetcher, settings.overpass_url),
    )
