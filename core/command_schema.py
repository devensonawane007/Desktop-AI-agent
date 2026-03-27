"""
JARVIS Command Schema
Defines the structured command format and action registry.
"""

from dataclasses import dataclass, field, asdict
from typing import Any, Optional, Callable
from utils.logger import setup_logger

log = setup_logger("core.command_schema")


@dataclass
class Command:
    """Structured command representation.
    
    All AI-generated actions must be expressed as Command objects:
    {
        "action": "open_application",
        "target": "calculator",
        "parameters": {}
    }
    """
    action: str
    target: str = ""
    parameters: dict[str, Any] = field(default_factory=dict)
    requires_confirmation: bool = False
    raw_response: str = ""

    def to_dict(self) -> dict:
        return {
            "action": self.action,
            "target": self.target,
            "parameters": self.parameters
        }

    @classmethod
    def from_dict(cls, data: dict) -> Optional["Command"]:
        """Create Command from dict, returns None if invalid."""
        try:
            action = data.get("action", "").strip()
            if not action:
                return None
            return cls(
                action=action,
                target=data.get("target", ""),
                parameters=data.get("parameters", {})
            )
        except Exception as e:
            log.error(f"Failed to parse command dict: {e}")
            return None


@dataclass
class CommandResult:
    """Result of executing a command."""
    success: bool
    message: str
    data: Any = None

    def to_dict(self) -> dict:
        return {
            "success": self.success,
            "message": self.message,
            "data": self.data
        }


class CommandRegistry:
    """Registry mapping action names to executor functions."""

    def __init__(self):
        self._handlers: dict[str, Callable] = {}
        self._descriptions: dict[str, str] = {}

    def register(self, action: str, handler: Callable, description: str = ""):
        """Register a handler function for an action."""
        self._handlers[action] = handler
        self._descriptions[action] = description
        log.debug(f"Registered action: '{action}' -> {handler.__qualname__}")

    def get_handler(self, action: str) -> Optional[Callable]:
        """Get the handler for an action."""
        return self._handlers.get(action)

    def has_action(self, action: str) -> bool:
        """Check if an action is registered."""
        return action in self._handlers

    def list_actions(self) -> list[dict]:
        """List all registered actions with descriptions."""
        return [
            {"action": name, "description": desc}
            for name, desc in self._descriptions.items()
        ]

    @property
    def action_names(self) -> list[str]:
        return list(self._handlers.keys())


# Global command registry
command_registry = CommandRegistry()
