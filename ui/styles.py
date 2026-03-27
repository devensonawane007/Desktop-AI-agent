"""
JARVIS UI Styles
Dark glassmorphism-themed stylesheet for PyQt6 — Iron Man JARVIS inspired.
"""

# Color palette — Iron Man / JARVIS glassmorphism
COLORS = {
    "bg_primary": "#050a14",
    "bg_secondary": "rgba(8, 16, 32, 0.85)",
    "bg_tertiary": "rgba(14, 26, 46, 0.90)",
    "bg_glass": "rgba(10, 18, 36, 0.75)",
    "bg_input": "rgba(6, 12, 24, 0.95)",
    "accent_cyan": "#00d4ff",
    "accent_blue": "#1e90ff",
    "accent_glow": "#00b4d8",
    "accent_teal": "#00e5b0",
    "text_primary": "#e8edf5",
    "text_secondary": "#8899b0",
    "text_muted": "#3e5068",
    "success": "#10b981",
    "error": "#ef4444",
    "warning": "#f59e0b",
    "border": "rgba(0, 212, 255, 0.12)",
    "border_glow": "rgba(0, 212, 255, 0.25)",
    "hover": "rgba(0, 212, 255, 0.08)",
    "scrollbar": "rgba(0, 212, 255, 0.15)",
    # Gradients & glows
    "glow_cyan": "rgba(0, 212, 255, 0.15)",
    "glow_blue": "rgba(30, 144, 255, 0.12)",
    "shadow": "rgba(0, 0, 0, 0.5)",
}

MAIN_STYLESHEET = f"""
    QWidget {{
        background-color: transparent;
        color: {COLORS["text_primary"]};
        font-family: 'Segoe UI', 'Inter', 'Roboto', sans-serif;
        font-size: 13px;
    }}

    QFrame#chatFrame {{
        background-color: {COLORS["bg_secondary"]};
        border: 1px solid {COLORS["border"]};
        border-radius: 20px;
    }}

    QLineEdit#inputField {{
        background-color: {COLORS["bg_input"]};
        color: {COLORS["text_primary"]};
        border: 1px solid {COLORS["border"]};
        border-radius: 22px;
        padding: 10px 18px;
        font-size: 14px;
        selection-background-color: rgba(0, 212, 255, 0.3);
    }}
    QLineEdit#inputField:focus {{
        border-color: {COLORS["accent_cyan"]};
        background-color: rgba(14, 26, 46, 0.95);
    }}

    QPushButton#sendButton {{
        background-color: qlineargradient(x1:0, y1:0, x2:1, y2:1,
            stop:0 {COLORS["accent_cyan"]}, stop:1 {COLORS["accent_blue"]});
        color: {COLORS["bg_primary"]};
        border: none;
        border-radius: 18px;
        font-weight: bold;
        font-size: 14px;
        min-width: 36px;
        max-width: 36px;
        min-height: 36px;
        max-height: 36px;
    }}
    QPushButton#sendButton:hover {{
        background-color: qlineargradient(x1:0, y1:0, x2:1, y2:1,
            stop:0 {COLORS["accent_blue"]}, stop:1 {COLORS["accent_glow"]});
    }}
    QPushButton#sendButton:pressed {{
        background-color: {COLORS["accent_glow"]};
    }}
    QPushButton#sendButton:disabled {{
        background-color: {COLORS["text_muted"]};
        color: {COLORS["bg_primary"]};
    }}

    QPushButton#micButton {{
        background-color: transparent;
        color: {COLORS["text_secondary"]};
        border: 1px solid {COLORS["border"]};
        border-radius: 18px;
        font-size: 16px;
        min-width: 36px;
        max-width: 36px;
        min-height: 36px;
        max-height: 36px;
    }}
    QPushButton#micButton:hover {{
        border-color: {COLORS["accent_cyan"]};
        color: {COLORS["accent_cyan"]};
        background-color: {COLORS["hover"]};
    }}
    QPushButton#micButton:checked {{
        background-color: qlineargradient(x1:0, y1:0, x2:1, y2:1,
            stop:0 #ef4444, stop:1 #dc2626);
        border-color: #ef4444;
        color: white;
    }}

    QPushButton#clearButton {{
        background-color: transparent;
        color: {COLORS["text_muted"]};
        border: none;
        font-size: 11px;
        padding: 4px 10px;
        border-radius: 8px;
    }}
    QPushButton#clearButton:hover {{
        color: {COLORS["text_secondary"]};
        background-color: {COLORS["hover"]};
    }}

    QPushButton#debugButton {{
        background-color: transparent;
        color: {COLORS["text_muted"]};
        border: 1px solid {COLORS["border"]};
        border-radius: 14px;
        font-size: 12px;
    }}
    QPushButton#debugButton:hover {{
        border-color: {COLORS["accent_cyan"]};
        color: {COLORS["accent_cyan"]};
        background-color: {COLORS["hover"]};
    }}

    QLabel#statusLabel {{
        color: {COLORS["text_muted"]};
        font-size: 11px;
        padding: 2px 10px;
    }}

    QLabel#titleLabel {{
        color: {COLORS["accent_cyan"]};
        font-size: 16px;
        font-weight: bold;
        padding: 4px 8px;
        letter-spacing: 2px;
    }}

    QScrollBar:vertical {{
        background-color: transparent;
        width: 5px;
        margin: 0;
    }}
    QScrollBar::handle:vertical {{
        background-color: {COLORS["scrollbar"]};
        border-radius: 2px;
        min-height: 30px;
    }}
    QScrollBar::handle:vertical:hover {{
        background-color: rgba(0, 212, 255, 0.35);
    }}
    QScrollBar::add-line:vertical,
    QScrollBar::sub-line:vertical {{
        height: 0;
    }}
"""

TRAY_MENU_STYLE = f"""
    QMenu {{
        background-color: rgba(8, 16, 32, 0.95);
        color: {COLORS["text_primary"]};
        border: 1px solid {COLORS["border"]};
        border-radius: 10px;
        padding: 6px;
    }}
    QMenu::item {{
        padding: 8px 24px;
        border-radius: 6px;
    }}
    QMenu::item:selected {{
        background-color: {COLORS["hover"]};
        color: {COLORS["accent_cyan"]};
    }}
"""
