"""Redis connection management and URL cache utilities."""

import redis.asyncio as aioredis
from shortify.app.core.config import settings

redis_client: aioredis.Redis | None = None

# Key prefixes to namespace Redis keys
CACHE_PREFIX = "shortify:url:"  # shortify:url:abc123 → origin
CLICKS_PREFIX = "shortify:clicks:"  # shortify:clicks:abc123 → view count


async def init_redis() -> aioredis.Redis:
    """Called at startup to establish the Redis connection."""
    global redis_client
    redis_client = aioredis.from_url(
        settings.REDIS_URI,
        decode_responses=True,
    )
    await redis_client.ping()
    return redis_client


async def close_redis() -> None:
    """Called at shutdown to close the Redis connection."""
    global redis_client
    if redis_client:
        await redis_client.close()
        redis_client = None


# ---------------------------------------------------------------------------
# Cache helpers — all operations are silent no-ops when cache is disabled
# ---------------------------------------------------------------------------

def _cache_key(ident: str) -> str:
    return f"{CACHE_PREFIX}{ident}"


async def cache_url(ident: str, origin: str, ttl: int | None = None) -> None:
    """Write a URL mapping into the Redis cache."""
    if not redis_client or not settings.REDIS_CACHE_ENABLE:
        return
    effective_ttl = ttl or settings.REDIS_CACHE_TTL
    await redis_client.set(_cache_key(ident), origin, ex=effective_ttl)


async def get_cached_url(ident: str) -> str | None:
    """Look up a URL mapping in the Redis cache.  Returns None on miss."""
    if not redis_client or not settings.REDIS_CACHE_ENABLE:
        return None
    return await redis_client.get(_cache_key(ident))


async def delete_cached_url(ident: str) -> None:
    """Remove a URL mapping from the Redis cache (e.g. on delete)."""
    if not redis_client or not settings.REDIS_CACHE_ENABLE:
        return
    await redis_client.delete(_cache_key(ident))
