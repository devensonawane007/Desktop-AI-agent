"""
JARVIS Screen Control
Real-time mouse, keyboard, and window management using pyautogui + pygetwindow.
"""

import time
import pyautogui
from core.command_schema import Command, CommandResult, command_registry
from utils.logger import setup_logger

log = setup_logger("exec.screen_control")

# Safety settings
pyautogui.FAILSAFE = True       # Move mouse to corner to abort
pyautogui.PAUSE = 0.1           # Small delay between actions

MAX_RETRIES = 3
RETRY_DELAY = 0.5


def _get_window(title: str):
    """Find a window by fuzzy title match. Returns the first match or None."""
    try:
        import pygetwindow as gw
        windows = gw.getAllWindows()
        title_lower = title.lower()
        # Exact match first
        for w in windows:
            if w.title and w.title.lower() == title_lower:
                return w
        # Partial match
        for w in windows:
            if w.title and title_lower in w.title.lower():
                return w
        return None
    except Exception as e:
        log.error(f"Window lookup failed: {e}")
        return None


def _retry(func, *args, retries=MAX_RETRIES, delay=RETRY_DELAY):
    """Retry a function call with delay between attempts."""
    last_error = None
    for attempt in range(retries):
        try:
            return func(*args)
        except Exception as e:
            last_error = e
            log.warning(f"Attempt {attempt + 1}/{retries} failed: {e}")
            if attempt < retries - 1:
                time.sleep(delay)
    raise last_error


# ─── Mouse Actions ────────────────────────────────────────────────

def click_at(command: Command) -> CommandResult:
    """Click at screen coordinates. parameters: {x, y, button?, clicks?}"""
    params = command.parameters
    x = params.get("x", 0)
    y = params.get("y", 0)
    button = params.get("button", "left")
    clicks = params.get("clicks", 1)

    if not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
        return CommandResult(False, "Invalid coordinates. Provide x and y as numbers.")

    # Bounds check
    screen_w, screen_h = pyautogui.size()
    if not (0 <= x <= screen_w and 0 <= y <= screen_h):
        return CommandResult(False, f"Coordinates ({x}, {y}) out of screen bounds ({screen_w}x{screen_h}).")

    try:
        _retry(pyautogui.click, int(x), int(y), clicks=clicks, button=button)
        log.info(f"Clicked at ({x}, {y}) button={button} clicks={clicks}")
        return CommandResult(True, f"Clicked at ({x}, {y}).")
    except Exception as e:
        return CommandResult(False, f"Click failed: {e}")


def double_click(command: Command) -> CommandResult:
    """Double-click at screen coordinates. parameters: {x, y}"""
    command.parameters["clicks"] = 2
    return click_at(command)


def right_click(command: Command) -> CommandResult:
    """Right-click at screen coordinates. parameters: {x, y}"""
    command.parameters["button"] = "right"
    return click_at(command)


def type_text(command: Command) -> CommandResult:
    """Type text with natural speed. target = text to type, parameters: {interval?}"""
    text = command.target
    if not text:
        return CommandResult(False, "No text specified to type.")

    interval = command.parameters.get("interval", 0.03)

    try:
        _retry(pyautogui.typewrite, text, interval=float(interval))
        log.info(f"Typed: {text[:50]}...")
        return CommandResult(True, f"Typed: {text[:80]}")
    except Exception as e:
        # Fallback for unicode text (typewrite doesn't support all chars)
        try:
            import pyperclip
            pyperclip.copy(text)
            pyautogui.hotkey("ctrl", "v")
            log.info(f"Typed via clipboard: {text[:50]}...")
            return CommandResult(True, f"Typed: {text[:80]}")
        except Exception:
            return CommandResult(False, f"Type failed: {e}")


def hotkey_press(command: Command) -> CommandResult:
    """Press a keyboard shortcut. target = key combo like 'ctrl+c'."""
    combo = command.target.strip()
    if not combo:
        return CommandResult(False, "No key combination specified.")

    keys = [k.strip() for k in combo.split("+")]
    try:
        pyautogui.hotkey(*keys)
        log.info(f"Pressed hotkey: {combo}")
        return CommandResult(True, f"Pressed: {combo}")
    except Exception as e:
        return CommandResult(False, f"Hotkey failed: {e}")


def press_key(command: Command) -> CommandResult:
    """Press a single key. target = key name (enter, tab, escape, etc.)"""
    key = command.target.strip().lower()
    if not key:
        return CommandResult(False, "No key specified.")

    try:
        pyautogui.press(key)
        log.info(f"Pressed key: {key}")
        return CommandResult(True, f"Pressed: {key}")
    except Exception as e:
        return CommandResult(False, f"Key press failed: {e}")


def scroll_screen(command: Command) -> CommandResult:
    """Scroll the screen. parameters: {direction: up/down, amount?: int}"""
    direction = command.parameters.get("direction", command.target or "down").lower()
    amount = int(command.parameters.get("amount", 3))

    scroll_val = amount if direction == "up" else -amount

    try:
        pyautogui.scroll(scroll_val)
        log.info(f"Scrolled {direction} by {amount}")
        return CommandResult(True, f"Scrolled {direction}.")
    except Exception as e:
        return CommandResult(False, f"Scroll failed: {e}")


