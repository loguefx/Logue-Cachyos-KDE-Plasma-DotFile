"""Detect connected outputs on KDE Plasma 6 (Wayland).

Primary source is `kscreen-doctor -o --json` (ships with KDE Plasma). Falls back
to `wlr-randr` and finally to a single synthetic output so the UI still works.
"""
from __future__ import annotations

import json
import shutil
import subprocess
from dataclasses import dataclass


@dataclass
class Monitor:
    name: str            # connector, e.g. "DP-1" (what --screen-root expects)
    width: int = 0
    height: int = 0
    enabled: bool = True

    @property
    def resolution(self) -> str:
        if self.width and self.height:
            return f"{self.width}\u00d7{self.height}"
        return "unknown"


def _from_kscreen_doctor() -> list[Monitor]:
    exe = shutil.which("kscreen-doctor")
    if not exe:
        return []
    try:
        out = subprocess.run(
            [exe, "-o", "--json"],
            capture_output=True, text=True, timeout=5, check=True,
        ).stdout
        data = json.loads(out)
    except (subprocess.SubprocessError, ValueError, OSError):
        return []

    monitors: list[Monitor] = []
    for o in data.get("outputs", []):
        if not o.get("connected", True):
            continue
        name = o.get("name", "")
        w = h = 0
        # Current mode -> resolution.
        cur = o.get("currentModeId")
        for m in o.get("modes", []):
            if m.get("id") == cur:
                size = m.get("size", {})
                w, h = size.get("width", 0), size.get("height", 0)
                break
        monitors.append(Monitor(name=name, width=w, height=h, enabled=o.get("enabled", True)))
    return monitors


def _from_wlr_randr() -> list[Monitor]:
    exe = shutil.which("wlr-randr")
    if not exe:
        return []
    try:
        out = subprocess.run(
            [exe], capture_output=True, text=True, timeout=5, check=True,
        ).stdout
    except (subprocess.SubprocessError, OSError):
        return []

    monitors: list[Monitor] = []
    current: Monitor | None = None
    for line in out.splitlines():
        if line and not line[0].isspace():
            name = line.split()[0]
            current = Monitor(name=name)
            monitors.append(current)
        elif current is not None and "current" in line:
            # e.g. "  2560x1440 px, 59.951 Hz (current)"
            try:
                res = line.strip().split(" ")[0]
                w, h = res.lower().split("x")
                current.width, current.height = int(w), int(h)
            except ValueError:
                pass
    return monitors


def detect() -> list[Monitor]:
    for source in (_from_kscreen_doctor, _from_wlr_randr):
        monitors = source()
        if monitors:
            return monitors
    # Last resort so the UI is still usable for configuration.
    return [Monitor(name="DP-1")]
