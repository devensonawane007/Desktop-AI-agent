"""
JARVIS Main Window
Floating desktop widget with animated orb, expandable chat with glassmorphism,
waveform visualization, status bar, debug panel, typing animation, and sound effects.
"""

import os
import sys
import asyncio
import threading
from PyQt6.QtWidgets import (
    QApplication, QWidget, QPushButton, QVBoxLayout, QHBoxLayout,
    QLineEdit, QLabel, QFrame,
    QSizePolicy, QMessageBox
)
from PyQt6.QtCore import (
    Qt, QPropertyAnimation, QEasingCurve, QSize, QPoint,
    pyqtSignal, QTimer, QThread
)
from PyQt6.QtGui import QIcon, QFont, QColor, QTextCursor

from config import config
from ui.styles import MAIN_STYLESHEET, COLORS
from ui.orb_widget import OrbWidget, IDLE, LISTENING, THINKING, SPEAKING
from ui.chat_bubble import ChatView
from ui.status_bar import StatusBar
from ui.waveform_widget import WaveformWidget
from ui.debug_panel import DebugPanel
from utils.logger import setup_logger

log = setup_logger("ui.main_window")


class AsyncWorker(QThread):
    """Worker thread for running async AI processing."""
    result_ready = pyqtSignal(str, object)  # response_text, command_or_none

    def __init__(self, coro_func, *args):
        super().__init__()
        self._coro_func = coro_func
        self._args = args

    def run(self):
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            result = loop.run_until_complete(self._coro_func(*self._args))
            if isinstance(result, tuple) and len(result) == 2:
                command, text = result
                self.result_ready.emit(text, command)
            else:
                self.result_ready.emit(str(result), None)
        except Exception as e:
            log.error(f"Worker error: {e}")
            self.result_ready.emit(f"Error: {e}", None)
        finally:
            loop.close()


class CommandWorker(QThread):
    """Worker thread for executing commands."""
    finished = pyqtSignal(str)

    def __init__(self, coro_func, command):
        super().__init__()
        self._coro_func = coro_func
        self._command = command

    def run(self):
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            result = loop.run_until_complete(self._coro_func(self._command))
            self.finished.emit(result.message if hasattr(result, 'message') else str(result))
        except Exception as e:
            self.finished.emit(f"Error: {e}")
        finally:
            loop.close()


class VoiceWorker(QThread):
    """Worker thread for voice recognition."""
    text_ready = pyqtSignal(str)
    amplitude = pyqtSignal(float)
    state_changed = pyqtSignal(str)
    error_occurred = pyqtSignal(str)

    def run(self):
        try:
            from voice.speech_to_text import speech_to_text

            speech_to_text.set_amplitude_callback(
                lambda amp: self.amplitude.emit(amp)
            )
            speech_to_text.set_state_callback(
                lambda state: self.state_changed.emit(state)
            )

            text = speech_to_text.listen_once()
            if text:
                self.text_ready.emit(text)
            else:
                self.error_occurred.emit("No speech detected — try again")
        except RuntimeError as e:
            log.error(f"Voice dependency error: {e}")
            self.error_occurred.emit(str(e))
        except Exception as e:
            log.error(f"Voice worker error: {e}")
            self.error_occurred.emit(f"Voice error: {e}")


