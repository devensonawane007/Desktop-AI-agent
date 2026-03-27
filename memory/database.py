"""
JARVIS Memory Database
SQLite-based conversation and command history storage.
"""

import os
import sqlite3
import json
from datetime import datetime
from typing import Optional
from config import config
from utils.logger import setup_logger

log = setup_logger("memory.database")


class MemoryDB:
    """SQLite storage for conversations, commands, and context."""

    def __init__(self, db_path: str = None):
        self.db_path = db_path or config.db_path
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self._init_db()

    def _init_db(self):
        """Initialize the database schema."""
        with self._connect() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS conversations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    timestamp TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS commands (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    action TEXT NOT NULL,
                    target TEXT,
                    parameters TEXT,
                    success INTEGER,
                    result_message TEXT,
                    timestamp TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS context (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_conv_timestamp
                    ON conversations(timestamp);
                CREATE INDEX IF NOT EXISTS idx_cmd_action
                    ON commands(action);
            """)
            log.info(f"Database initialized: {self.db_path}")

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    # --- Conversation Messages ---

    def save_message(self, role: str, content: str):
        """Save a conversation message."""
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO conversations (role, content, timestamp) VALUES (?, ?, ?)",
                (role, content, datetime.now().isoformat())
            )

    def get_recent_messages(self, limit: int = 20) -> list[dict]:
        """Get the most recent conversation messages."""
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT role, content, timestamp FROM conversations "
                "ORDER BY id DESC LIMIT ?",
                (limit,)
            ).fetchall()
        return [
            {"role": r[0], "content": r[1], "timestamp": r[2]}
            for r in reversed(rows)
        ]

    def search_messages(self, query: str, limit: int = 10) -> list[dict]:
        """Search messages by keyword."""
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT role, content, timestamp FROM conversations "
                "WHERE content LIKE ? ORDER BY id DESC LIMIT ?",
                (f"%{query}%", limit)
            ).fetchall()
        return [
            {"role": r[0], "content": r[1], "timestamp": r[2]}
            for r in rows
        ]

    # --- Command History ---

    def save_command(self, action: str, target: str, parameters: dict,
                     success: bool, result_message: str):
        """Save an executed command."""
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO commands (action, target, parameters, success, "
                "result_message, timestamp) VALUES (?, ?, ?, ?, ?, ?)",
                (action, target, json.dumps(parameters), int(success),
                 result_message, datetime.now().isoformat())
            )

    def get_recent_commands(self, limit: int = 10) -> list[dict]:
        """Get recent command history."""
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT action, target, parameters, success, result_message, "
                "timestamp FROM commands ORDER BY id DESC LIMIT ?",
                (limit,)
            ).fetchall()
        return [
            {
                "action": r[0], "target": r[1],
                "parameters": json.loads(r[2]) if r[2] else {},
                "success": bool(r[3]), "result": r[4], "timestamp": r[5]
            }
            for r in reversed(rows)
        ]

    # --- Context Store ---

    def set_context(self, key: str, value: str):
        """Set a context key-value pair."""
        with self._connect() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO context (key, value, updated_at) "
                "VALUES (?, ?, ?)",
                (key, value, datetime.now().isoformat())
            )

    def get_context(self, key: str) -> Optional[str]:
        """Get a context value by key."""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT value FROM context WHERE key = ?", (key,)
            ).fetchone()
        return row[0] if row else None

    def clear_all(self):
        """Clear all stored data (use with caution)."""
        with self._connect() as conn:
            conn.executescript("""
                DELETE FROM conversations;
                DELETE FROM commands;
                DELETE FROM context;
            """)
        log.warning("All memory cleared!")


# Global memory instance
memory_db = MemoryDB()
