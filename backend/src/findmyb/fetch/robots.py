"""robots.txt handling with a shared Redis cache (24h)."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any
from urllib.parse import urlsplit

from protego import Protego

ROBOTS_TTL_S = 24 * 3600


# Downloads robots.txt for an origin; returns (status, body).
RobotsDownloader = Callable[[str], Awaitable[tuple[int, str]]]


class RobotsPolicy:
    def __init__(self, cache: Any, user_agent: str, download: RobotsDownloader) -> None:
        self._cache = cache
        self._ua = user_agent
        self._download = download

    async def _rules(self, url: str) -> Protego:
        parts = urlsplit(url)
        origin = f"{parts.scheme}://{parts.netloc}"
        key = f"robots:{origin}"
        cached = await self._cache.get(key)
        if cached is None:
            status, body = await self._download(f"{origin}/robots.txt")
            # RFC 9309: 4xx => no restrictions; 5xx/unreachable => assume full disallow for now.
            if 400 <= status < 500:
                body = ""
            elif status >= 500 or status == 0:
                body = "User-agent: *\nDisallow: /"
            await self._cache.set(key, body, ex=ROBOTS_TTL_S if status < 500 else 600)
            text = body
        else:
            text = cached.decode() if isinstance(cached, bytes) else cached
        return Protego.parse(text)

    async def allowed(self, url: str) -> bool:
        return bool((await self._rules(url)).can_fetch(url, self._ua))

    async def crawl_delay(self, url: str) -> float | None:
        delay = (await self._rules(url)).crawl_delay(self._ua)
        return float(delay) if delay is not None else None

    async def sitemaps(self, url: str) -> list[str]:
        return list((await self._rules(url)).sitemaps)
