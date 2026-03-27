"""
JARVIS Application Control
Open, close, and focus desktop applications.
"""

import os
import subprocess
import psutil
from core.command_schema import Command, CommandResult, command_registry
from utils.logger import setup_logger

log = setup_logger("exec.app_control")

# Common app aliases → executable paths / names (Windows)
APP_ALIASES = {
    "chrome": "chrome",
    "google chrome": "chrome",
    "firefox": "firefox",
    "brave": "brave",
    "edge": "msedge",
    "microsoft edge": "msedge",
    "notepad": "notepad",
    "calculator": "calc",
    "calc": "calc",
    "explorer": "explorer",
    "file explorer": "explorer",
    "cmd": "cmd",
    "command prompt": "cmd",
    "terminal": "wt",
    "windows terminal": "wt",
    "powershell": "powershell",
    "task manager": "taskmgr",
    "paint": "mspaint",
    "word": "winword",
    "excel": "excel",
    "powerpoint": "powerpnt",
    "outlook": "outlook",
    "spotify": "spotify",
    "vscode": "code",
    "visual studio code": "code",
    "code": "code",
    "vlc": "vlc",
    "discord": "discord",
    "slack": "slack",
    "teams": "teams",
    "zoom": "zoom",
    "obs": "obs64",
    "obs studio": "obs64",
    "gimp": "gimp",
    "blender": "blender",
    "steam": "steam",
    "epic games": "EpicGamesLauncher",
    "snipping tool": "snippingtool",
    "control panel": "control",
    "settings": "ms-settings:",
    "store": "ms-windows-store:",
    "photos": "ms-photos:",
    "mail": "outlookmail:",
    "calendar": "outlookcal:",
    "maps": "bingmaps:",
    "clock": "ms-clock:",
    "camera": "microsoft.windows.camera:",
    "weather": "bingweather:",
    "device manager": "devmgmt.msc",
    "disk management": "diskmgmt.msc",
    "services": "services.msc",
    "registry editor": "regedit",
    "resource monitor": "resmon",
    "event viewer": "eventvwr.msc",
}


def _try_focus_existing(app_name: str) -> bool:
    """Try to bring an already-running app to the foreground. Returns True if found."""
    try:
        import pygetwindow as gw
        target_exe = APP_ALIASES.get(app_name, app_name)
        search_terms = [app_name, target_exe]

        for win in gw.getAllWindows():
            if not win.title:
                continue
            title_lower = win.title.lower()
            if any(term in title_lower for term in search_terms):
                if win.isMinimized:
                    win.restore()
                win.activate()
                log.info(f"Focused existing window: {win.title}")
                return True
    except Exception:
        pass
    return False


def open_application(command: Command) -> CommandResult:
    """Open a desktop application by name."""
    app_name = command.target.lower().strip()

    if not app_name:
        return CommandResult(False, "No application name specified.")

    # Try focusing existing window first
    if _try_focus_existing(app_name):
        return CommandResult(True, f"Focused existing {app_name} window.")

    # Look up alias
    executable = APP_ALIASES.get(app_name, app_name)

    try:
        # Try UWP / protocol launch first for store-style URIs
        if executable.endswith(":"):
            os.startfile(executable)
            log.info(f"Opened UWP app: {executable}")
            return CommandResult(True, f"Opened {app_name}.")

        # Try os.startfile for common executables
        try:
            os.startfile(executable)
            log.info(f"Opened app via startfile: {executable}")
            return CommandResult(True, f"Opened {app_name}.")
        except OSError:
            pass

        # Try subprocess
        subprocess.Popen(
            executable,
            shell=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        log.info(f"Opened app via subprocess: {executable}")
        return CommandResult(True, f"Opened {app_name}.")

    except Exception as e:
        log.error(f"Failed to open {app_name}: {e}")
        return CommandResult(False, f"Could not open {app_name}: {e}")


def close_application(command: Command) -> CommandResult:
    """Close a running application by name."""
    app_name = command.target.lower().strip()

    if not app_name:
        return CommandResult(False, "No application name specified.")

    # Resolve to process name
    target_exe = APP_ALIASES.get(app_name, app_name)
    if not target_exe.endswith(".exe"):
        target_exe += ".exe"

    killed = 0
    try:
        for proc in psutil.process_iter(["pid", "name"]):
            proc_name = proc.info["name"].lower()
            if target_exe.lower() in proc_name or app_name in proc_name:
                proc.terminate()
                killed += 1
                log.info(f"Terminated process: {proc.info['name']} (PID {proc.info['pid']})")

        if killed > 0:
            return CommandResult(True, f"Closed {app_name} ({killed} process{'es' if killed > 1 else ''}).")
        else:
            return CommandResult(False, f"No running process found for '{app_name}'.")

    except Exception as e:
        log.error(f"Failed to close {app_name}: {e}")
        return CommandResult(False, f"Error closing {app_name}: {e}")


def focus_application(command: Command) -> CommandResult:
    """Bring an application window to the foreground. target = app name."""
    app_name = command.target.lower().strip()
    if not app_name:
        return CommandResult(False, "No application name specified.")

    if _try_focus_existing(app_name):
        return CommandResult(True, f"Focused {app_name}.")
    else:
        return CommandResult(False, f"No window found for '{app_name}'. Is it running?")


def kill_process(command: Command) -> CommandResult:
    """Force-kill a process by name."""
    proc_name = command.target.lower().strip()
    if not proc_name:
        return CommandResult(False, "No process name specified.")

    killed = 0
    for proc in psutil.process_iter(["pid", "name"]):
        if proc_name in proc.info["name"].lower():
            try:
                proc.kill()
                killed += 1
            except (psutil.AccessDenied, psutil.NoSuchProcess):
                pass

    if killed > 0:
        return CommandResult(True, f"Killed {killed} process(es) matching '{proc_name}'.")
    return CommandResult(False, f"No process found matching '{proc_name}'.")


def register_app_commands():
    """Register application control commands."""
    command_registry.register("open_application", open_application,
                              "Open a desktop application")
    command_registry.register("close_application", close_application,
                              "Close a running application")
    command_registry.register("focus_application", focus_application,
                              "Bring an application window to the foreground")
    command_registry.register("kill_process", kill_process,
                              "Force-kill a process")

