"""
JARVIS Event Bus
Simple publish/subscribe event system for inter-module communication.
"""

import asyncio
from collections import defaultdict
from typing import Any, Callable, Coroutine
from utils.logger import setup_logger

log = setup_logger("core.event_bus")


class EventBus:
    """Lightweight async event bus for decoupled module communication."""

    def __init__(self):
        self._subscribers: dict[str, list[Callable]] = defaultdict(list)
        self._lock = asyncio.Lock()

    def subscribe(self, event: str, callback: Callable[..., Coroutine]):
        """Register an async callback for an event type."""
        self._subscribers[event].append(callback)
        log.debug(f"Subscribed {callback.__qualname__} to '{event}'")

    def unsubscribe(self, event: str, callback: Callable):
        """Remove a callback from an event type."""
        if callback in self._subscribers[event]:
            self._subscribers[event].remove(callback)
            log.debug(f"Unsubscribed {callback.__qualname__} from '{event}'")

    async def publish(self, event: str, data: Any = None):
        """Publish an event to all subscribers."""
        handlers = self._subscribers.get(event, [])
        if not handlers:
            log.debug(f"No handlers for event '{event}'")
            return

        log.debug(f"Publishing '{event}' to {len(handlers)} handler(s)")
        for handler in handlers:
            try:
                if asyncio.iscoroutinefunction(handler):
                    await handler(data)
                else:
                    handler(data)
            except Exception as e:
                log.error(f"Error in handler {handler.__qualname__} for '{event}': {e}")

    def publish_sync(self, event: str, data: Any = None):
        """Publish from synchronous context by scheduling on the event loop."""
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(self.publish(event, data))
        except RuntimeError:
            # No running loop, run synchronously
            asyncio.run(self.publish(event, data))


# Global event bus instance
event_bus = EventBus()

# Event name constants
class Events:
    USER_TEXT_INPUT = "user_text_input"
    USER_VOICE_INPUT = "user_voice_input"
    AI_RESPONSE = "ai_response"
    COMMAND_READY = "command_ready"
    COMMAND_RESULT = "command_result"
    SPEECH_OUTPUT = "speech_output"
    STATUS_UPDATE = "status_update"
    WAKE_WORD_DETECTED = "wake_word_detected"
    ERROR = "error"
