"""Entry point: GUI by default, or headless --apply-last for autostart."""
from __future__ import annotations

import argparse
import sys

from . import autostart
from .config import Config


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="we-client", description="Wallpaper Engine client for CachyOS / KDE")
    parser.add_argument(
        "--apply-last",
        action="store_true",
        help="Re-apply the last wallpaper(s) headlessly and exit (used at login).",
    )
    args = parser.parse_args(argv)

    cfg = Config.load()

    if args.apply_last:
        return autostart.apply_last(cfg)

    # Import Qt lazily so --apply-last works without a display server up yet.
    from PySide6.QtWidgets import QApplication

    from .mainwindow import MainWindow

    app = QApplication(sys.argv[:1])
    app.setApplicationName("Wallpaper Engine")
    app.setDesktopFileName("we-client")
    window = MainWindow(cfg)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
