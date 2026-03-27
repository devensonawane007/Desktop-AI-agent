"""
JARVIS Executor
Main execution dispatcher — registers all command handlers.
"""

from core.command_schema import command_registry, Command, CommandResult
from execution.app_control import register_app_commands
from execution.file_manager import register_file_commands
from execution.system_control import register_system_commands
from execution.web_automation import register_web_commands
from execution.screen_control import register_screen_commands
from utils.logger import setup_logger

log = setup_logger("exec.executor")


def respond_command(command: Command) -> CommandResult:
    """Handle conversational 'respond' actions (pass-through)."""
    return CommandResult(True, command.target)


def initialize_executor():
    """Register all built-in command handlers."""
    log.info("Initializing executor — registering commands...")

    # Register all modules
    register_app_commands()
    register_file_commands()
    register_system_commands()
    register_web_commands()
    register_screen_commands()

    # Register the conversational passthrough
    command_registry.register("respond", respond_command, "Conversational response")

    actions = command_registry.action_names
    log.info(f"Registered {len(actions)} actions: {actions}")

