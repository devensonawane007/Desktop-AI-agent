"""
JARVIS Waveform Widget
Real-time audio waveform visualization with state-matched gradient colors.
"""

import random
from collections import deque
from PyQt6.QtWidgets import QWidget
from PyQt6.QtCore import Qt, QTimer, QRectF
from PyQt6.QtGui import QPainter, QColor, QLinearGradient, QPen
from ui.styles import COLORS


class WaveformWidget(QWidget):
    """Draws real-time audio waveform bars from amplitude data."""

    def __init__(self, num_bars: int = 32, parent=None):
        super().__init__(parent)
        self._num_bars = num_bars
        self._amplitudes = deque([0.0] * num_bars, maxlen=num_bars)
        self._target_amplitudes = deque([0.0] * num_bars, maxlen=num_bars)
        self._active = False

        self.setFixedHeight(48)
        self.setMinimumWidth(200)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        # Smooth animation timer
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._smooth_update)
        self._timer.start(30)

    def set_amplitude(self, amplitude: float):
        """Push a new amplitude value (0.0 - 1.0)."""
        if not self._active:
            self._active = True

        for i in range(self._num_bars):
            variation = random.uniform(0.5, 1.5)
            val = amplitude * variation
            self._target_amplitudes[i] = min(max(val, 0.02), 1.0)

    def stop(self):
        """Stop the waveform — fade bars to zero."""
        self._active = False
        for i in range(self._num_bars):
            self._target_amplitudes[i] = 0.0

    def _smooth_update(self):
        """Lerp current amplitudes toward target for smooth motion."""
        changed = False
        lerp_speed = 0.2
        for i in range(self._num_bars):
            current = self._amplitudes[i]
            target = self._target_amplitudes[i]
            if abs(current - target) > 0.005:
                self._amplitudes[i] = current + (target - current) * lerp_speed
                changed = True
            else:
                self._amplitudes[i] = target

        if changed or self._active:
            self.update()

    def paintEvent(self, event):
        painter = QPainter()
        if not painter.begin(self):
            return

        try:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)

            w = self.width()
            h = self.height()
            bar_width = max(w / self._num_bars - 2, 2)
            gap = 2
            total_bar_width = bar_width + gap
            start_x = (w - total_bar_width * self._num_bars) / 2

            for i in range(self._num_bars):
                amp = self._amplitudes[i]
                bar_h = max(amp * (h - 4), 2)
                x = start_x + i * total_bar_width
                y = (h - bar_h) / 2

                # Gradient from cyan to teal based on amplitude
                gradient = QLinearGradient(x, y, x, y + bar_h)
                alpha = int(80 + amp * 175)
                gradient.setColorAt(0.0, QColor(0, 212, 255, alpha))
                gradient.setColorAt(0.5, QColor(0, 229, 176, alpha))
                gradient.setColorAt(1.0, QColor(30, 144, 255, alpha))

                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(gradient)
                painter.drawRoundedRect(QRectF(x, y, bar_width, bar_h), 2.0, 2.0)
        finally:
            painter.end()