class JarvisWindow(QWidget):
    """Main JARVIS floating widget with animated orb and expandable chat."""

    voice_input_signal = pyqtSignal(str)
    amplitude_signal = pyqtSignal(float)

    def __init__(self):
        super().__init__()
        self._expanded = False
        self._worker = None
        self._cmd_worker = None
        self._voice_worker = None
        self._voice_listening = False
        self._debug_visible = config.ui.debug_panel_visible

        self._setup_window()
        self._create_orb()
        self._create_chat_panel()
        self._apply_styles()
        self._connect_signals()
        self._setup_tts_callbacks()

        # Start collapsed
        self._collapse(animated=False)

    def _setup_window(self):
        """Configure the main window properties."""
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(config.ui.orb_size, config.ui.orb_size)

        # Position in bottom-right corner
        screen = QApplication.primaryScreen()
        if screen:
            geo = screen.availableGeometry()
            self.move(
                geo.right() - config.ui.orb_size - 20,
                geo.bottom() - config.ui.orb_size - 20
            )

        self._collapsed_pos = self.pos()

    def _create_orb(self):
        """Create the animated orb button."""
        self.orb = OrbWidget(size=config.ui.orb_size, parent=self)
        self.orb.move(0, 0)
        self.orb.clicked.connect(self._toggle_expand)

    def _create_chat_panel(self):
        """Create the expandable chat interface with all widgets."""
        self.chat_frame = QFrame(self)
        self.chat_frame.setObjectName("chatFrame")
        self.chat_frame.setVisible(False)

        layout = QVBoxLayout(self.chat_frame)
        layout.setContentsMargins(12, 10, 12, 12)
        layout.setSpacing(6)

        # === Header ===
        header = QHBoxLayout()
        header.setSpacing(8)

        self.title_label = QLabel("J A R V I S")
        self.title_label.setObjectName("titleLabel")
        header.addWidget(self.title_label)

        header.addStretch()

        # Debug toggle button
        self.debug_btn = QPushButton("🔍")
        self.debug_btn.setObjectName("debugButton")
        self.debug_btn.setToolTip("Toggle Debug Panel")
        self.debug_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.debug_btn.setFixedSize(28, 28)
        header.addWidget(self.debug_btn)

        # Clear button
        self.clear_btn = QPushButton("Clear")
        self.clear_btn.setObjectName("clearButton")
        self.clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        header.addWidget(self.clear_btn)

        layout.addLayout(header)

        # === Status Bar ===
        self.status_bar = StatusBar(self.chat_frame)
        layout.addWidget(self.status_bar)

        # === Chat View (bubbles) ===
        self.chat_view = ChatView(self.chat_frame)
        self.chat_view.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        layout.addWidget(self.chat_view)

        # === Waveform Widget ===
        self.waveform = WaveformWidget(parent=self.chat_frame)
        self.waveform.setVisible(False)
        layout.addWidget(self.waveform)

        # === Debug Panel ===
        self.debug_panel = DebugPanel(self.chat_frame)
        self.debug_panel.setVisible(self._debug_visible)
        layout.addWidget(self.debug_panel)

        # === Status Label ===
        self.status_label = QLabel("Ready")
        self.status_label.setObjectName("statusLabel")
        layout.addWidget(self.status_label)

        # === Input Area ===
        input_layout = QHBoxLayout()
        input_layout.setSpacing(6)

        self.mic_btn = QPushButton("🎤")
        self.mic_btn.setObjectName("micButton")
        self.mic_btn.setCheckable(True)
        self.mic_btn.setCursor(Qt.CursorShape.PointingHandCursor)

        self.input_field = QLineEdit()
        self.input_field.setObjectName("inputField")
        self.input_field.setPlaceholderText("Ask JARVIS anything...")

        self.send_btn = QPushButton("➤")
        self.send_btn.setObjectName("sendButton")
        self.send_btn.setCursor(Qt.CursorShape.PointingHandCursor)

        input_layout.addWidget(self.mic_btn)
        input_layout.addWidget(self.input_field)
        input_layout.addWidget(self.send_btn)
        layout.addLayout(input_layout)

    def _apply_styles(self):
        """Apply the JARVIS stylesheet."""
        self.setStyleSheet(MAIN_STYLESHEET)

    def _connect_signals(self):
        """Connect UI signals."""
        self.send_btn.clicked.connect(self._on_send)
        self.input_field.returnPressed.connect(self._on_send)
        self.clear_btn.clicked.connect(self._clear_chat)
        self.mic_btn.clicked.connect(self._toggle_mic)
        self.debug_btn.clicked.connect(self._toggle_debug)
        self.voice_input_signal.connect(self._on_voice_input)
        self.amplitude_signal.connect(self._on_amplitude)

    def _setup_tts_callbacks(self):
        """Wire TTS speaking events to orb state."""
        try:
            from voice.text_to_speech import text_to_speech
            text_to_speech.set_speaking_callbacks(
                on_start=lambda: QTimer.singleShot(0, lambda: self._set_orb_state(SPEAKING)),
                on_finish=lambda: QTimer.singleShot(0, lambda: self._set_orb_state(IDLE)),
            )
        except Exception:
            pass

    # --- Sound Effects ---

    def _play_sound(self, sound_func):
        """Play a sound effect (non-blocking)."""
        try:
            from ui.sound_effects import play_activate, play_deactivate, play_mic_on, play_mic_off, play_command_confirm
            sound_func()
        except Exception:
            pass

    # --- Expand / Collapse ---

    def _toggle_expand(self):
        """Toggle between collapsed and expanded state."""
        if self._expanded:
            self._collapse()
        else:
            self._expand()

    def _expand(self):
        """Expand to show chat interface."""
        self._expanded = True
        w = config.ui.expanded_width
        h = config.ui.expanded_height

        # Reposition so widget expands upward/leftward from bottom-right
        screen = QApplication.primaryScreen()
        if screen:
            geo = screen.availableGeometry()
            new_x = geo.right() - w - 20
            new_y = geo.bottom() - h - 20
            self.move(new_x, new_y)

        self.setFixedSize(w, h)
        self.orb.move(w - config.ui.orb_size, h - config.ui.orb_size)

        self.chat_frame.setGeometry(0, 0, w, h - config.ui.orb_size + 10)
        self.chat_frame.setVisible(True)

        self.input_field.setFocus()

        # Play activation sound
        try:
            from ui.sound_effects import play_activate
            play_activate()
        except Exception:
            pass

    def _collapse(self, animated: bool = True):
        """Collapse to orb only."""
        self._expanded = False
        self.chat_frame.setVisible(False)
        self.setFixedSize(config.ui.orb_size, config.ui.orb_size)
        self.orb.move(0, 0)

        screen = QApplication.primaryScreen()
        if screen:
            geo = screen.availableGeometry()
            self.move(
                geo.right() - config.ui.orb_size - 20,
                geo.bottom() - config.ui.orb_size - 20
            )

        # Play deactivation sound
        if animated:
            try:
                from ui.sound_effects import play_deactivate
                play_deactivate()
            except Exception:
                pass

    def toggle_visibility(self):
        """Toggle window visibility (used by global hotkey)."""
        if self.isVisible():
            if self._expanded:
                self._collapse()
            else:
                self.hide()
        else:
            self.show()
            self._expand()
            self.activateWindow()
            self.input_field.setFocus()

    # --- Orb & Status ---

    def _set_orb_state(self, state: str):
        """Update orb and status bar to match state."""
        self.orb.set_state(state)
        status_map = {
            IDLE: "idle",
            LISTENING: "listening",
            THINKING: "processing",
            SPEAKING: "responding",
        }
        self.status_bar.set_state(status_map.get(state, "idle"))

    # --- Chat Logic ---

    def _on_send(self):
        """Handle send button click or Enter key."""
        text = self.input_field.text().strip()
        if not text:
            return

        self.input_field.clear()
        self._add_message("You", text, is_user=True)
        self._process_input(text)

    def _on_voice_input(self, text: str):
        """Handle voice input from STT."""
        if text:
            self._add_message("You (🎤)", text, is_user=True)
            self._process_input(text)

    def _on_amplitude(self, amp: float):
        """Handle amplitude data from voice worker."""
        self.orb.set_amplitude(amp)
        self.waveform.set_amplitude(amp)

    def _process_input(self, text: str):
        """Send input to AI engine for processing."""
        self._set_status("Thinking...")
        self._set_orb_state(THINKING)
        self.send_btn.setEnabled(False)
        self.chat_view.show_typing()

        from ai.ai_engine import ai_engine
        self._worker = AsyncWorker(ai_engine.process, text)
        self._worker.result_ready.connect(self._on_ai_response)
        self._worker.start()

    def _on_ai_response(self, response_text: str, command):
        """Handle AI response."""
        self.send_btn.setEnabled(True)
        self.chat_view.hide_typing()

        if command and command.action != "respond":
            self._add_message("JARVIS", response_text, is_user=False)
            self._set_status(f"Executing: {command.action}...")
            self._execute_command(command)
            # Play command confirmation sound
            try:
                from ui.sound_effects import play_command_confirm
                play_command_confirm()
            except Exception:
                pass
        else:
            # Use typing animation for AI responses
            self._add_message("JARVIS", response_text, is_user=False, typing_anim=True)
            self._set_status("Ready")
            self._set_orb_state(IDLE)
            self._speak(response_text)

    def _execute_command(self, command):
        """Execute a validated command."""
        from core.command_router import command_router
        self._cmd_worker = CommandWorker(command_router.route, command)
        self._cmd_worker.finished.connect(self._on_command_result)
        self._cmd_worker.start()

    def _on_command_result(self, result_message: str):
        """Handle command execution result."""
        self._add_message("System", result_message, is_user=False, is_system=True)
        self._set_status("Ready")
        self._set_orb_state(IDLE)
        self._speak(result_message)

    def _add_message(self, sender: str, text: str, is_user: bool = False,
                     is_system: bool = False, typing_anim: bool = False):
        """Add a chat bubble message."""
        self.chat_view.add_message(sender, text, is_user, is_system, typing_anim=typing_anim)

        # Save to memory
        try:
            from memory.database import memory_db
            role = "user" if is_user else "assistant"
            memory_db.save_message(role, text)
        except Exception:
            pass

    def _clear_chat(self):
        """Clear the chat display."""
        self.chat_view.clear_messages()

    def _set_status(self, text: str):
        """Update the status label."""
        self.status_label.setText(text)

    def _speak(self, text: str):
        """Send text to TTS."""
        try:
            from voice.text_to_speech import text_to_speech
            text_to_speech.speak(text)
        except Exception:
            pass

    # --- Voice ---

    def _toggle_mic(self):
        """Toggle microphone listening."""
        if self.mic_btn.isChecked():
            self._start_voice()
        else:
            self._stop_voice()

    def _start_voice(self):
        """Start voice listening with the VoiceWorker."""
        self._voice_listening = True
        self._set_status("🎤 Listening...")
        self._set_orb_state(LISTENING)
        self.waveform.setVisible(True)

        # Play mic-on sound
        try:
            from ui.sound_effects import play_mic_on
            play_mic_on()
        except Exception:
            pass

        self._voice_worker = VoiceWorker()
        self._voice_worker.text_ready.connect(self._on_voice_result)
        self._voice_worker.amplitude.connect(self.amplitude_signal)
        self._voice_worker.state_changed.connect(self._on_voice_state)
        self._voice_worker.error_occurred.connect(self._on_voice_error)
        self._voice_worker.finished.connect(self._on_voice_finished)
        self._voice_worker.start()

    def _on_voice_result(self, text: str):
        """Handle successful voice recognition result."""
        self.voice_input_signal.emit(text)

    def _on_voice_state(self, state: str):
        """Handle voice state changes."""
        if state == "processing":
            self._set_status("Processing speech...")
            self._set_orb_state(THINKING)
        elif state == "error":
            self._set_status("Voice error — try again")
            self._set_orb_state(IDLE)

    def _on_voice_error(self, error_msg: str):
        """Handle voice recognition errors."""
        log.warning(f"Voice: {error_msg}")
        self._set_status(error_msg)

    def _on_voice_finished(self):
        """Called when voice worker finishes."""
        self._stop_voice()

    def _stop_voice(self):
        """Stop voice listening."""
        self._voice_listening = False
        self.mic_btn.setChecked(False)
        self.waveform.stop()
        self.waveform.setVisible(False)
        if self.orb._state == LISTENING:
            self._set_orb_state(IDLE)
        if "Listening" in self.status_label.text() or "Voice" in self.status_label.text():
            self._set_status("Ready")

        # Play mic-off sound
        try:
            from ui.sound_effects import play_mic_off
            play_mic_off()
        except Exception:
            pass

    # --- Debug Panel ---

    def _toggle_debug(self):
        """Toggle the debug panel visibility."""
        self._debug_visible = not self._debug_visible
        self.debug_panel.setVisible(self._debug_visible)

    # --- Confirmation Dialog ---

    async def confirm_command(self, command) -> bool:
        """Show confirmation dialog for critical commands."""
        msg = QMessageBox(self)
        msg.setWindowTitle("JARVIS - Confirm Action")
        msg.setText(
            f"Are you sure you want to execute:\n\n"
            f"Action: {command.action}\n"
            f"Target: {command.target}\n"
        )
        msg.setStandardButtons(
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        msg.setDefaultButton(QMessageBox.StandardButton.No)
        msg.setStyleSheet(MAIN_STYLESHEET)

        result = msg.exec()
        return result == QMessageBox.StandardButton.Yes

    # --- Drag Support ---

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.MouseButton.LeftButton and hasattr(self, '_drag_pos'):
            self.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()

    def load_chat_history(self):
        """Load recent chat history from memory."""
        try:
            from memory.database import memory_db
            messages = memory_db.get_recent_messages(limit=20)
            for msg in messages:
                sender = "You" if msg["role"] == "user" else "JARVIS"
                is_user = msg["role"] == "user"
                self._add_message(sender, msg["content"], is_user=is_user)
        except Exception as e:
            log.error(f"Failed to load chat history: {e}")
