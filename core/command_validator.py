"""
JARVIS Command Validator
Safety and validation layer for all commands before execution.
"""

import os
import re
from typing import Optional
from config import config
from core.command_schema import Command
from utils.logger import setup_logger
from utils.helpers import sanitize_path

log = setup_logger("core.validator")


class CommandValidator:
    """Validates and sanitizes commands for safe execution."""

    def __init__(self):
        self._confirmation_actions = set(config.security.require_confirmation)
        self._blocked_actions = set(config.security.blocked_actions)
        self._allowed_roots = [os.path.normpath(p) for p in config.security.allowed_file_roots]

        # Dangerous patterns in targets / parameters
        self._dangerous_patterns = [
            r"(?i)system32",
            r"(?i)windows[\\/]system",
            r"(?i)format\s+[a-z]:",
            r"(?i)del\s+/[sfq]",
            r"(?i)rm\s+-rf",
            r"(?i)reg\s+(delete|add)",
            r"(?i)net\s+user",
            r"(?i)netsh\s+firewall",
        ]

    def validate(self, command: Command) -> tuple[bool, str]:
        """
        Validate a command. Returns (is_valid, reason).
        If is_valid is False, the command should not be executed.
        """
        # Check for blocked actions
        if command.action in self._blocked_actions:
            reason = f"Action '{command.action}' is blocked for safety reasons."
            log.warning(f"BLOCKED: {reason}")
            return False, reason

        # Scan for dangerous patterns in target and parameters
        content_to_scan = command.target + " " + str(command.parameters)
        for pattern in self._dangerous_patterns:
            if re.search(pattern, content_to_scan):
                reason = f"Command contains dangerous pattern: {pattern}"
                log.warning(f"BLOCKED: {reason}")
                return False, reason

        # Validate file paths if present
        path_keys = ["path", "source", "destination", "file", "folder", "directory"]
        for key in path_keys:
            path_val = command.parameters.get(key, "")
            if path_val:
                valid, reason = self._validate_path(path_val)
                if not valid:
                    return False, reason

        return True, "OK"

    def needs_confirmation(self, command: Command) -> bool:
        """Check if a command requires user confirmation before execution."""
        return command.action in self._confirmation_actions

    def _validate_path(self, path: str) -> tuple[bool, str]:
        """Validate that a file path is within allowed roots."""
        cleaned = sanitize_path(path)
        normalized = os.path.normpath(os.path.abspath(cleaned))

        # Check that path is under an allowed root
        is_allowed = any(
            normalized.startswith(root) for root in self._allowed_roots
        )

        if not is_allowed:
            return False, f"Path '{path}' is outside allowed directories."

        return True, "OK"

    def sanitize_command(self, command: Command) -> Command:
        """Sanitize command fields to remove dangerous content."""
        command.target = sanitize_path(command.target) if command.target else ""

        # Sanitize path parameters
        path_keys = ["path", "source", "destination", "file", "folder", "directory"]
        for key in path_keys:
            if key in command.parameters and isinstance(command.parameters[key], str):
                command.parameters[key] = sanitize_path(command.parameters[key])

        return command


# Global validator instance
command_validator = CommandValidator()
