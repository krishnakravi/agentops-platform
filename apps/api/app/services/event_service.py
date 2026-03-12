"""SSE event broadcasting service."""

import asyncio
import json
import logging
from collections.abc import AsyncGenerator
from datetime import UTC, datetime

logger = logging.getLogger("agentops.events")


class EventBroadcaster:
    """In-memory pub/sub for SSE events. For production, use Redis pub/sub."""

    def __init__(self) -> None:
        self._subscribers: dict[int, list[asyncio.Queue]] = {}

    def subscribe(self, merchant_id: int) -> asyncio.Queue:
        if merchant_id not in self._subscribers:
            self._subscribers[merchant_id] = []
        queue: asyncio.Queue = asyncio.Queue(maxsize=100)
        self._subscribers[merchant_id].append(queue)
        logger.info(
            "New SSE subscriber for merchant %d (total: %d)",
            merchant_id,
            len(self._subscribers[merchant_id]),
        )
        return queue

    def unsubscribe(self, merchant_id: int, queue: asyncio.Queue) -> None:
        if merchant_id in self._subscribers:
            try:
                self._subscribers[merchant_id].remove(queue)
            except ValueError:
                pass
            if not self._subscribers[merchant_id]:
                del self._subscribers[merchant_id]

    async def publish(self, merchant_id: int, event_type: str, data: dict) -> None:
        message = json.dumps({
            "event": event_type,
            "data": data,
            "timestamp": datetime.now(UTC).isoformat(),
        })
        if merchant_id in self._subscribers:
            for queue in self._subscribers[merchant_id]:
                try:
                    queue.put_nowait(message)
                except asyncio.QueueFull:
                    logger.warning("SSE queue full for merchant %d, dropping message", merchant_id)

    async def event_generator(self, merchant_id: int) -> AsyncGenerator[str, None]:
        queue = self.subscribe(merchant_id)
        try:
            # Send initial heartbeat
            yield json.dumps({"event": "connected", "timestamp": datetime.now(UTC).isoformat()})

            while True:
                try:
                    message = await asyncio.wait_for(queue.get(), timeout=30.0)
                    yield message
                except TimeoutError:
                    # Send heartbeat to keep connection alive
                    yield json.dumps({
                        "event": "heartbeat",
                        "timestamp": datetime.now(UTC).isoformat(),
                    })
        finally:
            self.unsubscribe(merchant_id, queue)


event_broadcaster = EventBroadcaster()
