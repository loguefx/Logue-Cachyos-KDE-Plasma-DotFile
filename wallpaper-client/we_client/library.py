"""Scan the Steam Workshop content directory for installed wallpapers.

Each Wallpaper Engine item lives in a numbered folder containing a
``project.json`` describing its title, type (scene/video/web) and preview image.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Wallpaper:
    wid: str                 # workshop id (folder name)
    path: Path               # absolute folder path
    title: str
    type: str = "unknown"    # scene | video | web | ...
    preview: Path | None = None

    @property
    def display_type(self) -> str:
        return self.type.capitalize() if self.type else "Unknown"


def _load_project(folder: Path) -> Wallpaper | None:
    project = folder / "project.json"
    title = folder.name
    wtype = "unknown"
    preview: Path | None = None

    if project.is_file():
        try:
            data = json.loads(project.read_text(encoding="utf-8", errors="ignore"))
            title = data.get("title") or title
            wtype = (data.get("type") or "unknown").lower()
            pv = data.get("preview")
            if pv:
                candidate = folder / pv
                if candidate.is_file():
                    preview = candidate
        except (ValueError, OSError):
            pass

    if preview is None:
        for name in ("preview.jpg", "preview.png", "preview.gif", "preview.webp"):
            candidate = folder / name
            if candidate.is_file():
                preview = candidate
                break

    return Wallpaper(wid=folder.name, path=folder, title=title, type=wtype, preview=preview)


def scan(roots: list[Path]) -> list[Wallpaper]:
    """Return all wallpapers found across the given workshop content roots."""
    found: dict[str, Wallpaper] = {}
    for root in roots:
        if not root.is_dir():
            continue
        for folder in sorted(root.iterdir()):
            if not folder.is_dir():
                continue
            wp = _load_project(folder)
            if wp and wp.wid not in found:
                found[wp.wid] = wp
    return list(found.values())


def find(roots: list[Path], wid: str) -> Wallpaper | None:
    for root in roots:
        folder = root / wid
        if folder.is_dir():
            return _load_project(folder)
    return None
