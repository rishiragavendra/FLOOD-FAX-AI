"""Shared async HTTP access for every upstream provider.

Three things matter here and nothing else: a single connection pool, polite
retries with backoff (public geodata endpoints rate-limit aggressively), and a
process-local TTL cache so that re-running an analysis for the same
neighbourhood does not hammer OpenStreetMap.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import time
from typing import Any

import httpx

from app.core.config import get_settings
from app.core.errors import UpstreamUnavailable

logger = logging.getLogger(__name__)

_client: httpx.AsyncClient | None = None
_cache: dict[str, tuple[float, Any]] = {}
_locks: dict[str, asyncio.Lock] = {}


def _cache_key(*parts: Any) -> str:
    raw = json.dumps(parts, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode()).hexdigest()


async def get_client() -> httpx.AsyncClient:
    global _client
    if _client is None or _client.is_closed:
        settings = get_settings()
        _client = httpx.AsyncClient(
            timeout=httpx.Timeout(settings.upstream_timeout_seconds),
            headers={"User-Agent": settings.user_agent, "Accept": "application/json"},
            follow_redirects=True,
            limits=httpx.Limits(max_connections=20, max_keepalive_connections=10),
        )
    return _client


async def close_client() -> None:
    global _client
    if _client is not None and not _client.is_closed:
        await _client.aclose()
    _client = None


def cache_get(key: str) -> Any | None:
    hit = _cache.get(key)
    if not hit:
        return None
    expires_at, value = hit
    if expires_at < time.time():
        _cache.pop(key, None)
        return None
    return value


def cache_set(key: str, value: Any, ttl: int | None = None) -> None:
    ttl = ttl if ttl is not None else get_settings().cache_ttl_seconds
    _cache[key] = (time.time() + ttl, value)


def cache_clear() -> None:
    _cache.clear()


async def request_json(
    method: str,
    url: str,
    *,
    params: dict[str, Any] | None = None,
    data: str | None = None,
    headers: dict[str, str] | None = None,
    provider: str = "upstream",
    attempts: int = 3,
    use_cache: bool = True,
    ttl: int | None = None,
) -> Any:
    """Perform a JSON request with caching, retries and a typed failure mode."""

    key = _cache_key(method, url, params, data)
    if use_cache:
        cached = cache_get(key)
        if cached is not None:
            return cached

    lock = _locks.setdefault(key, asyncio.Lock())
    async with lock:
        if use_cache:
            cached = cache_get(key)
            if cached is not None:
                return cached

        client = await get_client()
        last_error: Exception | None = None
        for attempt in range(1, attempts + 1):
            try:
                response = await client.request(
                    method, url, params=params, content=data, headers=headers
                )
                if response.status_code in (429, 502, 503, 504):
                    raise httpx.HTTPStatusError(
                        f"{provider} returned {response.status_code}",
                        request=response.request,
                        response=response,
                    )
                response.raise_for_status()
                payload = response.json()
                if use_cache:
                    cache_set(key, payload, ttl)
                return payload
            except (httpx.HTTPError, ValueError) as exc:  # ValueError = bad JSON
                last_error = exc
                if attempt == attempts:
                    break
                backoff = min(2 ** attempt, 8) + attempt * 0.25
                logger.warning(
                    "%s attempt %s/%s failed (%s); retrying in %.1fs",
                    provider, attempt, attempts, exc, backoff,
                )
                await asyncio.sleep(backoff)

        raise UpstreamUnavailable(
            f"{provider} did not return usable data after {attempts} attempts.",
            context={"url": url, "error": str(last_error)},
        )
