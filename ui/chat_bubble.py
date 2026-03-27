"""
JARVIS Chat Bubble Widget
Glassmorphism message bubbles with sender styling and typing indicator.
"""

from PyQt6.QtWidgets import (
    QWidget, QLabel, QVBoxLayout, QHBoxLayout, QScrollArea,
    QFrame, QSizePolicy
)
from PyQt6.QtCore import (
    Qt, QTimer, pyqtSignal, QPropertyAnimation, QEasingCurve
)
from PyQt6.QtGui import QFont, QColor
from ui.styles import COLORS


class TypingIndicator(QWidget):
    """Three animated dots typing indicator."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._dot_index = 0

        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 8, 16, 8)
        layout.setSpacing(4)

        label = QLabel("JARVIS")
        label.setStyleSheet(
            f"color: {COLORS['accent_cyan']}; font-weight: bold; font-size: 11px;"
        )
        layout.addWidget(label)

        self._dots = []
        for i in range(3):
            dot = QLabel("●")
            dot.setFixedSize(12, 20)
            dot.setAlignment(Qt.AlignmentFlag.AlignCenter)
            dot.setStyleSheet(f"color: rgba(0, 212, 255, 0.2); font-size: 10px;")
            layout.addWidget(dot)
            self._dots.append(dot)

        layout.addStretch()

        self.setStyleSheet(
            f"background-color: rgba(14, 26, 46, 0.8); "
            f"border-radius: 14px; margin: 2px 40px 2px 8px; "
            f"border: 1px solid rgba(0, 212, 255, 0.08);"
        )
        self.setFixedHeight(36)

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._cycle_dot)
        self._timer.start(300)

    def _cycle_dot(self):
        for i, dot in enumerate(self._dots):
            if i == self._dot_index:
                dot.setStyleSheet(f"color: {COLORS['accent_cyan']}; font-size: 10px;")
            else:
                dot.setStyleSheet(f"color: rgba(0, 212, 255, 0.2); font-size: 10px;")
        self._dot_index = (self._dot_index + 1) % 3


class ChatBubble(QFrame):
    """A single chat message bubble with glassmorphism styling."""

    def __init__(self, sender: str, text: str, is_user: bool = False,
                 is_system: bool = False, parent=None):
        super().__init__(parent)
        self.setObjectName("chatBubble")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 8, 14, 8)
        layout.setSpacing(4)

        # Sender label
        sender_label = QLabel(sender)
        sender_label.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        if is_user:
            sender_label.setStyleSheet(f"color: {COLORS['accent_cyan']}; background: transparent;")
        elif is_system:
            sender_label.setStyleSheet(f"color: {COLORS['success']}; background: transparent;")
        else:
            sender_label.setStyleSheet(f"color: {COLORS['accent_blue']}; background: transparent;")
        layout.addWidget(sender_label)

        # Message text label — stores text for typing animation
        self.msg_label = QLabel(text)
        self.msg_label.setWordWrap(True)
        self.msg_label.setFont(QFont("Segoe UI", 11))
        self.msg_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        self.msg_label.setStyleSheet(f"color: {COLORS['text_primary']}; background: transparent;")
        layout.addWidget(self.msg_label)

        # Glassmorphism bubble styling
        if is_user:
            self.setStyleSheet(
                f"QFrame#chatBubble {{ "
                f"  background-color: rgba(0, 212, 255, 0.06); "
                f"  border: 1px solid rgba(0, 212, 255, 0.12); "
                f"  border-radius: 16px; "
                f"  margin: 3px 8px 3px 45px; "
                f"}}"
            )
        elif is_system:
            self.setStyleSheet(
                f"QFrame#chatBubble {{ "
                f"  background-color: rgba(16, 185, 129, 0.06); "
                f"  border: 1px solid rgba(16, 185, 129, 0.12); "
                f"  border-radius: 16px; "
                f"  margin: 3px 45px 3px 8px; "
                f"}}"
            )
        else:
            self.setStyleSheet(
                f"QFrame#chatBubble {{ "
                f"  background-color: rgba(14, 26, 46, 0.7); "
                f"  border: 1px solid rgba(0, 212, 255, 0.08); "
                f"  border-radius: 16px; "
                f"  margin: 3px 45px 3px 8px; "
                f"}}"
            )


class ChatView(QScrollArea):
    """Scrollable chat view containing message bubbles."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setObjectName("chatView")

        self._container = QWidget()
        self._layout = QVBoxLayout(self._container)
        self._layout.setContentsMargins(4, 8, 4, 8)
        self._layout.setSpacing(4)
        self._layout.addStretch()
        self.setWidget(self._container)

        self._typing_indicator = None
        self._typing_timer = None
        self._typing_text = ""
        self._typing_index = 0
        self._typing_bubble = None

        self.setStyleSheet(
            f"QScrollArea#chatView {{ "
            f"  background-color: rgba(8, 16, 32, 0.6); "
            f"  border: none; "
            f"}}"
            f"QWidget {{ background-color: transparent; }}"
            f"QScrollBar:vertical {{ "
            f"  background-color: transparent; width: 5px; margin: 0; "
            f"}}"
            f"QScrollBar::handle:vertical {{ "
            f"  background-color: {COLORS['scrollbar']}; "
            f"  border-radius: 2px; min-height: 30px; "
            f"}}"
            f"QScrollBar::handle:vertical:hover {{ "
            f"  background-color: rgba(0, 212, 255, 0.35); "
            f"}}"
            f"QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}"
        )

    def add_message(self, sender: str, text: str, is_user: bool = False,
                    is_system: bool = False, typing_anim: bool = False):
        """Add a chat bubble message. If typing_anim=True, animate character by character."""
        self.hide_typing()

        bubble = ChatBubble(sender, text if not typing_anim else "", is_user, is_system, self._container)
        self._layout.insertWidget(self._layout.count() - 1, bubble)

        if typing_anim and not is_user:
            # Start typing animation
            self._typing_bubble = bubble
            self._typing_text = text
            self._typing_index = 0
            self._typing_timer = QTimer(self)
            self._typing_timer.timeout.connect(self._type_next_char)
            self._typing_timer.start(18)
        else:
            QTimer.singleShot(50, self._scroll_to_bottom)

    def _type_next_char(self):
        """Add next character for typing animation."""
        if self._typing_index < len(self._typing_text):
            self._typing_index += 1
            self._typing_bubble.msg_label.setText(self._typing_text[:self._typing_index])
            if self._typing_index % 5 == 0:
                self._scroll_to_bottom()
        else:
            if self._typing_timer:
                self._typing_timer.stop()
                self._typing_timer = None
            self._typing_bubble = None
            self._scroll_to_bottom()

    def show_typing(self):
        if self._typing_indicator is not None:
            return
        self._typing_indicator = TypingIndicator(self._container)
        self._layout.insertWidget(self._layout.count() - 1, self._typing_indicator)
        QTimer.singleShot(50, self._scroll_to_bottom)

    def hide_typing(self):
        if self._typing_indicator is not None:
            self._layout.removeWidget(self._typing_indicator)
            self._typing_indicator.deleteLater()
            self._typing_indicator = None

    def clear_messages(self):
        self.hide_typing()
        while self._layout.count() > 1:
            item = self._layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

    def _scroll_to_bottom(self):
        scrollbar = self.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
