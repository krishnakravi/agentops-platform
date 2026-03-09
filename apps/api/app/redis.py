"""Redis async client wrapper."""

import redis.asyncio as aioredis

from app.config import settings


class RedisClient:
    def __init__(self) -> None:
        self._client: aioredis.Redis | None = None

    async def initialize(self) -> None:
        self._client = aioredis.from_url(
            settings.REDIS_URL,
            decode_responses=True,
            max_connections=20,
        )

    @property
    def client(self) -> aioredis.Redis:
        if self._client is None:
            raise RuntimeError("Redis client not initialized. Call initialize() first.")
        return self._client

    async def close(self) -> None:
        if self._client:
            await self._client.close()

    async def publish(self, channel: str, message: str) -> None:
        await self.client.publish(channel, message)

    async def get(self, key: str) -> str | None:
        return await self.client.get(key)

    async def set(self, key: str, value: str, ex: int | None = None) -> None:
        await self.client.set(key, value, ex=ex)

    async def incr(self, key: str) -> int:
        return await self.client.incr(key)

    async def expire(self, key: str, seconds: int) -> None:
        await self.client.expire(key, seconds)

    async def ttl(self, key: str) -> int:
        return await self.client.ttl(key)


redis_client = RedisClient()
