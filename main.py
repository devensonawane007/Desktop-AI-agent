"""
JARVIS — Desktop AI Assistant
Main entry point. Initializes all modules and starts the application.
"""

import sys
import os
import threading

# Ensure project root is on path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import config
from utils.logger import setup_logger

log = setup_logger("jarvis.main")


def create_data_dirs():
    """Ensure data directories exist."""
    os.makedirs(os.path.dirname(config.db_path), exist_ok=True)
    os.makedirs(config.log_path, exist_ok=True)


def initialize_modules():
    """Initialize all JARVIS subsystems."""
    log.info("=" * 50)
    log.info(f"  JARVIS v{config.version} — Initializing...")
    log.info("=" * 50)

    # 1. Create data directories
    create_data_dirs()

    # 2. Initialize executor (registers all commands)
    from execution.executor import initialize_executor
    initialize_executor()

    # 3. Load plugins
    from plugins.plugin_loader import plugin_loader
    plugin_loader.discover_and_load()

    # 4. Initialize memory
    from memory.database import memory_db  # noqa: F401
    log.info("Memory system initialized")

    # 5. Start TTS engine
    from voice.text_to_speech import text_to_speech
    text_to_speech.start()
    log.info("TTS engine started")

    # 6. Initialize AI engine
    from ai.local_llm import local_llm
    from ai.cloud_llm import cloud_llm
    local_status = "✓ Available" if local_llm.is_available() else "✗ Not available"
    cloud_status = "✓ Available" if cloud_llm.is_available() else "✗ Not available"
    log.info(f"Local LLM (Ollama): {local_status}")
    log.info(f"Cloud LLM (Gemini): {cloud_status}")

    # 7. Pre-initialize faster-whisper model (in background)
    def _preload_whisper():
        try:
            from voice.speech_to_text import speech_to_text
            speech_to_text._init_engine()
            log.info("Whisper STT model loaded")
        except Exception as e:
            log.warning(f"Whisper preload skipped: {e}")

    threading.Thread(target=_preload_whisper, daemon=True).start()


def setup_global_hotkey():
    """Register the global keyboard shortcut."""
    try:
        import keyboard
        hotkey = config.global_hotkey

        def on_hotkey():
            if hasattr(setup_global_hotkey, '_window'):
                # Use a timer to safely call from the main thread
                from PyQt6.QtCore import QTimer
                QTimer.singleShot(0, setup_global_hotkey._window.toggle_visibility)

        keyboard.add_hotkey(hotkey, on_hotkey)
        log.info(f"Global hotkey registered: {hotkey}")
    except Exception as e:
        log.warning(f"Could not register global hotkey: {e}")


def setup_wake_word(window):
    """Start wake word detection if configured."""
    try:
        from voice.wake_word import wake_word_detector

        def on_wake_word():
            log.info("Wake word detected!")
            from PyQt6.QtCore import QTimer
            QTimer.singleShot(0, lambda: _activate_voice(window))

        wake_word_detector.start(on_wake_word)
    except Exception as e:
        log.debug(f"Wake word setup skipped: {e}")


def _activate_voice(window):
    """Activate voice input from wake word."""
    if not window.isVisible():
        window.show()
    window.toggle_visibility()
    window.mic_btn.setChecked(True)
    window._start_voice()


def main():
    """Main application entry point."""
    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtGui import QIcon

    # Create Qt application
    app = QApplication(sys.argv)
    app.setApplicationName("JARVIS")
    app.setQuitOnLastWindowClosed(False)  # Keep running in tray

    # Set app icon
    icon_path = os.path.join(os.path.dirname(__file__), "ui", "resources", "jarvis_icon.png")
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))

    # Initialize all modules
    initialize_modules()

    # Create main window
    from ui.main_window import JarvisWindow
    window = JarvisWindow()

    # Set up command router confirmation callback
    from core.command_router import command_router
    command_router.set_confirmation_callback(window.confirm_command)

    # Load chat history
    window.load_chat_history()

    # Create system tray
    from ui.tray_icon import JarvisTray
    tray = JarvisTray(window)

    # Setup global hotkey
    setup_global_hotkey._window = window
    hotkey_thread = threading.Thread(target=setup_global_hotkey, daemon=True)
    hotkey_thread.start()

    # Setup wake word
    setup_wake_word(window)

    # Show the window
    window.show()
    tray.show_notification("JARVIS", "AI Assistant is ready. Press Ctrl+Shift+J to toggle.")

    log.info("JARVIS is ready!")
    log.info(f"Press {config.global_hotkey} to toggle assistant")

    # Run the application
    exit_code = app.exec()

    # Cleanup
    log.info("Shutting down JARVIS...")
    from voice.text_to_speech import text_to_speech
    text_to_speech.stop()

    from voice.speech_to_text import speech_to_text
    speech_to_text.cleanup()

    try:
        from voice.wake_word import wake_word_detector
        wake_word_detector.stop()
    except Exception:
        pass

    try:
        import keyboard
        keyboard.unhook_all()
    except Exception:
        pass

    # Cleanup debug panel handler
    if hasattr(window, 'debug_panel'):
        window.debug_panel.cleanup()

    sys.exit(exit_code)


if __name__ == "__main__":
    main()
