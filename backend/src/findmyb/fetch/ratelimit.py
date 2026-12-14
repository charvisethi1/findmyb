"""Per-domain rate limiting shared by every worker process (Redis-backed).

Each call atomically *reserves* the next free slot for the domain and returns how long
the caller must sleep before using it. Concurrent workers therefore queue up behind one
another instead of each getting their own 1 req/s budget.
"""

from __future__ import annotations

import asyncio
from typing import Any

# KEYS[1] = slot key. ARGV[1] = interval in ms. Returns ms to wait.
_RESERVE_LUA = """
local t = redis.call('TIME')
local now = tonumber(t[1]) * 1000 + math.floor(tonumber(t[2]) / 1000)
local interval = tonumber(ARGV[1])
local next_free = tonumber(redis.call('GET', KEYS[1]) or '0')
local slot = math.max(now, next_free)
redis.call('SET', KEYS[1], slot + interval, 'PX', (slot + interval - now) + 60000)
return slot - now
"""


class DomainRateLimiter:
    def __init__(self, redis: Any, key_prefix: str = "rl:") -> None:
        self._redis = redis
        self._prefix = key_prefix

    async def reserve(self, domain: str, interval_s: float) -> float:
        """Reserve a slot and return the seconds to wait before using it."""
        wait_ms = await self._redis.eval(_RESERVE_LUA, 1, f"{self._prefix}{domain}", str(int(interval_s * 1000)))
        return max(0, int(str(wait_ms))) / 1000.0

    async def acquire(self, domain: str, interval_s: float) -> None:
        wait = await self.reserve(domain, interval_s)
        if wait > 0:
            await asyncio.sleep(wait)
