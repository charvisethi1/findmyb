"""PoliteFetcher: the only way any part of the system talks to the outside web.

Guarantees, in order, for every request:
1. robots.txt is honoured for web pages (official APIs opt out explicitly, see D-012);
2. one shared per-domain rate limit (max of our rate and the site's Crawl-delay);
3. conditional GET when we hold an ETag / Last-Modified;
4. exponential backoff with jitter on 429 / 5xx / network errors (Retry-After honoured);
5. response bodies are capped at `crawler_max_bytes`.
"""

from __future__ import annotations

import asyncio
import random
import time
from dataclasses import dataclass, field
from email.utils import parsedate_to_datetime
from typing import Any
from urllib.parse import urlsplit

import httpx

from findmyb.config import Settings
from findmyb.fetch.ratelimit import DomainRateLimiter
from findmyb.fetch.robots import RobotsPolicy
from findmyb.logging import get_logger
from findmyb.metrics import FETCH_REQUESTS

log = get_logger(__name__)

RETRY_STATUSES = frozenset({429, 500, 502, 503, 504})
MAX_BACKOFF_S = 120.0


class RobotsDisallowedError(Exception):
    """The URL is disallowed for our user agent by robots.txt."""


class FetchError(Exception):
    """Retries exhausted, or a non-retryable network failure."""

    def __init__(self, url: str, message: str, status: int | None = None) -> None:
        super().__init__(f"{url}: {message}")
        self.url = url
        self.status = status


@dataclass(frozen=True)
class FetchResult:
    url: str
    final_url: str
    status: int
    headers: dict[str, str] = field(default_factory=dict)
    content: bytes = b""
    truncated: bool = False
    elapsed_s: float = 0.0

    @property
    def not_modified(self) -> bool:
        return self.status == 304

    @property
    def etag(self) -> str | None:
        return self.headers.get("etag")

    @property
    def last_modified(self) -> str | None:
        return self.headers.get("last-modified")

    @property
    def text(self) -> str:
        charset = "utf-8"
        ctype = self.headers.get("content-type", "")
        if "charset=" in ctype:
            charset = ctype.split("charset=")[-1].split(";")[0].strip() or "utf-8"
        try:
            return self.content.decode(charset, errors="replace")
        except LookupError:
            return self.content.decode("utf-8", errors="replace")


def domain_of(url: str) -> str:
    host = (urlsplit(url).hostname or "").lower()
    return host.removeprefix("www.")


def _retry_after_s(value: str | None) -> float | None:
    if not value:
        return None
    try:
        return float(value)
    except ValueError:
        try:
            return max(0.0, parsedate_to_datetime(value).timestamp() - time.time())
        except (TypeError, ValueError):
            return None


def backoff_delay(attempt: int, base_s: float = 1.0, retry_after: float | None = None) -> float:
    """Seconds to wait before retry number `attempt` (1-based)."""
    if retry_after is not None:
        return min(retry_after, MAX_BACKOFF_S)
    exp = base_s * (2 ** (attempt - 1))
    return float(min(exp + random.uniform(0, exp / 2), MAX_BACKOFF_S))  # noqa: S311 - jitter, not crypto


