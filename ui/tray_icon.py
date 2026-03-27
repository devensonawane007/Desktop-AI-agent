"""
JARVIS System Tray
System tray icon with context menu for background operation.
"""

import os
from PyQt6.QtWidgets import QSystemTrayIcon, QMenu, QApplication
from PyQt6.QtGui import QIcon, QAction
from ui.styles import TRAY_MENU_STYLE
from utils.logger import setup_logger

log = setup_logger("ui.tray_icon")

ICON_PATH = os.path.join(os.path.dirname(__file__), "resources", "jarvis_icon.png")


class JarvisTray:
    """System tray icon with context menu."""

    def __init__(self, main_window):
        self.main_window = main_window
        self.tray = None
        self._setup_tray()

    def _setup_tray(self):
        """Initialize the system tray icon."""
        if not QSystemTrayIcon.isSystemTrayAvailable():
            log.warning("System tray not available")
            return

        self.tray = QSystemTrayIcon()

        # Set icon
        if os.path.exists(ICON_PATH):
            self.tray.setIcon(QIcon(ICON_PATH))
        else:
            # Fallback — use app icon
            app = QApplication.instance()
            if app:
                self.tray.setIcon(app.windowIcon())

        self.tray.setToolTip("JARVIS - AI Desktop Assistant")

        # Create context menu
        menu = QMenu()
        menu.setStyleSheet(TRAY_MENU_STYLE)

        # Show/Hide action
        show_action = QAction("🟢  Show JARVIS", menu)
        show_action.triggered.connect(self._show_assistant)
        menu.addAction(show_action)

        menu.addSeparator()

        # Voice toggle
        voice_action = QAction("🎤  Toggle Voice", menu)
        voice_action.triggered.connect(self._toggle_voice)
        menu.addAction(voice_action)

        # Debug panel toggle
        debug_action = QAction("🔍  Debug Panel", menu)
        debug_action.triggered.connect(self._toggle_debug)
        menu.addAction(debug_action)

        menu.addSeparator()

        # Quit action
        quit_action = QAction("⛔  Quit", menu)
        quit_action.triggered.connect(self._quit_app)
        menu.addAction(quit_action)

        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._on_tray_activated)
        self.tray.show()
        log.info("System tray initialized")

    def _on_tray_activated(self, reason):
        """Handle tray icon click."""
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self._show_assistant()

    def _show_assistant(self):
        """Show the JARVIS window."""
        self.main_window.show()
        self.main_window.toggle_visibility()

    def _toggle_voice(self):
        """Toggle voice listening."""
        self.main_window.mic_btn.click()

    def _toggle_debug(self):
        """Toggle the debug panel."""
        self.main_window._toggle_debug()

    def _quit_app(self):
        """Quit the application."""
        log.info("Quitting JARVIS from tray")
        QApplication.quit()

    def show_notification(self, title: str, message: str, duration: int = 3000):
        """Show a tray notification."""
        if self.tray:
            self.tray.showMessage(title, message, QSystemTrayIcon.MessageIcon.Information, duration)

    def update_tooltip(self, state: str):
        """Update tray tooltip with current state."""
        if self.tray:
            self.tray.setToolTip(f"JARVIS - {state}")
