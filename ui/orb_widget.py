"""
JARVIS Orb Widget
Animated floating orb with state-driven visuals, enhanced glow, and particle effects.
States: IDLE (slow pulse), LISTENING (wave ripples), THINKING (rotating rings + particles), SPEAKING (expanding rings).
"""

import math
import random
from PyQt6.QtWidgets import QWidget
from PyQt6.QtCore import (
    Qt, QTimer, QPropertyAnimation, QEasingCurve,
    pyqtProperty, pyqtSignal, QRectF, QPointF
)
from PyQt6.QtGui import (
    QPainter, QRadialGradient, QColor, QPen, QBrush,
    QPainterPath, QLinearGradient
)
from ui.styles import COLORS

# Orb states
IDLE = "idle"
LISTENING = "listening"
THINKING = "thinking"
SPEAKING = "speaking"


class Particle:
    """A single particle for the THINKING state effect."""
    def __init__(self, cx, cy, max_r):
        self.angle = random.uniform(0, math.pi * 2)
        self.radius = random.uniform(max_r * 0.5, max_r * 1.2)
        self.speed = random.uniform(0.01, 0.04)
        self.size = random.uniform(1.0, 2.5)
        self.alpha = random.randint(60, 180)
        self.life = random.uniform(0.5, 1.0)

    def update(self):
        self.angle += self.speed
        self.life -= 0.005
        if self.life <= 0:
            self.life = random.uniform(0.5, 1.0)
            self.angle = random.uniform(0, math.pi * 2)
            self.alpha = random.randint(60, 180)

    def pos(self, cx, cy):
        x = cx + math.cos(self.angle) * self.radius
        y = cy + math.sin(self.angle) * self.radius
        return x, y