class PoliteFetcher:
    def __init__(
        self,
        settings: Settings,
        limiter: DomainRateLimiter,
        robots_cache: Any,
        client: httpx.AsyncClient | None = None,
        sleep: Any = asyncio.sleep,
    ) -> None:
        self._s = settings
        self._limiter = limiter
        self._sleep = sleep
        self._client = client or httpx.AsyncClient(
            headers={"User-Agent": settings.crawler_user_agent, "Accept-Language": "en-IN,en;q=0.9,hi;q=0.8"},
            timeout=settings.crawler_timeout_s,
            follow_redirects=True,
            max_redirects=5,
        )
        self.robots = RobotsPolicy(robots_cache, settings.crawler_user_agent, self._download_robots)

    async def aclose(self) -> None:
        await self._client.aclose()

    async def _download_robots(self, robots_url: str) -> tuple[int, str]:
        await self._limiter.acquire(domain_of(robots_url), 1.0 / self._s.crawler_rate_per_domain)
        try:
            resp = await self._client.get(robots_url)
        except httpx.HTTPError:
            return 0, ""
        return resp.status_code, resp.text[:500_000]

    async def _interval_for(self, url: str, respect_robots: bool) -> float:
        interval = 1.0 / self._s.crawler_rate_per_domain
        if respect_robots:
            delay = await self.robots.crawl_delay(url)
            if delay:
                interval = max(interval, min(delay, 60.0))
        return interval

    async def fetch(
        self,
        url: str,
        *,
        method: str = "GET",
        data: dict[str, str] | None = None,
        etag: str | None = None,
        last_modified: str | None = None,
        respect_robots: bool = True,
        min_interval_s: float | None = None,
        timeout_s: float | None = None,
        backoff_base_s: float = 1.0,
    ) -> FetchResult:
        if respect_robots and not await self.robots.allowed(url):
            FETCH_REQUESTS.labels(outcome="robots_disallowed").inc()
            raise RobotsDisallowedError(url)

        headers: dict[str, str] = {}
        if etag:
            headers["If-None-Match"] = etag
        if last_modified:
            headers["If-Modified-Since"] = last_modified

        domain = domain_of(url)
        interval = await self._interval_for(url, respect_robots)
        if min_interval_s:
            interval = max(interval, min_interval_s)

        last_error = "unknown"
        last_status: int | None = None
        for attempt in range(1, self._s.crawler_max_retries + 2):
            await self._limiter.acquire(domain, interval)
            started = time.monotonic()
            try:
                result = await self._send(url, method, headers, data, timeout_s)
            except httpx.HTTPError as exc:
                last_error, last_status, retry_after = f"{type(exc).__name__}: {exc}", None, None
            else:
                if result.status not in RETRY_STATUSES:
                    FETCH_REQUESTS.labels(outcome=str(result.status // 100) + "xx").inc()
                    return FetchResult(
                        url=url,
                        final_url=result.final_url,
                        status=result.status,
                        headers=result.headers,
                        content=result.content,
                        truncated=result.truncated,
                        elapsed_s=time.monotonic() - started,
                    )
                last_error, last_status = f"HTTP {result.status}", result.status
                retry_after = _retry_after_s(result.headers.get("retry-after"))

            if attempt > self._s.crawler_max_retries:
                break
            delay = backoff_delay(attempt, base_s=backoff_base_s, retry_after=retry_after)
            FETCH_REQUESTS.labels(outcome="retry").inc()
            log.info("fetch_retry", url=url, attempt=attempt, error=last_error, delay_s=round(delay, 2))
            await self._sleep(delay)

        FETCH_REQUESTS.labels(outcome="failed").inc()
        raise FetchError(url, f"gave up after retries: {last_error}", last_status)

    async def _send(
        self,
        url: str,
        method: str,
        headers: dict[str, str],
        data: dict[str, str] | None,
        timeout_s: float | None,
    ) -> FetchResult:
        timeout = httpx.Timeout(timeout_s) if timeout_s else httpx.USE_CLIENT_DEFAULT
        async with self._client.stream(method, url, headers=headers, data=data, timeout=timeout) as resp:
            chunks: list[bytes] = []
            size = 0
            truncated = False
            async for chunk in resp.aiter_bytes():
                size += len(chunk)
                if size > self._s.crawler_max_bytes:
                    truncated = True
                    break
                chunks.append(chunk)
            return FetchResult(
                url=url,
                final_url=str(resp.url),
                status=resp.status_code,
                headers={k.lower(): v for k, v in resp.headers.items()},
                content=b"".join(chunks),
                truncated=truncated,
            )
