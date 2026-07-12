"""Download Wallpaper Engine workshop items with steamcmd.

Wallpaper Engine (app 431960) workshop items are NOT free content, so an
anonymous steamcmd login cannot fetch them. The user must log in with a Steam
account that owns Wallpaper Engine. steamcmd stores the download under
``<steamcmd_dir>/steamapps/workshop/content/431960/<id>``; we locate it after
the run so the library picks it up.
"""
from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

from .config import WORKSHOP_APP_ID, Config

_ID_RE = re.compile(r"(?:id=|/)(\d{6,})")


def parse_workshop_id(text: str) -> str | None:
    """Accept a raw id or a full workshop URL and return the numeric id."""
    text = text.strip()
    if text.isdigit():
        return text
    m = _ID_RE.search(text)
    return m.group(1) if m else None


def find_steamcmd(cfg: Config) -> str | None:
    if cfg.steamcmd_path:
        p = Path(cfg.steamcmd_path).expanduser()
        if p.exists():
            return str(p)
    return shutil.which("steamcmd")


def build_command(steamcmd: str, wid: str, login: str) -> list[str]:
    account = login.strip() or "anonymous"
    return [
        steamcmd,
        "+login", account,
        "+workshop_download_item", WORKSHOP_APP_ID, wid,
        "+quit",
    ]


def download(cfg: Config, wid: str, on_line=None) -> tuple[bool, str]:
    """Run steamcmd to download a workshop item.

    ``on_line`` optionally receives each output line for live logging.
    Returns (success, combined_output).
    """
    steamcmd = find_steamcmd(cfg)
    if not steamcmd:
        return False, ("steamcmd not found. Install it (paru -S steamcmd) or set "
                       "the path in Settings.")
    cmd = build_command(steamcmd, wid, cfg.steam_login)
    lines: list[str] = []
    try:
        proc = subprocess.Popen(
            cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        )
    except OSError as exc:
        return False, str(exc)

    assert proc.stdout is not None
    for line in proc.stdout:
        lines.append(line.rstrip())
        if on_line:
            on_line(line.rstrip())
    code = proc.wait()
    output = "\n".join(lines)
    success = code == 0 and "Success" in output
    return success, output
