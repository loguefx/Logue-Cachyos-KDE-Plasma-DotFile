"""Catppuccin Mocha (mauve accent) palette and Qt stylesheet.

The hex values are copied verbatim from the :root block of
wallpaper-client-mockup.html so the native app matches the design mock.
"""

# Catppuccin Mocha palette (https://catppuccin.com/palette)
BASE = "#1e1e2e"
MANTLE = "#181825"
CRUST = "#11111b"
SURFACE0 = "#313244"
SURFACE1 = "#45475a"
SURFACE2 = "#585b70"
OVERLAY1 = "#7f849c"
TEXT = "#cdd6f4"
SUBTEXT1 = "#bac2de"
SUBTEXT0 = "#a6adc8"
MAUVE = "#cba6f7"
BLUE = "#89b4fa"
GREEN = "#a6e3a1"
PINK = "#f5c2e7"
TEAL = "#94e2d5"
PEACH = "#fab387"
RED = "#f38ba8"
YELLOW = "#f9e2af"

RADIUS = "8px"

# Named accent colours used for wallpaper thumbnails / previews.
ACCENTS = {
    "blue": BLUE,
    "mauve": MAUVE,
    "green": GREEN,
    "pink": PINK,
    "teal": TEAL,
    "peach": PEACH,
    "red": RED,
    "yellow": YELLOW,
}


def stylesheet() -> str:
    """Return the global Qt style sheet reproducing the mock's look.

    This is applied on top of whatever Qt platform theme / Kvantum is active
    so the app looks identical regardless of the system widget style.
    """
    return f"""
    QWidget {{
        background-color: {BASE};
        color: {TEXT};
        font-family: "Inter", "Noto Sans", sans-serif;
        font-size: 13px;
    }}
    QMainWindow, QDialog {{ background-color: {CRUST}; }}

    /* Title bar */
    #TitleBar {{ background-color: {MANTLE}; }}
    #TitleText {{ font-size: 13px; font-weight: 500; color: {TEXT}; }}
    #TitleSub {{ font-size: 12px; color: {OVERLAY1}; }}

    /* Tab bar */
    QTabWidget::pane {{ border: 0; background-color: {BASE}; }}
    QTabBar {{ background-color: {MANTLE}; qproperty-drawBase: 0; }}
    QTabBar::tab {{
        background: transparent;
        color: {SUBTEXT0};
        padding: 10px 14px;
        margin: 0;
        border: none;
        border-bottom: 2px solid transparent;
        font-size: 13px;
    }}
    QTabBar::tab:selected {{
        color: {MAUVE};
        border-bottom: 2px solid {MAUVE};
    }}
    QTabBar::tab:hover:!selected {{ color: {TEXT}; }}

    /* Search + inputs */
    QLineEdit {{
        background-color: {SURFACE0};
        border: none;
        border-radius: {RADIUS};
        padding: 8px 11px;
        color: {TEXT};
        selection-background-color: {MAUVE};
        selection-color: {BASE};
    }}
    QLineEdit:focus {{ border: 1px solid {MAUVE}; }}

    QComboBox {{
        background-color: {SURFACE0};
        border: none;
        border-radius: {RADIUS};
        padding: 8px 11px;
        color: {TEXT};
    }}
    QComboBox:hover {{ background-color: {SURFACE1}; }}
    QComboBox QAbstractItemView {{
        background-color: {MANTLE};
        color: {TEXT};
        selection-background-color: {MAUVE};
        selection-color: {BASE};
        border: 1px solid {SURFACE0};
        outline: none;
    }}

    QCheckBox {{ color: {SUBTEXT1}; }}
    QCheckBox::indicator {{
        width: 16px; height: 16px; border-radius: 4px;
        background-color: {SURFACE1};
    }}
    QCheckBox::indicator:checked {{ background-color: {MAUVE}; }}

    QSpinBox {{
        background-color: {SURFACE0}; border: none; border-radius: {RADIUS};
        padding: 6px 8px; color: {TEXT};
    }}

    /* Primary (Apply) button */
    QPushButton#Primary {{
        background-color: {MAUVE};
        color: {BASE};
        border: none;
        border-radius: {RADIUS};
        padding: 11px;
        font-size: 13px;
        font-weight: 500;
    }}
    QPushButton#Primary:hover {{ background-color: {PINK}; }}
    QPushButton#Primary:disabled {{ background-color: {SURFACE1}; color: {OVERLAY1}; }}

    QPushButton {{
        background-color: {SURFACE0};
        color: {TEXT};
        border: none;
        border-radius: {RADIUS};
        padding: 8px 12px;
    }}
    QPushButton:hover {{ background-color: {SURFACE1}; }}
    QPushButton:disabled {{ color: {OVERLAY1}; }}

    /* Side panel */
    #Panel {{ background-color: {BASE}; border-left: 1px solid {SURFACE0}; }}
    #PvName {{ font-size: 13px; font-weight: 500; color: {TEXT}; }}
    #PvMeta {{ font-size: 11px; color: {OVERLAY1}; }}

    /* Footer */
    #Footer {{ background-color: {MANTLE}; border-top: 1px solid {SURFACE0}; }}
    #Footer QLabel {{ color: {OVERLAY1}; font-size: 11px; }}

    /* Wallpaper cards (see WallpaperCard.setStyleSheet for selected state) */
    #Card {{
        background-color: {SURFACE0};
        border: 2px solid transparent;
        border-radius: {RADIUS};
    }}
    #Card[selected="true"] {{ border: 2px solid {MAUVE}; }}
    #CardName {{ color: {TEXT}; font-size: 12px; }}

    QScrollArea {{ border: none; background: transparent; }}
    QScrollBar:vertical {{ background: {MANTLE}; width: 10px; margin: 0; }}
    QScrollBar::handle:vertical {{ background: {SURFACE1}; border-radius: 5px; min-height: 24px; }}
    QScrollBar::handle:vertical:hover {{ background: {SURFACE2}; }}
    QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}

    QLabel#Stub {{ color: {SUBTEXT0}; font-size: 12px; }}
    QLabel#StubHead {{ color: {TEXT}; font-size: 14px; font-weight: 500; }}
    """
