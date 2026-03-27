"""
JARVIS Web Automation
Browser and web-related operations.
"""

import webbrowser
import urllib.parse
from core.command_schema import Command, CommandResult, command_registry
from utils.logger import setup_logger

log = setup_logger("exec.web_automation")


def open_url(command: Command) -> CommandResult:
    """Open a URL in the default browser."""
    url = command.target.strip()
    if not url:
        return CommandResult(False, "No URL specified.")

    # Add protocol if missing
    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    try:
        webbrowser.open(url)
        log.info(f"Opened URL: {url}")
        return CommandResult(True, f"Opened {url}")
    except Exception as e:
        return CommandResult(False, f"Failed to open URL: {e}")


def search_web(command: Command) -> CommandResult:
    """Search the web using default browser."""
    query = command.target.strip()
    if not query:
        return CommandResult(False, "No search query specified.")

    encoded = urllib.parse.quote_plus(query)
    url = f"https://www.google.com/search?q={encoded}"

    try:
        webbrowser.open(url)
        log.info(f"Web search: {query}")
        return CommandResult(True, f"Searching for: {query}")
    except Exception as e:
        return CommandResult(False, f"Search failed: {e}")


def play_youtube(command: Command) -> CommandResult:
    """Search and play a YouTube video."""
    query = command.target.strip()
    if not query:
        return CommandResult(False, "No video query specified.")

    encoded = urllib.parse.quote_plus(query)
    url = f"https://www.youtube.com/results?search_query={encoded}"

    try:
        webbrowser.open(url)
        log.info(f"YouTube search: {query}")
        return CommandResult(True, f"Searching YouTube for: {query}")
    except Exception as e:
        return CommandResult(False, f"YouTube failed: {e}")


def register_web_commands():
    """Register web automation commands."""
    command_registry.register("open_url", open_url, "Open a URL in browser")
    command_registry.register("search_web", search_web, "Search the web on Google")
    command_registry.register("play_youtube", play_youtube, "Search and play YouTube videos")
