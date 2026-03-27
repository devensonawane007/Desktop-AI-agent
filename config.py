"""
JARVIS Configuration Module
Centralized configuration management with environment variable support.
"""

import os
from dataclasses import dataclass, field
from dotenv import load_dotenv

load_dotenv()


@dataclass
class AIConfig:
    """AI provider configuration."""
    ollama_host: str = os.getenv("OLLAMA_HOST", "http://localhost:11434")
    ollama_model: str = os.getenv("OLLAMA_MODEL", "mistral")
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    gemini_flash_model: str = "gemini-2.5-flash"
    gemini_lite_model: str = "gemini-2.5-flash-lite"
    local_timeout: float = 15.0
    cloud_timeout: float = 30.0
    max_context_messages: int = 10


@dataclass
class VoiceConfig:
    """Voice interface configuration."""
    tts_engine: str = os.getenv("TTS_ENGINE", "edge-tts")  # edge-tts or pyttsx3
    tts_voice: str = os.getenv("TTS_VOICE", "en-US-AriaNeural")
    tts_rate: int = int(os.getenv("TTS_RATE", "175"))
    tts_volume: float = float(os.getenv("TTS_VOLUME", "0.9"))
    stt_energy_threshold: int = 300
    stt_pause_threshold: float = 0.8
    stt_phrase_time_limit: int = 15
    porcupine_access_key: str = os.getenv("PORCUPINE_ACCESS_KEY", "")
    wake_word: str = "jarvis"
    # faster-whisper settings
    whisper_model: str = os.getenv("WHISPER_MODEL", "base.en")
    whisper_compute_type: str = os.getenv("WHISPER_COMPUTE_TYPE", "int8")
    mic_device_index: int = int(os.getenv("MIC_DEVICE_INDEX", "-1"))  # -1 = default
    silence_threshold: float = float(os.getenv("SILENCE_THRESHOLD", "0.01"))
    silence_duration: float = float(os.getenv("SILENCE_DURATION", "1.5"))
    audio_sample_rate: int = 16000
    audio_chunk_size: int = 1024


@dataclass
class UIConfig:
    """UI configuration."""
    widget_size: int = 64
    orb_size: int = 72
    expanded_width: int = 460
    expanded_height: int = 660
    opacity: float = 0.95
    animation_duration: int = 300
    debug_panel_visible: bool = False


@dataclass
class SecurityConfig:
    """Security and safety configuration."""
    require_confirmation: list = field(default_factory=lambda: [
        "shutdown", "restart", "sleep", "logoff",
        "delete_file", "delete_folder",
        "kill_process", "format",
        "empty_recycle_bin"
    ])
    blocked_actions: list = field(default_factory=lambda: [
        "format_drive", "edit_registry", "disable_firewall",
        "delete_system_files"
    ])
    max_commands_per_minute: int = 30
    allowed_file_roots: list = field(default_factory=lambda: [
        os.path.expanduser("~"),
    ])


@dataclass
class AppConfig:
    """Main application configuration."""
    app_name: str = "JARVIS"
    version: str = "1.0.0"
    global_hotkey: str = os.getenv("GLOBAL_HOTKEY", "ctrl+shift+j")
    db_path: str = os.path.join(os.path.dirname(__file__), "data", "jarvis.db")
    log_path: str = os.path.join(os.path.dirname(__file__), "data", "logs")
    plugin_dir: str = os.path.join(os.path.dirname(__file__), "plugins")

    ai: AIConfig = field(default_factory=AIConfig)
    voice: VoiceConfig = field(default_factory=VoiceConfig)
    ui: UIConfig = field(default_factory=UIConfig)
    security: SecurityConfig = field(default_factory=SecurityConfig)


# Global config singleton
config = AppConfig()
