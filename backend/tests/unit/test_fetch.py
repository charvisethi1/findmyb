import httpx
import pytest
from fakeredis import FakeAsyncRedis

from findmyb.config import Settings
from findmyb.fetch.client import FetchError, PoliteFetcher, RobotsDisallowedError, backoff_delay
from findmyb.fetch.ratelimit import DomainRateLimiter


def _settings(**kw: object) -> Settings:
    return Settings(_env_file=None, crawler_max_retries=3, **kw)  # type: ignore[call-arg, arg-type]


def _fetcher(handler: httpx.MockTransport, sleeps: list[float], **kw: object) -> PoliteFetcher:
    redis = FakeAsyncRedis()
    s = _settings(**kw)

    async def fake_sleep(d: float) -> None:
        sleeps.append(d)

    client = httpx.AsyncClient(transport=handler, headers={"User-Agent": s.crawler_user_agent})
    return PoliteFetcher(s, DomainRateLimiter(redis), redis, client=client, sleep=fake_sleep)


async def test_rate_limiter_spaces_requests_per_domain() -> None:
    limiter = DomainRateLimiter(FakeAsyncRedis())
    waits = [await limiter.reserve("a.in", 1.0) for _ in range(3)]
    assert waits[0] == 0
    assert 0.9 <= waits[1] <= 1.0 and 1.9 <= waits[2] <= 2.0  # queued, not parallel
    assert await limiter.reserve("b.in", 1.0) == 0  # other domains unaffected


async def test_robots_disallow_blocks_fetch() -> None:
    def handler(req: httpx.Request) -> httpx.Response:
        if req.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nDisallow: /private\n")
        return httpx.Response(200, text="ok")

    f = _fetcher(httpx.MockTransport(handler), [])
    assert (await f.fetch("https://shop.in/public")).status == 200
    with pytest.raises(RobotsDisallowedError):
        await f.fetch("https://shop.in/private/x")


async def test_crawl_delay_raises_interval() -> None:
    def handler(req: httpx.Request) -> httpx.Response:
        if req.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nCrawl-delay: 5\n")
        return httpx.Response(200)

    f = _fetcher(httpx.MockTransport(handler), [])
    assert await f._interval_for("https://slow.in/", respect_robots=True) == 5.0


async def test_retries_429_honouring_retry_after_then_succeeds() -> None:
    calls: list[str] = []

    def handler(req: httpx.Request) -> httpx.Response:
        if req.url.path == "/robots.txt":
            return httpx.Response(404)
        calls.append(req.url.path)
        return httpx.Response(429, headers={"Retry-After": "7"}) if len(calls) == 1 else httpx.Response(200)

    sleeps: list[float] = []
    f = _fetcher(httpx.MockTransport(handler), sleeps)
    assert (await f.fetch("https://busy.in/x")).status == 200
    assert 7.0 in sleeps and len(calls) == 2


async def test_gives_up_after_max_retries() -> None:
    def handler(req: httpx.Request) -> httpx.Response:
        return httpx.Response(503)

    f = _fetcher(httpx.MockTransport(handler), [])
    with pytest.raises(FetchError) as exc:
        await f.fetch("https://down.in/x", respect_robots=False)
    assert exc.value.status == 503


async def test_conditional_get_headers_and_304() -> None:
    seen: dict[str, str] = {}

    def handler(req: httpx.Request) -> httpx.Response:
        seen.update(req.headers)
        return httpx.Response(304)

    f = _fetcher(httpx.MockTransport(handler), [])
    res = await f.fetch("https://a.in/", etag='"v1"', last_modified="Mon, 01 Dec 2026 00:00:00 GMT",
                        respect_robots=False)  # fmt: skip
    assert res.not_modified
    assert seen["if-none-match"] == '"v1"' and seen["if-modified-since"].startswith("Mon")


async def test_body_is_capped() -> None:
    f = _fetcher(httpx.MockTransport(lambda r: httpx.Response(200, content=b"x" * 5000)), [], crawler_max_bytes=1000)
    res = await f.fetch("https://big.in/", respect_robots=False)
    assert res.truncated and len(res.content) <= 1000


def test_backoff_grows_and_caps() -> None:
    assert 1 <= backoff_delay(1) <= 1.5
    assert 8 <= backoff_delay(4) <= 12
    assert backoff_delay(20) == 120
