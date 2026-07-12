"""Persistent settings + per-monitor state for the wallpaper client.

Stored as JSON under $XDG_CONFIG_HOME/we-client/config.json so the last applied
wallpaper can be re-applied at login by the autostart entry.
"""
from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path


def _config_dir() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    return Path(base) / "we-client"


CONFIG_PATH = _config_dir() / "config.json"

# Default Steam Workshop content roots for Wallpaper Engine (app id 431960).
# Mirrors the locations Almamu/linux-wallpaperengine auto-detects.
DEFAULT_WORKSHOP_ROOTS = [
    "~/.local/share/Steam/steamapps/workshop/content/431960",
    "~/.steam/steam/steamapps/workshop/content/431960",
    "~/.steam/root/steamapps/workshop/content/431960",
    "~/.var/app/com.valvesoftware.Steam/data/Steam/steamapps/workshop/content/431960",
    "~/snap/steam/common/.local/share/Steam/steamapps/workshop/content/431960",
]

WORKSHOP_APP_ID = "431960"


@dataclass
class MonitorState:
    """The wallpaper + properties currently assigned to one output."""
    wallpaper_id: str = ""
    audio: bool = True
    fps: int = 60
    scaling: str = "fill"  # stretch | fit | fill | default


@dataclass
class Config:
    # Path to the linux-wallpaperengine binary (auto-detected if empty).
    backend_path: str = ""
    # Path to steamcmd (auto-detected if empty).
    steamcmd_path: str = ""
    # Extra workshop content dir to scan in addition to the defaults.
    extra_workshop_dir: str = ""
    # Steam login used for steamcmd workshop downloads (WE must be owned).
    steam_login: str = ""
    # Force the backend to use the Wayland backend (native resolution).
    native_wayland: bool = True
    # Default scaling used when a wallpaper is first applied.
    default_scaling: str = "fill"
    # Re-apply the last wallpaper(s) on login.
    autostart: bool = True
    # Per-output state, keyed by connector name (e.g. "DP-1").
    monitors: dict[str, MonitorState] = field(default_factory=dict)

    # ---- persistence -------------------------------------------------
    @classmethod
    def load(cls) -> "Config":
        try:
            raw = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        except (FileNotFoundError, ValueError):
            return cls()
        monitors = {
            name: MonitorState(**data)
            for name, data in (raw.pop("monitors", {}) or {}).items()
        }
        known = {f for f in cls.__dataclass_fields__ if f != "monitors"}
        clean = {k: v for k, v in raw.items() if k in known}
        cfg = cls(**clean)
        cfg.monitors = monitors
        return cfg

    def save(self) -> None:
        CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        data = asdict(self)
        tmp = CONFIG_PATH.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
        tmp.replace(CONFIG_PATH)

    def monitor(self, name: str) -> MonitorState:
        state = self.monitors.get(name)
        if state is None:
            state = MonitorState(scaling=self.default_scaling)
            self.monitors[name] = state
        return state

    def workshop_roots(self) -> list[Path]:
        roots = list(DEFAULT_WORKSHOP_ROOTS)
        if self.extra_workshop_dir:
            roots.insert(0, self.extra_workshop_dir)
        return [Path(os.path.expanduser(r)) for r in roots]
