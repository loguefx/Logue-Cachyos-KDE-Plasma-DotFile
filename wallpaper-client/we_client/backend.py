"""Drive Almamu/linux-wallpaperengine.

The resolution fix: on a Wayland session the backend renders through
``wlr-layer-shell`` at the output's *native* resolution as long as it is bound
to a real output with ``--screen-root`` and NOT run in a fixed ``--window``.
Passing ``--scaling fill`` makes the wallpaper cover the whole output. This is
what stops wallpapers from being locked to 1080p.

There is deliberately no ``--native-wayland`` flag (it does not exist in the
backend); "native Wayland" is achieved by running inside the Wayland session
and letting the backend pick the Wayland windowing path automatically.
"""
from __future__ import annotations

import os
import shutil
import signal
import subprocess
from pathlib import Path

from .config import Config
from .library import Wallpaper

BACKEND_CANDIDATES = ["linux-wallpaperengine"]


def find_backend(cfg: Config) -> str | None:
    if cfg.backend_path and Path(os.path.expanduser(cfg.backend_path)).exists():
        return os.path.expanduser(cfg.backend_path)
    for name in BACKEND_CANDIDATES:
        found = shutil.which(name)
        if found:
            return found
    return None


def build_command(backend: str, assignments: list[tuple[str, Wallpaper]], cfg: Config) -> list[str]:
    """Build a single linux-wallpaperengine invocation for all assigned outputs.

    ``assignments`` is a list of (monitor_name, Wallpaper). Per-output ``scaling``
    precedes each ``--screen-root``/``--bg`` group, mirroring the backend's own
    documented multi-monitor syntax. Audio/fps are applied globally from the
    first assignment (the backend treats them as global options).
    """
    cmd: list[str] = [backend]

    if assignments:
        primary = cfg.monitor(assignments[0][0])
        if not primary.audio:
            cmd.append("--silent")
        if primary.fps:
            cmd += ["--fps", str(primary.fps)]

    for name, wp in assignments:
        state = cfg.monitor(name)
        cmd += ["--scaling", state.scaling or cfg.default_scaling]
        cmd += ["--screen-root", name]
        cmd += ["--bg", wp.wid]
    return cmd


class Backend:
    """Owns the single long-running backend process."""

    def __init__(self, cfg: Config):
        self.cfg = cfg
        self._proc: subprocess.Popen | None = None

    def is_running(self) -> bool:
        return self._proc is not None and self._proc.poll() is None

    def _env(self) -> dict[str, str]:
        env = dict(os.environ)
        if self.cfg.native_wayland:
            # Nudge SDL/GLFW toward Wayland; harmless if already set.
            env.setdefault("SDL_VIDEODRIVER", "wayland")
        return env

    def apply(self, assignments: list[tuple[str, Wallpaper]]) -> list[str]:
        """(Re)start the backend with the given per-output assignments.

        Returns the command that was launched (also handy for dry runs/logging).
        """
        backend = find_backend(self.cfg)
        if not backend:
            raise FileNotFoundError(
                "linux-wallpaperengine not found. Install it "
                "(paru -S linux-wallpaperengine-git) or set the path in Settings."
            )
        cmd = build_command(backend, assignments, self.cfg)
        self.stop()
        # Detach into its own process group so it keeps running independently and
        # we can signal the whole group on stop.
        self._proc = subprocess.Popen(
            cmd,
            env=self._env(),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        return cmd

    def stop(self) -> None:
        # Kill any pre-existing instance we didn't launch, plus our own.
        if self.is_running() and self._proc is not None:
            try:
                os.killpg(os.getpgid(self._proc.pid), signal.SIGTERM)
            except (ProcessLookupError, PermissionError, OSError):
                self._proc.terminate()
            try:
                self._proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self._proc.kill()
        self._proc = None

    def list_properties(self, wp: Wallpaper) -> str:
        backend = find_backend(self.cfg)
        if not backend:
            return ""
        try:
            return subprocess.run(
                [backend, "--list-properties", wp.wid],
                capture_output=True, text=True, timeout=15,
            ).stdout
        except (subprocess.SubprocessError, OSError):
            return ""


def stop_all() -> None:
    """Best-effort kill of any stray backend process (used before autostart)."""
    exe = shutil.which("pkill")
    if exe:
        subprocess.run([exe, "-f", "linux-wallpaperengine"], check=False)
