"""
JARVIS System Control
System-level operations: shutdown, volume, brightness, lock, info.
"""

import os
import subprocess
import platform
from datetime import datetime
import psutil
from core.command_schema import Command, CommandResult, command_registry
from utils.logger import setup_logger
from utils.helpers import format_size

log = setup_logger("exec.system_control")


def system_shutdown(command: Command) -> CommandResult:
    """Shutdown the computer."""
    try:
        os.system("shutdown /s /t 5")
        return CommandResult(True, "Shutting down in 5 seconds...")
    except Exception as e:
        return CommandResult(False, f"Shutdown failed: {e}")


def system_restart(command: Command) -> CommandResult:
    """Restart the computer."""
    try:
        os.system("shutdown /r /t 5")
        return CommandResult(True, "Restarting in 5 seconds...")
    except Exception as e:
        return CommandResult(False, f"Restart failed: {e}")


def system_sleep(command: Command) -> CommandResult:
    """Put the computer to sleep."""
    try:
        os.system("rundll32.exe powrprof.dll,SetSuspendState 0,1,0")
        return CommandResult(True, "Computer going to sleep.")
    except Exception as e:
        return CommandResult(False, f"Sleep failed: {e}")


def system_lock(command: Command) -> CommandResult:
    """Lock the screen."""
    try:
        os.system("rundll32.exe user32.dll,LockWorkStation")
        return CommandResult(True, "Screen locked.")
    except Exception as e:
        return CommandResult(False, f"Lock failed: {e}")


def volume_set(command: Command) -> CommandResult:
    """Set system volume level (0-100)."""
    level = command.parameters.get("level", 50)
    try:
        level = int(level)
        level = max(0, min(100, level))

        # Use pycaw for Windows volume control
        try:
            from ctypes import cast, POINTER
            from comtypes import CLSCTX_ALL
            from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume

            devices = AudioUtilities.GetSpeakers()
            interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
            volume = cast(interface, POINTER(IAudioEndpointVolume))
            # pycaw uses scalar 0.0-1.0
            volume.SetMasterVolumeLevelScalar(level / 100.0, None)
            log.info(f"Volume set to {level}%")
            return CommandResult(True, f"Volume set to {level}%.")
        except ImportError:
            # Fallback using nircmd if available
            os.system(f"nircmd.exe setsysvolume {int(level * 655.35)}")
            return CommandResult(True, f"Volume set to {level}%.")

    except Exception as e:
        return CommandResult(False, f"Volume control failed: {e}")


def volume_mute(command: Command) -> CommandResult:
    """Mute or unmute system volume."""
    mute = command.parameters.get("mute", True)
    try:
        from ctypes import cast, POINTER
        from comtypes import CLSCTX_ALL
        from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume

        devices = AudioUtilities.GetSpeakers()
        interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
        volume = cast(interface, POINTER(IAudioEndpointVolume))
        volume.SetMute(bool(mute), None)
        state = "muted" if mute else "unmuted"
        return CommandResult(True, f"Volume {state}.")
    except Exception as e:
        return CommandResult(False, f"Mute control failed: {e}")


def get_system_info(command: Command) -> CommandResult:
    """Get system information."""
    try:
        cpu_percent = psutil.cpu_percent(interval=0.5)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage("/")
        battery = psutil.sensors_battery()

        info = {
            "os": f"{platform.system()} {platform.release()}",
            "machine": platform.machine(),
            "processor": platform.processor()[:50],
            "cpu_usage": f"{cpu_percent}%",
            "ram_total": format_size(memory.total),
            "ram_used": f"{memory.percent}%",
            "disk_total": format_size(disk.total),
            "disk_used": f"{disk.percent}%",
        }

        if battery:
            info["battery"] = f"{battery.percent}%"
            info["plugged_in"] = battery.power_plugged

        summary = (
            f"CPU: {cpu_percent}% | RAM: {memory.percent}% | "
            f"Disk: {disk.percent}%"
        )
        if battery:
            summary += f" | Battery: {battery.percent}%"

        return CommandResult(True, summary, data=info)
    except Exception as e:
        return CommandResult(False, f"Error getting system info: {e}")


def get_time(command: Command) -> CommandResult:
    """Get current date and time."""
    now = datetime.now()
    time_str = now.strftime("%I:%M %p")
    date_str = now.strftime("%A, %B %d, %Y")
    return CommandResult(True, f"It's {time_str} on {date_str}.")


def take_screenshot(command: Command) -> CommandResult:
    """Take a screenshot and save to Desktop."""
    try:
        import pyautogui
        screenshot_dir = os.path.join(os.path.expanduser("~"), "Desktop")
        filename = f"jarvis_screenshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        filepath = os.path.join(screenshot_dir, filename)

        screenshot = pyautogui.screenshot()
        screenshot.save(filepath)
        log.info(f"Screenshot saved: {filepath}")
        return CommandResult(True, f"Screenshot saved to Desktop as {filename}.")
    except Exception as e:
        return CommandResult(False, f"Screenshot failed: {e}")


def empty_recycle_bin(command: Command) -> CommandResult:
    """Empty the Recycle Bin."""
    try:
        from ctypes import windll
        windll.shell32.SHEmptyRecycleBinW(None, None, 0x07)
        return CommandResult(True, "Recycle Bin emptied.")
    except Exception as e:
        return CommandResult(False, f"Failed to empty Recycle Bin: {e}")


def register_system_commands():
    """Register system control commands."""
    command_registry.register("system_shutdown", system_shutdown, "Shutdown computer")
    command_registry.register("system_restart", system_restart, "Restart computer")
    command_registry.register("system_sleep", system_sleep, "Put computer to sleep")
    command_registry.register("system_lock", system_lock, "Lock the screen")
    command_registry.register("volume_set", volume_set, "Set volume level")
    command_registry.register("volume_mute", volume_mute, "Mute/unmute volume")
    command_registry.register("get_system_info", get_system_info, "Get system info")
    command_registry.register("get_time", get_time, "Get current time/date")
    command_registry.register("take_screenshot", take_screenshot, "Take a screenshot")
    command_registry.register("empty_recycle_bin", empty_recycle_bin, "Empty Recycle Bin")