class OrbWidget(QWidget):
    """Animated orb that visualizes the assistant's current state."""

    clicked = pyqtSignal()

    def __init__(self, size: int = 72, parent=None):
        super().__init__(parent)
        self._size = size
        self._state = IDLE
        self._phase = 0.0        # Animation phase (0.0 - 2π)
        self._pulse = 0.0        # Pulse intensity (0.0 - 1.0)
        self._ring_phase = 0.0   # Ring rotation
        self._amplitude = 0.0    # Audio amplitude for listening mode
        self._particles = [Particle(size / 2, size / 2, size * 0.35) for _ in range(12)]

        self.setFixedSize(size, size)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        # Animation timer — ~60 FPS
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._animate)
        self._timer.start(16)

        # Pulse animation
        self._pulse_anim = QPropertyAnimation(self, b"pulse")
        self._pulse_anim.setDuration(2000)
        self._pulse_anim.setStartValue(0.0)
        self._pulse_anim.setEndValue(1.0)
        self._pulse_anim.setEasingCurve(QEasingCurve.Type.InOutSine)
        self._pulse_anim.setLoopCount(-1)
        self._pulse_anim.start()

    # --- Properties for animation ---
    @pyqtProperty(float)
    def pulse(self):
        return self._pulse

    @pulse.setter
    def pulse(self, val):
        self._pulse = val

    def set_state(self, state: str):
        """Set the orb state: idle, listening, thinking, speaking."""
        if state == self._state:
            return
        self._state = state
        self._phase = 0.0

        # Adjust pulse speed based on state
        if state == IDLE:
            self._pulse_anim.setDuration(2000)
        elif state == LISTENING:
            self._pulse_anim.setDuration(800)
        elif state == THINKING:
            self._pulse_anim.setDuration(600)
        elif state == SPEAKING:
            self._pulse_anim.setDuration(1000)

    def set_amplitude(self, amp: float):
        """Set current audio amplitude (0.0 - 1.0) for listening visualization."""
        self._amplitude = min(max(amp * 8.0, 0.0), 1.0)

    def _animate(self):
        """Advance animation phase."""
        if not self.isVisible():
            return

        speed = {IDLE: 0.02, LISTENING: 0.06, THINKING: 0.08, SPEAKING: 0.04}
        self._phase += speed.get(self._state, 0.02)
        if self._phase > math.pi * 2:
            self._phase -= math.pi * 2
        self._ring_phase += 0.03

        # Update particles
        if self._state == THINKING:
            for p in self._particles:
                p.update()

        self.update()

    def paintEvent(self, event):
        painter = QPainter()
        if not painter.begin(self):
            return

        try:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)

            cx = self._size / 2
            cy = self._size / 2
            base_r = self._size * 0.28

            # --- Multi-layer outer glow ---
            glow_colors = {
                IDLE: (QColor(0, 212, 255, 20), QColor(0, 180, 216, 10)),
                LISTENING: (QColor(255, 60, 60, 40), QColor(255, 100, 60, 15)),
                THINKING: (QColor(0, 180, 216, 40), QColor(30, 144, 255, 15)),
                SPEAKING: (QColor(0, 255, 180, 35), QColor(0, 212, 255, 15)),
            }
            glow_inner, glow_outer = glow_colors.get(self._state, glow_colors[IDLE])

            # Outer glow layer
            glow_r = base_r + 14 + self._pulse * 10
            glow_grad = QRadialGradient(cx, cy, glow_r)
            glow_grad.setColorAt(0.0, glow_inner)
            glow_grad.setColorAt(0.6, glow_outer)
            glow_grad.setColorAt(1.0, QColor(0, 0, 0, 0))
            painter.setBrush(QBrush(glow_grad))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(QPointF(cx, cy), glow_r, glow_r)

            # Inner glow layer
            glow_r2 = base_r + 6 + self._pulse * 4
            glow_grad2 = QRadialGradient(cx, cy, glow_r2)
            glow_grad2.setColorAt(0.0, QColor(glow_inner.red(), glow_inner.green(), glow_inner.blue(), 40))
            glow_grad2.setColorAt(1.0, QColor(0, 0, 0, 0))
            painter.setBrush(QBrush(glow_grad2))
            painter.drawEllipse(QPointF(cx, cy), glow_r2, glow_r2)

            # --- State-specific effects ---
            if self._state == LISTENING:
                self._draw_listening_rings(painter, cx, cy, base_r)
            elif self._state == THINKING:
                self._draw_thinking_rings(painter, cx, cy, base_r)
                self._draw_particles(painter, cx, cy)
            elif self._state == SPEAKING:
                self._draw_speaking_rings(painter, cx, cy, base_r)

            # --- Core orb with gradient ---
            core_colors = {
                IDLE: (QColor(0, 160, 220), QColor(0, 60, 140)),
                LISTENING: (QColor(240, 60, 60), QColor(160, 20, 20)),
                THINKING: (QColor(0, 200, 240), QColor(0, 80, 160)),
                SPEAKING: (QColor(0, 240, 180), QColor(0, 130, 100)),
            }
            c1, c2 = core_colors.get(self._state, core_colors[IDLE])

            orb_r = base_r + self._pulse * 2.5
            grad = QRadialGradient(cx - orb_r * 0.25, cy - orb_r * 0.25, orb_r * 1.5)
            grad.setColorAt(0.0, c1)
            grad.setColorAt(0.6, c2)
            grad.setColorAt(1.0, QColor(0, 0, 0, 80))

            painter.setBrush(QBrush(grad))
            painter.setPen(QPen(QColor(255, 255, 255, 25), 1.0))
            painter.drawEllipse(QPointF(cx, cy), orb_r, orb_r)

            # --- Inner highlight (glass reflection) ---
            highlight = QRadialGradient(cx - orb_r * 0.2, cy - orb_r * 0.3, orb_r * 0.55)
            highlight.setColorAt(0.0, QColor(255, 255, 255, 70))
            highlight.setColorAt(0.5, QColor(255, 255, 255, 15))
            highlight.setColorAt(1.0, QColor(255, 255, 255, 0))
            painter.setBrush(QBrush(highlight))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(QPointF(cx - orb_r * 0.1, cy - orb_r * 0.15),
                               orb_r * 0.4, orb_r * 0.3)
        finally:
            painter.end()

    def _draw_listening_rings(self, painter, cx, cy, base_r):
        """Draw pulsing rings for listening state, responsive to amplitude."""
        num_rings = 3
        for i in range(num_rings):
            ring_phase = self._phase + i * (math.pi * 2 / num_rings)
            expand = math.sin(ring_phase) * 0.5 + 0.5
            amp_factor = 1.0 + self._amplitude * 1.5
            r = base_r + 6 + expand * 14 * amp_factor
            alpha = int(120 * (1.0 - expand * 0.7))
            pen = QPen(QColor(255, 60, 60, alpha), 1.5)
            painter.setPen(pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawEllipse(QPointF(cx, cy), r, r)

    def _draw_thinking_rings(self, painter, cx, cy, base_r):
        """Draw rotating arcs for thinking state."""
        for i in range(4):
            angle = self._ring_phase * 180 / math.pi + i * 90
            arc_length = 55 + i * 5
            r = base_r + 8 + i * 3.5
            alpha = 180 - i * 35
            pen = QPen(QColor(0, 200, 240, alpha), 2.0)
            painter.setPen(pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            rect = QRectF(cx - r, cy - r, r * 2, r * 2)
            painter.drawArc(rect, int(angle * 16), int(arc_length * 16))

    def _draw_particles(self, painter, cx, cy):
        """Draw floating particles around the orb."""
        for p in self._particles:
            x, y = p.pos(cx, cy)
            alpha = int(p.alpha * p.life)
            color = QColor(0, 212, 255, alpha)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(color))
            painter.drawEllipse(QPointF(x, y), p.size, p.size)

    def _draw_speaking_rings(self, painter, cx, cy, base_r):
        """Draw expanding pulse rings for speaking state."""
        num_pulses = 3
        for i in range(num_pulses):
            t = (self._phase / (math.pi * 2) + i / num_pulses) % 1.0
            r = base_r + t * 22
            alpha = int(100 * (1.0 - t))
            pen = QPen(QColor(0, 240, 180, alpha), 1.5)
            painter.setPen(pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawEllipse(QPointF(cx, cy), r, r)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
            event.accept()

    def enterEvent(self, event):
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        super().enterEvent(event)
