"""
JARVIS Debug Panel
Collapsible real-time log viewer with level filtering.
"""

import logging
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTextEdit, QPushButton,
    QLabel, QComboBox, QFrame
)
from PyQt6.QtCore import Qt, pyqtSignal, QObject
from PyQt6.QtGui import QFont, QColor, QTextCursor
from ui.styles import COLORS


class LogSignalEmitter(QObject):
    """Signal emitter for thread-safe log record delivery to UI."""
    new_record = pyqtSignal(str, str)  # level_name, formatted_message


class UILogHandler(logging.Handler):
    """Custom logging handler that emits records to the UI."""

    def __init__(self):
        super().__init__()
        self.emitter = LogSignalEmitter()

    def emit(self, record):
        try:
            msg = self.format(record)
            self.emitter.new_record.emit(record.levelname, msg)
        except Exception:
            self.handleError(record)


class DebugPanel(QFrame):
    """Collapsible panel showing real-time log output."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("debugPanel")
        self._min_level = "INFO"

        self._setup_ui()
        self._setup_handler()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 6, 8, 6)
        layout.setSpacing(4)

        # Header
        header = QHBoxLayout()
        title = QLabel("📋 Debug Log")
        title.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        title.setStyleSheet(f"color: {COLORS['accent_cyan']};")
        header.addWidget(title)

        header.addStretch()

        # Level filter
        self._level_combo = QComboBox()
        self._level_combo.addItems(["DEBUG", "INFO", "WARNING", "ERROR"])
        self._level_combo.setCurrentText("INFO")
        self._level_combo.currentTextChanged.connect(self._on_level_changed)
        self._level_combo.setStyleSheet(
            f"QComboBox {{ "
            f"  background-color: {COLORS['bg_input']}; "
            f"  color: {COLORS['text_primary']}; "
            f"  border: 1px solid {COLORS['border']}; "
            f"  border-radius: 4px; "
            f"  padding: 2px 8px; "
            f"  font-size: 10px; "
            f"}} "
            f"QComboBox::drop-down {{ "
            f"  border: none; "
            f"}} "
            f"QComboBox QAbstractItemView {{ "
            f"  background-color: {COLORS['bg_secondary']}; "
            f"  color: {COLORS['text_primary']}; "
            f"  border: 1px solid {COLORS['border']}; "
            f"  selection-background-color: {COLORS['hover']}; "
            f"}}"
        )
        header.addWidget(self._level_combo)

        # Clear button
        clear_btn = QPushButton("Clear")
        clear_btn.setStyleSheet(
            f"QPushButton {{ "
            f"  background-color: transparent; "
            f"  color: {COLORS['text_muted']}; "
            f"  border: none; "
            f"  font-size: 10px; "
            f"  padding: 2px 6px; "
            f"}} "
            f"QPushButton:hover {{ color: {COLORS['text_secondary']}; }}"
        )
        clear_btn.clicked.connect(self._clear_logs)
        header.addWidget(clear_btn)

        layout.addLayout(header)

        # Log display
        self._log_display = QTextEdit()
        self._log_display.setReadOnly(True)
        self._log_display.setFont(QFont("Consolas", 9))
        self._log_display.setMaximumHeight(180)
        self._log_display.setStyleSheet(
            f"QTextEdit {{ "
            f"  background-color: {COLORS['bg_primary']}; "
            f"  color: {COLORS['text_secondary']}; "
            f"  border: 1px solid {COLORS['border']}; "
            f"  border-radius: 6px; "
            f"  padding: 6px; "
            f"}}"
        )
        layout.addWidget(self._log_display)

        self.setStyleSheet(
            f"DebugPanel {{ "
            f"  background-color: {COLORS['bg_secondary']}; "
            f"  border: 1px solid {COLORS['border']}; "
            f"  border-radius: 8px; "
            f"}}"
        )

    def _setup_handler(self):
        """Install the UI log handler into the root logger."""
        self._handler = UILogHandler()
        self._handler.setFormatter(
            logging.Formatter("[%(asctime)s] [%(name)-15s] [%(levelname)-7s] %(message)s",
                              datefmt="%H:%M:%S")
        )
        self._handler.emitter.new_record.connect(self._on_log_record)

        # Attach to root logger
        root = logging.getLogger()
        root.addHandler(self._handler)

    def _on_log_record(self, level_name: str, message: str):
        """Handle incoming log record."""
        level_order = {"DEBUG": 0, "INFO": 1, "WARNING": 2, "ERROR": 3}
        if level_order.get(level_name, 0) < level_order.get(self._min_level, 0):
            return

        level_colors = {
            "DEBUG": COLORS["text_muted"],
            "INFO": COLORS["text_secondary"],
            "WARNING": COLORS["warning"],
            "ERROR": COLORS["error"],
        }
        color = level_colors.get(level_name, COLORS["text_secondary"])

        cursor = self._log_display.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        cursor.insertHtml(
            f'<span style="color: {color}; font-family: Consolas; font-size: 9pt;">'
            f'{message}</span><br>'
        )
        self._log_display.setTextCursor(cursor)
        self._log_display.ensureCursorVisible()

        # Limit buffer size
        doc = self._log_display.document()
        if doc.blockCount() > 500:
            cursor.movePosition(QTextCursor.MoveOperation.Start)
            cursor.movePosition(QTextCursor.MoveOperation.Down, QTextCursor.MoveMode.KeepAnchor, 100)
            cursor.removeSelectedText()

    def _on_level_changed(self, level: str):
        self._min_level = level

    def _clear_logs(self):
        self._log_display.clear()

    def cleanup(self):
        """Remove the log handler on shutdown."""
        root = logging.getLogger()
        if self._handler in root.handlers:
            root.removeHandler(self._handler)
