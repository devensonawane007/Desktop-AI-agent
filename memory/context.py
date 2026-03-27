"""
JARVIS Context Manager
Provides context-aware conversation recall and summarization.
"""

from memory.database import memory_db
from utils.logger import setup_logger

log = setup_logger("memory.context")


class ContextManager:
    """Manages conversation context for the AI engine."""

    def __init__(self, max_messages: int = 10):
        self.max_messages = max_messages

    def get_context_messages(self) -> list[dict]:
        """Get recent messages for AI context window."""
        messages = memory_db.get_recent_messages(limit=self.max_messages)
        return [
            {"role": m["role"], "content": m["content"]}
            for m in messages
        ]

    def save_exchange(self, user_input: str, assistant_response: str):
        """Save a user-assistant exchange."""
        memory_db.save_message("user", user_input)
        memory_db.save_message("assistant", assistant_response)

    def save_command_result(self, action: str, target: str,
                            parameters: dict, success: bool, message: str):
        """Save a command execution result."""
        memory_db.save_command(action, target, parameters, success, message)

    def recall(self, keyword: str) -> list[dict]:
        """Search past conversations by keyword."""
        return memory_db.search_messages(keyword, limit=5)

    def get_summary(self) -> str:
        """Get a brief summary of recent activity."""
        messages = memory_db.get_recent_messages(limit=5)
        commands = memory_db.get_recent_commands(limit=5)

        summary_parts = []
        if messages:
            last_msg = messages[-1]
            summary_parts.append(
                f"Last message: {last_msg['role']}: {last_msg['content'][:100]}"
            )
        if commands:
            last_cmd = commands[-1]
            status = "✓" if last_cmd["success"] else "✗"
            summary_parts.append(
                f"Last command: {status} {last_cmd['action']} → {last_cmd.get('target', '')}"
            )

        return " | ".join(summary_parts) if summary_parts else "No recent activity."

    def set_preference(self, key: str, value: str):
        """Store a user preference."""
        memory_db.set_context(f"pref:{key}", value)

    def get_preference(self, key: str, default: str = "") -> str:
        """Retrieve a user preference."""
        return memory_db.get_context(f"pref:{key}") or default


# Global context manager
context_manager = ContextManager()
