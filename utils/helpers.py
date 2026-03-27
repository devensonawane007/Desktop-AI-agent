"""
JARVIS Helpers
Shared utility functions used across all modules.
"""

import json
import re
from datetime import datetime
from typing import Optional


def safe_json_parse(text: str) -> Optional[dict]:
    """Attempt to parse JSON from text, extracting from markdown code blocks if needed."""
    if not text:
        return None

    # Try direct parse first
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Try extracting JSON from markdown code block
    match = re.search(r"```(?:json)?\s*\n?(.*?)\n?\s*```", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1).strip())
        except json.JSONDecodeError:
            pass

    # Try finding JSON object pattern
    match = re.search(r"\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            pass

    return None


def timestamp() -> str:
    """Return current ISO timestamp."""
    return datetime.now().isoformat()


def truncate(text: str, max_length: int = 200) -> str:
    """Truncate text with ellipsis."""
    if len(text) <= max_length:
        return text
    return text[:max_length - 3] + "..."


def sanitize_path(path: str) -> str:
    """Remove potentially dangerous path components."""
    # Remove path traversal attempts
    cleaned = path.replace("..", "").replace("~", "")
    # Remove null bytes
    cleaned = cleaned.replace("\x00", "")
    return cleaned.strip()


def format_size(size_bytes: int) -> str:
    """Format byte size to human-readable string."""
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if size_bytes < 1024.0:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.1f} PB"
