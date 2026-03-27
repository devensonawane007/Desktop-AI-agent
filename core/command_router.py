"""
JARVIS Command Router
Routes validated commands to the appropriate executor.
"""

import asyncio
from typing import Optional
from core.command_schema import Command, CommandResult, command_registry
from core.command_validator import command_validator
from core.event_bus import event_bus, Events
from utils.logger import setup_logger

log = setup_logger("core.router")

# Callback type for confirmation dialogs
ConfirmationCallback = None  # Set by UI module at startup


class CommandRouter:
    """Routes parsed commands to executors after validation."""

    def __init__(self):
        self._confirmation_callback = None

    def set_confirmation_callback(self, callback):
        """Set the callback function for user confirmation dialogs."""
        self._confirmation_callback = callback

    async def route(self, command: Command) -> CommandResult:
        """Validate and route a command to its executor."""
        log.info(f"Routing command: {command.action} -> {command.target}")

        # 1. Sanitize
        command = command_validator.sanitize_command(command)

        # 2. Validate
        is_valid, reason = command_validator.validate(command)
        if not is_valid:
            log.warning(f"Command rejected: {reason}")
            return CommandResult(
                success=False,
                message=f"Command blocked: {reason}"
            )

        # 3. Check confirmation
        if command_validator.needs_confirmation(command):
            confirmed = await self._request_confirmation(command)
            if not confirmed:
                log.info(f"User declined command: {command.action}")
                return CommandResult(
                    success=False,
                    message="Command cancelled by user."
                )

        # 4. Look up handler
        handler = command_registry.get_handler(command.action)
        if handler is None:
            log.warning(f"No handler for action: {command.action}")
            return CommandResult(
                success=False,
                message=f"Unknown action: '{command.action}'. Available: {command_registry.action_names}"
            )

        # 5. Execute
        try:
            if asyncio.iscoroutinefunction(handler):
                result = await handler(command)
            else:
                result = handler(command)

            if not isinstance(result, CommandResult):
                result = CommandResult(success=True, message=str(result))

            log.info(f"Command executed: {command.action} -> {result.success}")

            # Publish result
            await event_bus.publish(Events.COMMAND_RESULT, {
                "command": command.to_dict(),
                "result": result.to_dict()
            })

            return result

        except Exception as e:
            log.error(f"Command execution failed: {e}", exc_info=True)
            return CommandResult(
                success=False,
                message=f"Execution error: {str(e)}"
            )

    async def _request_confirmation(self, command: Command) -> bool:
        """Ask user to confirm a potentially dangerous command."""
        if self._confirmation_callback:
            try:
                return await self._confirmation_callback(command)
            except Exception as e:
                log.error(f"Confirmation callback failed: {e}")
                return False
        else:
            # No UI callback set — deny by default for safety
            log.warning("No confirmation callback set, denying critical command.")
            return False


# Global router instance
command_router = CommandRouter()
