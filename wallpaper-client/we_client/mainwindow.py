"""Main application window reproducing the Catppuccin Mocha mock natively."""
from __future__ import annotations

from PySide6.QtCore import QObject, Qt, QThread, Signal
from PySide6.QtGui import QColor, QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from . import autostart, library, theme, workshop
from .backend import Backend
from .config import Config
from .monitors import detect
from .widgets import FlowLayout, WallpaperCard

SCALING_MODES = ["fill", "fit", "stretch", "default"]


class _DownloadWorker(QObject):
    line = Signal(str)
    done = Signal(bool, str)

    def __init__(self, cfg: Config, wid: str):
        super().__init__()
        self._cfg = cfg
        self._wid = wid

    def run(self) -> None:
        ok, out = workshop.download(self._cfg, self._wid, on_line=self.line.emit)
        self.done.emit(ok, out)


class MainWindow(QWidget):
    def __init__(self, cfg: Config):
        super().__init__()
        self.cfg = cfg
        self.backend = Backend(cfg)
        self.monitors = detect()
        self.wallpapers: list[library.Wallpaper] = []
        self.cards: dict[str, WallpaperCard] = {}
        self.selected_id: str | None = None
        self._dl_thread: QThread | None = None

        self.setWindowTitle("Wallpaper Engine \u2014 CachyOS")
        self.resize(760, 520)
        self.setStyleSheet(theme.stylesheet())

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self._build_titlebar())
        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_wallpapers_tab(), "  Wallpapers  ")
        self.tabs.addTab(self._build_workshop_tab(), "  Workshop  ")
        self.tabs.addTab(self._build_settings_tab(), "  Settings  ")
        root.addWidget(self.tabs, 1)
        root.addWidget(self._build_footer())

        self.reload_library()

    # ---- title bar ---------------------------------------------------
    def _build_titlebar(self) -> QWidget:
        bar = QFrame()
        bar.setObjectName("TitleBar")
        lay = QHBoxLayout(bar)
        lay.setContentsMargins(15, 10, 15, 10)
        lay.setSpacing(8)

        logo = QLabel("\u25c9")  # simple mark; app icon is used by the WM
        logo.setStyleSheet(f"color:{theme.MAUVE}; font-size:16px;")
        title = QLabel("Wallpaper engine")
        title.setObjectName("TitleText")
        sub = QLabel("\u2014 CachyOS")
        sub.setObjectName("TitleSub")
        lay.addWidget(logo)
        lay.addWidget(title)
        lay.addWidget(sub)
        lay.addStretch(1)
        for c in (theme.YELLOW, theme.GREEN, theme.RED):
            dot = QLabel()
            dot.setFixedSize(11, 11)
            dot.setStyleSheet(f"background:{c}; border-radius:5px;")
            lay.addWidget(dot)
        return bar

    # ---- wallpapers tab ---------------------------------------------
    def _build_wallpapers_tab(self) -> QWidget:
        page = QWidget()
        outer = QHBoxLayout(page)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # left: search + grid
        left = QWidget()
        left_lay = QVBoxLayout(left)
        left_lay.setContentsMargins(13, 13, 13, 13)
        left_lay.setSpacing(11)

        self.search = QLineEdit()
        self.search.setPlaceholderText("Search your wallpapers")
        self.search.textChanged.connect(self._filter_cards)
        left_lay.addWidget(self.search)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.grid_host = QWidget()
        self.grid = FlowLayout(self.grid_host, margin=0, spacing=11)
        self.scroll.setWidget(self.grid_host)
        left_lay.addWidget(self.scroll, 1)
        outer.addWidget(left, 1)

        # right: preview + properties + apply
        panel = QFrame()
        panel.setObjectName("Panel")
        panel.setFixedWidth(220)
        p = QVBoxLayout(panel)
        p.setContentsMargins(13, 13, 13, 13)
        p.setSpacing(10)

        self.preview = QLabel()
        self.preview.setFixedHeight(104)
        self.preview.setScaledContents(True)
        self.preview.setStyleSheet(f"background:{theme.SURFACE0}; border-radius:8px;")
        p.addWidget(self.preview)

        self.pv_name = QLabel("No wallpaper selected")
        self.pv_name.setObjectName("PvName")
        self.pv_meta = QLabel("")
        self.pv_meta.setObjectName("PvMeta")
        p.addWidget(self.pv_name)
        p.addWidget(self.pv_meta)

        p.addWidget(self._label("Display"))
        self.monitor_combo = QComboBox()
        for m in self.monitors:
            self.monitor_combo.addItem(f"{m.name} \u00b7 {m.resolution}", m.name)
        self.monitor_combo.currentIndexChanged.connect(self._load_monitor_state)
        p.addWidget(self.monitor_combo)

        # properties
        self.audio_check = QCheckBox("Audio")
        self.audio_check.setChecked(True)
        p.addWidget(self.audio_check)

        fps_row = QHBoxLayout()
        fps_row.addWidget(self._label("FPS limit"))
        self.fps_spin = QSpinBox()
        self.fps_spin.setRange(1, 240)
        self.fps_spin.setValue(60)
        fps_row.addStretch(1)
        fps_row.addWidget(self.fps_spin)
        p.addLayout(fps_row)

        scale_row = QHBoxLayout()
        scale_row.addWidget(self._label("Scaling"))
        self.scale_combo = QComboBox()
        self.scale_combo.addItems(SCALING_MODES)
        scale_row.addStretch(1)
        scale_row.addWidget(self.scale_combo)
        p.addLayout(scale_row)

        p.addStretch(1)
        self.apply_btn = QPushButton("Apply wallpaper")
        self.apply_btn.setObjectName("Primary")
        self.apply_btn.clicked.connect(self._apply_clicked)
        p.addWidget(self.apply_btn)

        stop_btn = QPushButton("Stop wallpaper")
        stop_btn.clicked.connect(self._stop_clicked)
        p.addWidget(stop_btn)

        outer.addWidget(panel)
        self._load_monitor_state()
        return page

    def _label(self, text: str) -> QLabel:
        lbl = QLabel(text)
        lbl.setStyleSheet(f"color:{theme.SUBTEXT1}; font-size:12px;")
        return lbl

    # ---- workshop tab ------------------------------------------------
    def _build_workshop_tab(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(18, 18, 18, 18)
        lay.setSpacing(12)

        head = QLabel("Get wallpapers from the Workshop")
        head.setObjectName("StubHead")
        lay.addWidget(head)
        info = QLabel(
            "Paste a Steam Workshop URL or ID and download it via steamcmd \u2014 "
            "no need to open Wallpaper Engine. You must own Wallpaper Engine on the "
            "Steam account set in Settings."
        )
        info.setObjectName("Stub")
        info.setWordWrap(True)
        lay.addWidget(info)

        row = QHBoxLayout()
        self.ws_input = QLineEdit()
        self.ws_input.setPlaceholderText("https://steamcommunity.com/sharedfiles/... or 1845706469")
        row.addWidget(self.ws_input, 1)
        self.ws_btn = QPushButton("Download")
        self.ws_btn.setObjectName("Primary")
        self.ws_btn.clicked.connect(self._download_clicked)
        row.addWidget(self.ws_btn)
        lay.addLayout(row)

        self.ws_log = QPlainTextEdit()
        self.ws_log.setReadOnly(True)
        self.ws_log.setStyleSheet(
            f"background:{theme.CRUST}; color:{theme.SUBTEXT0}; border-radius:8px;"
            "font-family:'JetBrainsMono Nerd Font',monospace; font-size:11px;"
        )
        lay.addWidget(self.ws_log, 1)
        return page

    # ---- settings tab ------------------------------------------------
    def _build_settings_tab(self) -> QWidget:
        page = QWidget()
        grid = QGridLayout(page)
        grid.setContentsMargins(18, 18, 18, 18)
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(10)
        r = 0

        def add_row(label: str, widget: QWidget):
            nonlocal r
            grid.addWidget(self._label(label), r, 0, Qt.AlignRight)
            grid.addWidget(widget, r, 1)
            r += 1

        self.set_backend = QLineEdit(self.cfg.backend_path)
        self.set_backend.setPlaceholderText("auto-detect (linux-wallpaperengine)")
        add_row("Backend path", self.set_backend)

        self.set_steamcmd = QLineEdit(self.cfg.steamcmd_path)
        self.set_steamcmd.setPlaceholderText("auto-detect (steamcmd)")
        add_row("steamcmd path", self.set_steamcmd)

        self.set_wsdir = QLineEdit(self.cfg.extra_workshop_dir)
        self.set_wsdir.setPlaceholderText("extra workshop content dir (optional)")
        add_row("Workshop dir", self.set_wsdir)

        self.set_login = QLineEdit(self.cfg.steam_login)
        self.set_login.setPlaceholderText("Steam username that owns Wallpaper Engine")
        add_row("Steam login", self.set_login)

        self.set_scaling = QComboBox()
        self.set_scaling.addItems(SCALING_MODES)
        self.set_scaling.setCurrentText(self.cfg.default_scaling)
        add_row("Default scaling", self.set_scaling)

        self.set_wayland = QCheckBox("Prefer native Wayland (renders at true resolution)")
        self.set_wayland.setChecked(self.cfg.native_wayland)
        grid.addWidget(self.set_wayland, r, 1); r += 1

        self.set_autostart = QCheckBox("Re-apply last wallpaper at login (autostart)")
        self.set_autostart.setChecked(self.cfg.autostart)
        grid.addWidget(self.set_autostart, r, 1); r += 1

        save = QPushButton("Save settings")
        save.setObjectName("Primary")
        save.clicked.connect(self._save_settings)
        grid.addWidget(save, r, 1)
        r += 1
        grid.setRowStretch(r, 1)
        return page

    # ---- footer ------------------------------------------------------
    def _build_footer(self) -> QWidget:
        foot = QFrame()
        foot.setObjectName("Footer")
        lay = QHBoxLayout(foot)
        lay.setContentsMargins(15, 7, 15, 7)
        self.count_lbl = QLabel("0 wallpapers")
        lay.addWidget(self.count_lbl)
        lay.addStretch(1)
        mode = "Wayland \u00b7 native res" if self.cfg.native_wayland else "X11"
        lay.addWidget(QLabel(mode))
        return foot

    # ---- library / selection ----------------------------------------
    def reload_library(self) -> None:
        self.wallpapers = library.scan(self.cfg.workshop_roots())
        # rebuild cards
        while self.grid.count():
            item = self.grid.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()
        self.cards.clear()

        accents = list(theme.ACCENTS.values())
        for i, wp in enumerate(self.wallpapers):
            card = WallpaperCard(wp, accent=accents[i % len(accents)])
            card.clicked.connect(self.select)
            self.grid.addWidget(card)
            self.cards[wp.wid] = card

        self.count_lbl.setText(f"{len(self.wallpapers)} wallpapers")
        if self.wallpapers:
            self.select(self.wallpapers[0].wid)
        else:
            self.pv_name.setText("No wallpapers found")
            self.pv_meta.setText("Download some in the Workshop tab.")

    def select(self, wid: str) -> None:
        self.selected_id = wid
        wp = next((w for w in self.wallpapers if w.wid == wid), None)
        for cid, card in self.cards.items():
            card.set_selected(cid == wid)
        if not wp:
            return
        self.pv_name.setText(wp.title)
        self.pv_meta.setText(f"{wp.display_type} \u00b7 {wp.wid}")
        if wp.preview and wp.preview.is_file():
            self.preview.setPixmap(QPixmap(str(wp.preview)))
        else:
            pix = QPixmap(190, 104)
            pix.fill(QColor(theme.SURFACE0))
            self.preview.setPixmap(pix)

    def _filter_cards(self, text: str) -> None:
        text = text.lower().strip()
        for wp in self.wallpapers:
            card = self.cards.get(wp.wid)
            if card:
                card.setVisible(text in wp.title.lower())

    def _current_monitor(self) -> str:
        return self.monitor_combo.currentData() or (self.monitors[0].name if self.monitors else "DP-1")

    def _load_monitor_state(self) -> None:
        state = self.cfg.monitor(self._current_monitor())
        self.audio_check.setChecked(state.audio)
        self.fps_spin.setValue(state.fps)
        self.scale_combo.setCurrentText(state.scaling or self.cfg.default_scaling)

    # ---- actions -----------------------------------------------------
    def _apply_clicked(self) -> None:
        if not self.selected_id:
            return
        name = self._current_monitor()
        state = self.cfg.monitor(name)
        state.wallpaper_id = self.selected_id
        state.audio = self.audio_check.isChecked()
        state.fps = self.fps_spin.value()
        state.scaling = self.scale_combo.currentText()
        self.cfg.save()

        roots = self.cfg.workshop_roots()
        assignments = []
        for mname, mstate in self.cfg.monitors.items():
            if mstate.wallpaper_id:
                wp = library.find(roots, mstate.wallpaper_id)
                if wp:
                    assignments.append((mname, wp))
        try:
            cmd = self.backend.apply(assignments)
        except FileNotFoundError as exc:
            QMessageBox.warning(self, "Backend missing", str(exc))
            return
        self.count_lbl.setText(f"{len(self.wallpapers)} wallpapers \u00b7 1 active")
        self.setWindowTitle("Wallpaper Engine \u2014 applied: " + " ".join(cmd[-3:]))

    def _stop_clicked(self) -> None:
        self.backend.stop()
        for state in self.cfg.monitors.values():
            state.wallpaper_id = ""
        self.cfg.save()
        self.count_lbl.setText(f"{len(self.wallpapers)} wallpapers")

    def _download_clicked(self) -> None:
        wid = workshop.parse_workshop_id(self.ws_input.text())
        if not wid:
            QMessageBox.warning(self, "Invalid input", "Enter a Workshop URL or numeric id.")
            return
        self.ws_btn.setEnabled(False)
        self.ws_log.clear()
        self.ws_log.appendPlainText(f"Downloading {wid} via steamcmd...")

        self._dl_thread = QThread()
        self._worker = _DownloadWorker(self.cfg, wid)
        self._worker.moveToThread(self._dl_thread)
        self._dl_thread.started.connect(self._worker.run)
        self._worker.line.connect(self.ws_log.appendPlainText)
        self._worker.done.connect(self._download_done)
        self._dl_thread.start()

    def _download_done(self, ok: bool, output: str) -> None:
        self.ws_btn.setEnabled(True)
        if self._dl_thread:
            self._dl_thread.quit()
            self._dl_thread.wait()
        self.ws_log.appendPlainText("\n" + ("Download complete." if ok else "Download failed."))
        if ok:
            self.reload_library()
            self.tabs.setCurrentIndex(0)

    def _save_settings(self) -> None:
        self.cfg.backend_path = self.set_backend.text().strip()
        self.cfg.steamcmd_path = self.set_steamcmd.text().strip()
        self.cfg.extra_workshop_dir = self.set_wsdir.text().strip()
        self.cfg.steam_login = self.set_login.text().strip()
        self.cfg.default_scaling = self.set_scaling.currentText()
        self.cfg.native_wayland = self.set_wayland.isChecked()
        self.cfg.autostart = self.set_autostart.isChecked()
        self.cfg.save()
        autostart.sync(self.cfg)
        self.reload_library()
        QMessageBox.information(self, "Saved", "Settings saved.")
