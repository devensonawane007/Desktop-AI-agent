"""
JARVIS Status Bar Widget
Horizontal indicator bar showing: Listening / Processing / Responding states.
"""

from PyQt6.QtWidgets import QWidget, QHBoxLayout, QLabel
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont
from ui.styles import COLORS


class StatusDot(QWidget):
    """A single status indicator with colored dot and label."""

    def __init__(self, label_text: str, color: str, parent=None):
        super().__init__(parent)
        self._active = False
        self._color = color
        self._blink_on = True

        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 4, 8, 4)
        layout.setSpacing(6)

        # Colored dot
        self._dot = QLabel("●")
        self._dot.setFixedSize(14, 14)
        self._dot.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._dot.setStyleSheet(f"color: {COLORS['text_muted']}; font-size: 10px;")
        layout.addWidget(self._dot)

        # Label
        self._label = QLabel(label_text)
        self._label.setFont(QFont("Segoe UI", 9))
        self._label.setStyleSheet(f"color: {COLORS['text_muted']};")
        layout.addWidget(self._label)

        # Blink timer for active state (no QGraphicsOpacityEffect)
        self._blink_timer = QTimer(self)
        self._blink_timer.timeout.connect(self._blink)
        self._blink_timer.setInterval(500)

    def _blink(self):
        """Toggle dot visibility for pulse effect."""
        self._blink_on = not self._blink_on
        if self._blink_on:
            self._dot.setStyleSheet(f"color: {self._color}; font-size: 10px;")
        else:
            alpha_color = self._color.replace(")", ", 0.3)").replace("rgb(", "rgba(") \
                if "rgb" in self._color else self._color
            # Use a dimmer version
            self._dot.setStyleSheet(f"color: {COLORS['text_muted']}; font-size: 10px;")

    def set_active(self, active: bool):
        """Activate or deactivate this indicator."""
        self._active = active
        if active:
            self._dot.setStyleSheet(f"color: {self._color}; font-size: 10px;")
            self._label.setStyleSheet(f"color: {self._color}; font-weight: bold;")
            self._blink_on = True
            self._blink_timer.start()
        else:
            self._dot.setStyleSheet(f"color: {COLORS['text_muted']}; font-size: 10px;")
            self._label.setStyleSheet(f"color: {COLORS['text_muted']};")
            self._blink_timer.stop()


class StatusBar(QWidget):
    """Horizontal status bar with Listening / Processing / Responding indicators."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(32)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 0, 8, 0)
        layout.setSpacing(4)

        self._listening = StatusDot("Listening", COLORS["error"], self)
        self._processing = StatusDot("Processing", COLORS["warning"], self)
        self._responding = StatusDot("Responding", COLORS["success"], self)

        layout.addWidget(self._listening)
        layout.addWidget(self._processing)
        layout.addWidget(self._responding)
        layout.addStretch()

        self.setStyleSheet(
            f"StatusBar {{ "
            f"  background-color: {COLORS['bg_primary']}; "
            f"  border-top: 1px solid {COLORS['border']}; "
            f"  border-bottom: 1px solid {COLORS['border']}; "
            f"}}"
        )

    def set_state(self, state: str):
        """Set the current system state.

        Args:
            state: One of 'idle', 'listening', 'processing', 'responding'
        """
        self._listening.set_active(state == "listening")
        self._processing.set_active(state == "processing")
        self._responding.set_active(state == "responding")
