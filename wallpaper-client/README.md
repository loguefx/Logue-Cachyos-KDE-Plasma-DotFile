# Wallpaper Engine client (native, Catppuccin Mocha)

A real **desktop application** (PySide6 / Qt6) for browsing, applying and
downloading live wallpapers on **CachyOS / KDE Plasma 6 (Wayland)**. It is the
native implementation of `wallpaper-client-mockup.html` — the HTML file is only a
design reference; this is the shipped product.

It shells out to:

- **[Almamu/linux-wallpaperengine](https://github.com/Almamu/linux-wallpaperengine)** — renders the wallpapers.
- **steamcmd** — downloads Workshop items (you must own Wallpaper Engine on Steam).

## Why native (not the HTML mock)

The HTML mock cannot launch processes, read the Workshop directory or detect
monitors — a browser sandbox forbids it. This app opens as its own window from
the launcher, ships a `.desktop` entry + icon, runs offline, and calls the
system directly.

## The resolution fix

`linux-wallpaperengine` has **no `--native-wayland` flag**. On a Wayland session
it already renders through `wlr-layer-shell` at each output's *true* resolution
— provided it is bound to a real output with `--screen-root <name>` and is **not**
run in a fixed `--window` (which is what forces 1080p). This client always uses:

```
linux-wallpaperengine --scaling fill --screen-root <OUTPUT> --bg <id>
```

with one `--scaling/--screen-root/--bg` group per monitor, so every display gets
its wallpaper at native resolution.

> KDE tip: set the Plasma desktop wallpaper to a plain colour so the layer-shell
> wallpaper is visible underneath.

## Features

- **Wallpapers** tab: grid of your installed wallpapers with live preview,
  per-monitor selection, and Audio / FPS / Scaling controls.
- **Workshop** tab: paste a Workshop URL or ID and download via `steamcmd`.
- **Settings** tab: backend/steamcmd paths, Steam login, default scaling,
  native-Wayland toggle, and autostart.
- Remembers the last wallpaper per output and re-applies it at login
  (`we-client --apply-last` from an autostart entry).

## Install

Requires the system Qt bindings: `sudo pacman -S --needed pyside6`, plus
`linux-wallpaperengine-git` and `steamcmd` from the AUR.

Per-user (no root), used by `cachyos-setup.sh`:

```bash
./install-local.sh
```

System-wide (optional): `makepkg -si` using the included `PKGBUILD`.

## Run

```bash
we-client                 # open the GUI
we-client --apply-last    # headless: re-apply saved wallpapers (login hook)
```