def move_mouse(command: Command) -> CommandResult:
    """Move mouse to coordinates. parameters: {x, y, duration?}"""
    params = command.parameters
    x = params.get("x", 0)
    y = params.get("y", 0)
    duration = params.get("duration", 0.3)

    try:
        pyautogui.moveTo(int(x), int(y), duration=float(duration))
        log.info(f"Mouse moved to ({x}, {y})")
        return CommandResult(True, f"Mouse moved to ({x}, {y}).")
    except Exception as e:
        return CommandResult(False, f"Mouse move failed: {e}")


# ─── Window Management ───────────────────────────────────────────

def focus_window(command: Command) -> CommandResult:
    """Bring a window to the foreground. target = window title."""
    title = command.target.strip()
    if not title:
        return CommandResult(False, "No window title specified.")

    win = _get_window(title)
    if not win:
        return CommandResult(False, f"No window found matching '{title}'.")

    try:
        if win.isMinimized:
            win.restore()
        win.activate()
        log.info(f"Focused window: {win.title}")
        return CommandResult(True, f"Focused: {win.title}")
    except Exception as e:
        return CommandResult(False, f"Focus failed: {e}")


def minimize_window(command: Command) -> CommandResult:
    """Minimize a window. target = window title."""
    title = command.target.strip()
    if not title:
        return CommandResult(False, "No window title specified.")

    win = _get_window(title)
    if not win:
        return CommandResult(False, f"No window found matching '{title}'.")

    try:
        win.minimize()
        log.info(f"Minimized: {win.title}")
        return CommandResult(True, f"Minimized: {win.title}")
    except Exception as e:
        return CommandResult(False, f"Minimize failed: {e}")


def maximize_window(command: Command) -> CommandResult:
    """Maximize a window. target = window title."""
    title = command.target.strip()
    if not title:
        return CommandResult(False, "No window title specified.")

    win = _get_window(title)
    if not win:
        return CommandResult(False, f"No window found matching '{title}'.")

    try:
        win.maximize()
        log.info(f"Maximized: {win.title}")
        return CommandResult(True, f"Maximized: {win.title}")
    except Exception as e:
        return CommandResult(False, f"Maximize failed: {e}")


def resize_window(command: Command) -> CommandResult:
    """Resize and move a window. target = window title, parameters: {x?, y?, width?, height?}"""
    title = command.target.strip()
    if not title:
        return CommandResult(False, "No window title specified.")

    win = _get_window(title)
    if not win:
        return CommandResult(False, f"No window found matching '{title}'.")

    params = command.parameters
    try:
        x = int(params.get("x", win.left))
        y = int(params.get("y", win.top))
        w = int(params.get("width", win.width))
        h = int(params.get("height", win.height))
        win.moveTo(x, y)
        win.resizeTo(w, h)
        log.info(f"Resized {win.title} to ({x},{y},{w},{h})")
        return CommandResult(True, f"Resized {win.title} to {w}x{h} at ({x},{y}).")
    except Exception as e:
        return CommandResult(False, f"Resize failed: {e}")


def list_windows(command: Command) -> CommandResult:
    """List all visible windows."""
    try:
        import pygetwindow as gw
        windows = gw.getAllWindows()
        visible = [w.title for w in windows if w.title and w.visible]
        summary = f"{len(visible)} windows open"
        return CommandResult(True, summary, data=visible[:20])
    except Exception as e:
        return CommandResult(False, f"Failed to list windows: {e}")


def close_window(command: Command) -> CommandResult:
    """Close a window by title. target = window title."""
    title = command.target.strip()
    if not title:
        return CommandResult(False, "No window title specified.")

    win = _get_window(title)
    if not win:
        return CommandResult(False, f"No window found matching '{title}'.")

    try:
        win.close()
        log.info(f"Closed window: {win.title}")
        return CommandResult(True, f"Closed: {win.title}")
    except Exception as e:
        return CommandResult(False, f"Close failed: {e}")


# ─── Registration ─────────────────────────────────────────────────

def register_screen_commands():
    """Register all screen control and window management commands."""
    # Mouse
    command_registry.register("click_at", click_at, "Click at screen coordinates")
    command_registry.register("double_click", double_click, "Double-click at coordinates")
    command_registry.register("right_click", right_click, "Right-click at coordinates")
    command_registry.register("move_mouse", move_mouse, "Move mouse to coordinates")
    command_registry.register("scroll", scroll_screen, "Scroll the screen up or down")

    # Keyboard
    command_registry.register("type_text", type_text, "Type text with keyboard")
    command_registry.register("press_key", press_key, "Press a single key")
    command_registry.register("hotkey", hotkey_press, "Press a keyboard shortcut")

    # Window management
    command_registry.register("focus_window", focus_window, "Bring a window to front")
    command_registry.register("minimize_window", minimize_window, "Minimize a window")
    command_registry.register("maximize_window", maximize_window, "Maximize a window")
    command_registry.register("resize_window", resize_window, "Resize/move a window")
    command_registry.register("close_window", close_window, "Close a window by title")
    command_registry.register("list_windows", list_windows, "List all open windows")

    log.info("Screen control commands registered")
