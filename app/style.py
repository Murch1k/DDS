"""Vzhlad aplikacie: svetla tema s modrym akcentom (Qt Style Sheet)."""

ACCENT = "#257de0"
ACCENT_DARK = "#1a63b8"
OK = "#0a7d34"
OK_BG = "#e3f5e9"
BAD = "#c0392b"
BAD_BG = "#fdecea"
WARN_BG = "#fff4d6"
CELL_ERR = "#f8c9c4"

QSS = f"""
QMainWindow, QWidget#central {{ background: #f4f6fa; }}
QWidget {{ font-size: 10pt; color: #1f2430; }}
QGroupBox {{
    background: white; border: 1px solid #dfe3ea; border-radius: 10px;
    margin-top: 14px; padding: 10px 8px 8px 8px; font-weight: 600;
}}
QGroupBox::title {{
    subcontrol-origin: margin; left: 12px; padding: 0 4px; color: #4a5263;
}}
QTableWidget {{
    background: white; border: 1px solid #e3e6ec; border-radius: 6px;
    gridline-color: #eceff4; selection-background-color: #d6e7fb;
    selection-color: #1f2430;
}}
QHeaderView::section {{
    background: #f0f3f8; color: #6b7385; border: none;
    border-right: 1px solid #e3e6ec; border-bottom: 1px solid #e3e6ec;
    padding: 3px; font-weight: 600;
}}
QTableCornerButton::section {{ background: #f0f3f8; border: none; }}
QPushButton {{
    background: white; border: 1px solid #cfd5df; border-radius: 7px;
    padding: 6px 12px;
}}
QPushButton:hover {{ background: #eef4fd; border-color: {ACCENT}; }}
QPushButton:pressed {{ background: #dce9fb; }}
QPushButton#primary {{
    background: {ACCENT}; color: white; border: none; font-size: 12pt;
    font-weight: 700; padding: 10px;
}}
QPushButton#primary:hover {{ background: {ACCENT_DARK}; }}
QPushButton#primary:disabled {{ background: #9dbfe8; }}
QTabWidget::pane {{
    background: white; border: 1px solid #dfe3ea; border-radius: 10px; top: -1px;
}}
QTabBar::tab {{
    background: transparent; color: #6b7385; padding: 8px 14px;
    border: none; border-bottom: 3px solid transparent; font-weight: 600;
}}
QTabBar::tab:selected {{ color: {ACCENT}; border-bottom: 3px solid {ACCENT}; }}
QTabBar::tab:hover:!selected {{ color: #1f2430; }}
QTextBrowser {{ background: white; border: none; }}
QToolBar {{ background: #f4f6fa; border: none; spacing: 4px; padding: 4px; }}
QToolButton {{ padding: 5px 10px; border-radius: 6px; }}
QToolButton:hover {{ background: #e4ecf8; }}
QStatusBar {{ background: #eceff4; color: #4a5263; }}
QSlider::groove:horizontal {{ height: 6px; background: #e3e6ec; border-radius: 3px; }}
QSlider::handle:horizontal {{
    background: {ACCENT}; width: 16px; margin: -6px 0; border-radius: 8px;
}}
QLabel#hint {{ color: #7a8294; font-size: 9pt; }}
"""
