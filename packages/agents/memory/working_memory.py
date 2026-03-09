"""Redis-backed short-term / working memory for agent sessions.

Stores current task context, cached API responses, and in-flight action
tracking. All values are JSON-serialised and expire automatically.
"""

from __future__ import annotations

import json
from datetime import timedelta
from typing import Any

import structlog

logger = structlog.get_logger()

DEFAULT_TTL = timedelta(hours=1)


class WorkingMemory:
    """Per-session working memory backed by Redis.

    Parameters
    ----------
    redis_client:
        An ``redis.asyncio.Redis`` instance (or compatible fake for tests).
    namespace:
        Key prefix to isolate data between merchants / sessions.
    default_ttl:
        Default time-to-live for cached entries.
    """

    def __init__(
        self,
        redis_client: Any,
        namespace: str = "agentops:wm",
        default_ttl: timedelta = DEFAULT_TTL,
    ) -> None:
        self._redis = redis_client
        self._ns = namespace
        self._ttl = default_ttl

    def _key(self, *parts: str) -> str:
        return ":".join([self._ns, *parts])

    # --- Task context ---

    async def set_task_context(
        self, task_id: str, context: dict[str, Any], ttl: timedelta | None = None
    ) -> None:
        """Store the runtime context for a running task."""
        key = self._key("task", task_id)
        await self._redis.set(key, json.dumps(context, default=str), ex=int((ttl or self._ttl).total_seconds()))
        logger.debug("wm_task_set", task_id=task_id)

    async def get_task_context(self, task_id: str) -> dict[str, Any] | None:
        """Retrieve task context, or ``None`` if expired / missing."""
        raw = await self._redis.get(self._key("task", task_id))
        if raw is None:
            return None
        return json.loads(raw)

    async def delete_task_context(self, task_id: str) -> None:
        await self._redis.delete(self._key("task", task_id))

    # --- API response cache ---

    async def cache_response(
        self, cache_key: str, data: Any, ttl: timedelta | None = None
    ) -> None:
        """Cache an API response with automatic expiry."""
        key = self._key("cache", cache_key)
        await self._redis.set(key, json.dumps(data, default=str), ex=int((ttl or self._ttl).total_seconds()))

    async def get_cached_response(self, cache_key: str) -> Any | None:
        raw = await self._redis.get(self._key("cache", cache_key))
        if raw is None:
            return None
        return json.loads(raw)

    # --- In-flight action tracking ---

    async def track_action(self, action_id: str, data: dict[str, Any]) -> None:
        """Mark an action as in-flight."""
        key = self._key("inflight", action_id)
        await self._redis.set(key, json.dumps(data, default=str), ex=int(timedelta(minutes=30).total_seconds()))

    async def get_inflight_action(self, action_id: str) -> dict[str, Any] | None:
        raw = await self._redis.get(self._key("inflight", action_id))
        if raw is None:
            return None
        return json.loads(raw)

    async def complete_action(self, action_id: str) -> None:
        """Remove an action from in-flight tracking."""
        await self._redis.delete(self._key("inflight", action_id))

    # --- Generic key-value ---

    async def set(self, key: str, value: Any, ttl: timedelta | None = None) -> None:
        full_key = self._key("kv", key)
        await self._redis.set(full_key, json.dumps(value, default=str), ex=int((ttl or self._ttl).total_seconds()))

    async def get(self, key: str) -> Any | None:
        raw = await self._redis.get(self._key("kv", key))
        if raw is None:
            return None
        return json.loads(raw)

    async def delete(self, key: str) -> None:
        await self._redis.delete(self._key("kv", key))
