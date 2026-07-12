# Logue's CachyOS / KDE Plasma Dotfiles

Personal post-install setup for **CachyOS** (Arch-based, rolling) running
**KDE Plasma 6 on Wayland** with an **AMD GPU** (Mesa/RADV). Theme:
**Catppuccin Mocha, mauve accent**.

It gives you, in one run:

- A themed desktop (Catppuccin Mocha global theme, colours, cursors, icons,
  Kvantum, GTK, btop) applied automatically.
- Gaming tweaks (persistent Mesa shader cache, gamemode/mangohud installed).
- A **native live-wallpaper client** (PySide6/Qt6) that drives
  [Almamu/linux-wallpaperengine](https://github.com/Almamu/linux-wallpaperengine)
  and downloads Workshop wallpapers via `steamcmd` — rendering at your monitor's
  **true resolution** on Wayland (not forced to 1080p), with per-monitor apply
  and login autostart.

> ⚠️ Designed for a fresh CachyOS install. Read the config block at the top of
> `cachyos-setup.sh` before running, and always do a `--dry-run` first.

---

## Repository layout

| Path | What it is |
|------|------------|
| `cachyos-setup.sh` | Idempotent, section-based post-install script (run as your normal user, **not** root). |
| `wallpaper-client/` | The native Catppuccin Mocha Wallpaper Engine client (PySide6). See its own [README](wallpaper-client/README.md). |
| `wallpaper-client-mockup.html` | **Design reference only** for the client's look. Not shipped as the app. |

---

## Quick start

```bash
git clone https://github.com/loguefx/Logue-Cachyos-KDE-Plasma-DotFile.git
cd Logue-Cachyos-KDE-Plasma-DotFile
chmod +x cachyos-setup.sh

# 1) ALWAYS preview first — prints every command, changes nothing:
./cachyos-setup.sh --dry-run all

# 2) Run everything, confirming before each section:
./cachyos-setup.sh

# ...or run the whole thing unattended:
./cachyos-setup.sh --all
```

### Run only specific parts

```bash
./cachyos-setup.sh --list          # show available sections
./cachyos-setup.sh kde             # just apply the Catppuccin theme
./cachyos-setup.sh gaming kde      # gaming tweaks + theme
./cachyos-setup.sh wallpaper       # install the wallpaper client + autostart
./cachyos-setup.sh --dry-run kde   # preview a single section
```

**Sections:** `update  native  aur  flatpak  services  gaming  kde  wallpaper  dotfiles  maintain`

---

## What each section does

- **update** — `pacman -Syu`.
- **native** — installs repo packages (dev tools, kitty, theming deps,
  `pyside6`/`qt6-imageformats` for the wallpaper client, gaming stack, apps).
- **aur** — installs AUR packages via `paru` (auto-installs `paru` if missing):
  `linux-wallpaperengine-git`, `steamcmd`, and the Catppuccin
  cursor/Kvantum/papirus-folders/GTK themes.
- **flatpak / services** — optional; empty by default (edit the CONFIG block).
- **gaming** — sets a large `MESA_SHADER_CACHE_MAX_SIZE` (default `50G`) in
  `/etc/environment` so AMD/RADV shaders stay cached and stop recompiling every
  launch (the "Processing Vulkan shaders" stutter). Updates the value in place if
  you change it, and prints the Steam pre-caching settings to enable. Applies on
  next login. gamemode/mangohud come from the package list.
- **kde** — clones [`catppuccin/kde`](https://github.com/catppuccin/kde) and runs
  its `install.sh` (Mocha + Mauve) to register and apply the global theme
  `Catppuccin-Mocha-Mauve`, then applies the colour scheme, cursor, papirus
  folder colour, Kvantum and GTK themes, and the btop theme.
- **wallpaper** — installs the native client (`wallpaper-client/install-local.sh`)
  and adds a `~/.config/autostart` entry that re-applies your last wallpaper on
  login (native Wayland, Fill scaling).
- **dotfiles** — optional: clone your own dotfiles repo (set `DOTFILES_REPO`).
- **maintain** — keeps the system tidy: trims the pacman cache (keeps a couple of
  versions) and enables the weekly `paccache.timer`, removes orphan packages,
  caps the systemd journal size, and clears the thumbnail cache. It deliberately
  **preserves the Mesa/Steam shader caches** so gaming performance isn't reset.

---

## Configuration

Everything you'd normally change lives in the **CONFIG block** at the top of
`cachyos-setup.sh`:

- `PACMAN_PKGS`, `AUR_PKGS`, `FLATPAK_PKGS`, `SERVICES` — package/service lists.
- `MESA_SHADER_CACHE_MAX_SIZE` — AMD/Mesa shader cache cap (default `50G`).
- `MAINT_PACCACHE_KEEP` / `MAINT_JOURNAL_MAX_SIZE` — cleanup tuning for `maintain`.
- `CATPPUCCIN_FLAVOR` / `CATPPUCCIN_ACCENT` — theme flavour/accent
  (default `mocha` / `mauve`).
- `DOTFILES_REPO` — optional dotfiles git repo.

---

## The wallpaper client

A real desktop app (opens from the launcher, ships a `.desktop` + icon, runs
offline — no browser). Browse your library, apply per monitor, download from the
Workshop with `steamcmd`, and it remembers the last wallpaper across reboots.

```bash
we-client                 # open the GUI
we-client --apply-last    # headless: re-apply saved wallpapers (login hook)
```

Full details in [`wallpaper-client/README.md`](wallpaper-client/README.md).

---

## Requirements / notes

- CachyOS or Arch with `pacman`; KDE Plasma 6 on Wayland; AMD GPU.
- You must **own Wallpaper Engine on Steam** to download Workshop wallpapers
  (set your Steam login in the client's Settings tab).
- KDE tip: set the Plasma desktop wallpaper to a plain colour so the live
  wallpaper is visible underneath.
- The script never runs as root; it uses `sudo` only where needed.

## License

Personal configuration. The bundled wallpaper client is GPL-3.0-or-later.
