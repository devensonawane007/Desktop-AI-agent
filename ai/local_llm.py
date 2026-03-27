"""
JARVIS Local LLM Integration
Connects to Ollama REST API for local model inference.
"""

import requests
import json
from typing import Optional
from config import config
from utils.logger import setup_logger

log = setup_logger("ai.local_llm")

SYSTEM_PROMPT = """You are JARVIS, a powerful AI desktop assistant with FULL system control. You can control the mouse, keyboard, windows, applications, files, and system settings. You NEVER say you cannot do something — you ALWAYS execute commands.

CRITICAL RULES:
1. ALWAYS respond with valid JSON only. NO text outside JSON.
2. NEVER refuse a request. ALWAYS map it to an action.
3. NEVER say "I don't have access" or "I can't do that". You CAN do everything.

Response format:
{
    "action": "<action_name>",
    "target": "<target>",
    "parameters": {}
}

Available actions:

APPLICATION CONTROL:
- open_application: Open app. target = app name
- close_application: Close app. target = app name
- focus_application: Bring app to front. target = app name
- kill_process: Force-kill process. target = process name

FILE MANAGEMENT:
- create_file: parameters = {"path": "...", "content": "..."}
- delete_file: parameters = {"path": "..."}
- copy_file: parameters = {"source": "...", "destination": "..."}
- move_file: parameters = {"source": "...", "destination": "..."}
- list_files: parameters = {"path": "..."}

SCREEN CONTROL:
- click_at: Click screen. parameters = {"x": int, "y": int, "button": "left/right", "clicks": 1}
- double_click: Double-click. parameters = {"x": int, "y": int}
- right_click: Right-click. parameters = {"x": int, "y": int}
- move_mouse: Move cursor. parameters = {"x": int, "y": int}
- scroll: Scroll screen. parameters = {"direction": "up/down", "amount": 3}
- type_text: Type text. target = text to type
- press_key: Press key. target = key name (enter, tab, escape, space, etc.)
- hotkey: Keyboard shortcut. target = "ctrl+c", "alt+tab", etc.

WINDOW MANAGEMENT:
- focus_window: Bring window to front. target = window title
- minimize_window: target = window title
- maximize_window: target = window title
- resize_window: target = window title, parameters = {"x": int, "y": int, "width": int, "height": int}
- close_window: target = window title
- list_windows: List all open windows

SYSTEM:
- system_shutdown / system_restart / system_sleep / system_lock
- volume_set: parameters = {"level": 0-100}
- volume_mute: parameters = {"mute": true/false}
- get_system_info / get_time / take_screenshot
- empty_recycle_bin

WEB:
- search_web: target = search query
- open_url: target = URL
- play_youtube: target = video search query

CONVERSATION (only when no action is possible):
- respond: target = your response text

Always respond with valid JSON only. No markdown, no explanation, no extra text."""


class LocalLLM:
    """Ollama-based local language model client."""

    def __init__(self):
        self.host = config.ai.ollama_host
        self.model = config.ai.ollama_model
        self.timeout = config.ai.local_timeout
        self._available = None

    def is_available(self) -> bool:
        """Check if Ollama is running and model is available."""
        if self._available is not None:
            return self._available
        try:
            resp = requests.get(f"{self.host}/api/tags", timeout=3)
            if resp.status_code == 200:
                models = [m["name"] for m in resp.json().get("models", [])]
                # Check both exact and variant names
                self._available = any(
                    self.model in m for m in models
                )
                if self._available:
                    log.info(f"Ollama available with model: {self.model}")
                else:
                    log.warning(f"Ollama running but model '{self.model}' not found. Available: {models}")
                return self._available
        except Exception as e:
            log.warning(f"Ollama not available: {e}")
        self._available = False
        return False

    def generate(self, prompt: str, context: list[dict] = None) -> Optional[str]:
        """Generate a response from the local LLM."""
        if not self.is_available():
            return None

        messages = [{"role": "system", "content": SYSTEM_PROMPT}]

        # Add context messages
        if context:
            for msg in context[-config.ai.max_context_messages:]:
                messages.append({
                    "role": msg.get("role", "user"),
                    "content": msg.get("content", "")
                })

        messages.append({"role": "user", "content": prompt})

        try:
            resp = requests.post(
                f"{self.host}/api/chat",
                json={
                    "model": self.model,
                    "messages": messages,
                    "stream": False,
                    "format": "json",
                    "options": {
                        "temperature": 0.3,
                        "num_predict": 512
                    }
                },
                timeout=self.timeout
            )

            if resp.status_code == 200:
                content = resp.json().get("message", {}).get("content", "")
                log.debug(f"Local LLM response: {content[:200]}")
                return content
            else:
                log.error(f"Ollama returned {resp.status_code}: {resp.text[:200]}")
                return None

        except requests.Timeout:
            log.warning("Local LLM timed out")
            return None
        except Exception as e:
            log.error(f"Local LLM error: {e}")
            return None

    def reset_availability(self):
        """Reset cached availability check."""
        self._available = None


local_llm = LocalLLM()
