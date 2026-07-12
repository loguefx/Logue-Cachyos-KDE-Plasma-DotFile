"""Manage the login autostart entry and headless "re-apply last" behaviour."""
from __future__ import annotations

import os
from pathlib import Path

from .backend import Backend
from .config import Config
from .library import find

AUTOSTART_DIR = Path(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")) / "autostart"
AUTOSTART_FILE = AUTOSTART_DIR / "we-client-wallpaper.desktop"

_DESKTOP_TEMPLATE = """[Desktop Entry]
Type=Application
Name=Wallpaper Engine (restore wallpaper)
Comment=Re-apply the last live wallpaper at login (native Wayland, Fill)
Exec=we-client --apply-last
Icon=we-client
X-KDE-autostart-phase=2
X-GNOME-Autostart-enabled=true
NoDisplay=true
"""


def enable() -> None:
    AUTOSTART_DIR.mkdir(parents=True, exist_ok=True)
    AUTOSTART_FILE.write_text(_DESKTOP_TEMPLATE, encoding="utf-8")


def disable() -> None:
    AUTOSTART_FILE.unlink(missing_ok=True)


def is_enabled() -> bool:
    return AUTOSTART_FILE.is_file()


def sync(cfg: Config) -> None:
    if cfg.autostart:
        enable()
    else:
        disable()


def apply_last(cfg: Config) -> int:
    """Re-apply the wallpaper(s) recorded in config to their outputs.

    Runs without a GUI so it can be invoked from the autostart entry.
    Returns a process exit code (0 on success, 1 if nothing was applied).
    """
    roots = cfg.workshop_roots()
    assignments = []
    for name, state in cfg.monitors.items():
        if not state.wallpaper_id:
            continue
        wp = find(roots, state.wallpaper_id)
        if wp:
            assignments.append((name, wp))
    if not assignments:
        return 1
    backend = Backend(cfg)
    backend.apply(assignments)
    return 0
