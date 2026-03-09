"""In-process async event bus for inter-agent communication.

In production this would be backed by Redis Streams; here we use
asyncio primitives for simplicity and testability.
"""

from __future__ import annotations

import asyncio
from collections import defaultdict
from typing import Any, Awaitable, Callable

import structlog

from .event_types import AgentEvent, EventType

logger = structlog.get_logger()

EventHandler = Callable[[AgentEvent], Awaitable[None]]


class EventBus:
    """Publish/subscribe event bus for agent coordination.

    Thread-safe within a single asyncio event loop. Handlers are invoked
    concurrently via ``asyncio.gather`` when an event is published.
    """

    def __init__(self) -> None:
        self._subscribers: dict[EventType, list[EventHandler]] = defaultdict(list)
        self._global_subscribers: list[EventHandler] = []
        self._history: list[AgentEvent] = []
        self._max_history: int = 1000
        self._lock = asyncio.Lock()

    def subscribe(self, event_type: EventType, handler: EventHandler) -> None:
        """Register a handler for a specific event type."""
        self._subscribers[event_type].append(handler)
        logger.debug("event_subscribed", event_type=event_type, handler=handler.__qualname__)

    def subscribe_all(self, handler: EventHandler) -> None:
        """Register a handler that receives every event."""
        self._global_subscribers.append(handler)

    def unsubscribe(self, event_type: EventType, handler: EventHandler) -> None:
        """Remove a previously registered handler."""
        handlers = self._subscribers.get(event_type, [])
        if handler in handlers:
            handlers.remove(handler)

    async def publish(self, event: AgentEvent) -> None:
        """Broadcast an event to all matching subscribers."""
        async with self._lock:
            self._history.append(event)
            if len(self._history) > self._max_history:
                self._history = self._history[-self._max_history:]

        handlers = list(self._subscribers.get(event.event_type, []))
        handlers.extend(self._global_subscribers)

        if not handlers:
            logger.debug("event_no_handlers", event_type=event.event_type)
            return

        logger.info(
            "event_published",
            event_type=event.event_type,
            event_id=event.event_id,
            handler_count=len(handlers),
        )

        results = await asyncio.gather(
            *(h(event) for h in handlers),
            return_exceptions=True,
        )
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(
                    "event_handler_error",
                    event_type=event.event_type,
                    handler=handlers[i].__qualname__,
                    error=str(result),
                )

    async def get_history(
        self,
        event_type: EventType | None = None,
        limit: int = 50,
    ) -> list[AgentEvent]:
        """Retrieve recent events, optionally filtered by type."""
        async with self._lock:
            if event_type is None:
                return list(reversed(self._history[-limit:]))
            filtered = [e for e in self._history if e.event_type == event_type]
            return list(reversed(filtered[-limit:]))

    async def clear(self) -> None:
        """Remove all history and subscribers (useful in tests)."""
        async with self._lock:
            self._history.clear()
        self._subscribers.clear()
        self._global_subscribers.clear()
