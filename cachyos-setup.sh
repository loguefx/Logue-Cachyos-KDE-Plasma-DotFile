#!/usr/bin/env bash
#
# cachyos-setup.sh — my personal CachyOS post-install script
# --------------------------------------------------------------
# Usage:
#   ./cachyos-setup.sh                 # run every section, with a confirm before each
#   ./cachyos-setup.sh --all           # run everything, no per-section prompts
#   ./cachyos-setup.sh gaming kde      # run only the named sections
#   ./cachyos-setup.sh --dry-run all   # print what WOULD run, change nothing
#   ./cachyos-setup.sh --list          # list available sections
#
# Sections: update  native  aur  flatpak  services  gaming  kde  wallpaper  dotfiles  maintain
#
# Design rules:
#   - Never run the whole script as root (it uses sudo only where needed).
#   - Safe to re-run: --needed + existence checks make it idempotent.
#   - Everything you'd actually change lives in the CONFIG block below.

set -euo pipefail

# =====================================================================
# CONFIG — THIS is the part you edit. Everything below is just plumbing.
# =====================================================================

# Native repo + chaotic-aur packages (CachyOS has chaotic-aur enabled).
PACMAN_PKGS=(
  # --- core / dev ---
  git base-devel wget curl unzip rsync
  neovim fastfetch btop
  # --- terminal / shell ---
  kitty
  # --- desktop / theming (Catppuccin Mocha) ---
  papirus-icon-theme kvantum ttf-jetbrains-mono-nerd inter-font
  # --- wallpaper client (native PySide6 app in ./wallpaper-client) ---
  #     'pyside6' is in extra (verified 6.11.1); we use the system copy so the
  #     app installs offline without a huge PyPI download. python is a dep of it.
  #     qt6-imageformats adds webp/etc so Workshop preview thumbnails render.
  python pyside6 qt6-imageformats
  # --- gaming ---
  steam gamemode lib32-gamemode mangohud lib32-mangohud goverlay
  # --- apps ---
  firefox obs-studio kdeconnect
  # --- backups (see /etc/environment note in gaming section) ---
  flatpak
)

# AUR packages (installed via paru/yay). Names verified against the AUR RPC.
AUR_PKGS=(
  # Wallpaper Engine rendering backend (Almamu). REQUIRED by our client.
  linux-wallpaperengine-git
  # Workshop downloads (not in official repos; AUR only).
  steamcmd
  # Third-party GUI we no longer need — we ship our own native client in
  # ./wallpaper-client. Left here (commented) for reference/verification:
  # simple-linux-wallpaperengine-gui-git   # exists (maintainer: Maxnights), Python
  # --- Catppuccin Mocha theming (all verified present on the AUR) ---
  catppuccin-cursors-mocha
  kvantum-theme-catppuccin-git
  papirus-folders-catppuccin-git
  catppuccin-gtk-theme-mocha
  # Editors / tools you use:
  # visual-studio-code-bin
  # cursor-bin
)

# Flatpak app IDs (leave empty if you don't want any).
FLATPAK_PKGS=(
  # com.discordapp.Discord
  # md.obsidian.Obsidian
)

# systemd services to enable (--now). Comment out what you don't want.
SERVICES=(
  # sshd
  # docker
)

# --- Gaming / AMD shader cache ---
# Mesa/RADV keeps a persistent on-disk shader cache. Its default cap (1G) is far
# too small for a big Steam library, so shaders get evicted and recompiled on
# every launch (the "Processing Vulkan shaders" stutter). A large cap keeps them
# cached between launches. This is DISK space — set it to whatever you can spare.
MESA_SHADER_CACHE_MAX_SIZE="50G"

# --- Maintenance section (cleanup) ---
MAINT_PACCACHE_KEEP=2            # keep this many old versions of each package
MAINT_JOURNAL_MAX_SIZE="500M"    # cap systemd journal disk usage

# Catppuccin flavor + accent used across the whole theme (kde section).
CATPPUCCIN_FLAVOR="mocha"     # latte | frappe | macchiato | mocha
CATPPUCCIN_ACCENT="mauve"     # mauve | blue | pink | teal | peach | ...

# Optional: your dotfiles repo (leave blank to skip the dotfiles section).
DOTFILES_REPO=""              # e.g. "https://github.com/you/dotfiles.git"
DOTFILES_DIR="$HOME/.dotfiles"

# =====================================================================
# PLUMBING — you shouldn't need to touch anything past here.
# =====================================================================

DRY_RUN=0
# Directory this script lives in (so section_wallpaper can find ./wallpaper-client).
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
c_reset=$'\e[0m'; c_blue=$'\e[1;34m'; c_green=$'\e[1;32m'; c_yellow=$'\e[1;33m'; c_red=$'\e[1;31m'

log()  { printf '%s==>%s %s\n' "$c_blue"  "$c_reset" "$*"; }
ok()   { printf '%s  ✓%s %s\n' "$c_green" "$c_reset" "$*"; }
warn() { printf '%s  !%s %s\n' "$c_yellow" "$c_reset" "$*"; }
die()  { printf '%s  ✗%s %s\n' "$c_red"   "$c_reset" "$*" >&2; exit 1; }

run() {  # run a command, or just print it in dry-run mode
  if [[ $DRY_RUN -eq 1 ]]; then printf '   [dry-run] %s\n' "$*"; else "$@"; fi
}

# Set KEY=VALUE in /etc/environment idempotently (replace the line if the key is
# already present, otherwise append). /etc/environment is parsed by PAM — it is
# NOT a shell, so values must be literal (no $HOME / command substitution).
set_environment_var() {
  local key="$1" val="$2"
  if grep -q "^${key}=" /etc/environment 2>/dev/null; then
    run sudo sed -i "s|^${key}=.*|${key}=${val}|" /etc/environment
  else
    run bash -c "echo '${key}=${val}' | sudo tee -a /etc/environment >/dev/null"
  fi
}

confirm() {  # confirm "message"  -> returns 0 if yes
  [[ ${ASSUME_YES:-0} -eq 1 ]] && return 0
  read -rp "   Run section '$1'? [Y/n] " r; [[ -z "$r" || "$r" =~ ^[Yy]$ ]]
}

preflight() {
  [[ $EUID -eq 0 ]] && die "Don't run this as root. It uses sudo where needed."
  command -v pacman >/dev/null || die "pacman not found — is this Arch/CachyOS?"
  ping -c1 -W3 archlinux.org >/dev/null 2>&1 || warn "No network? Package steps may fail."
}

ensure_aur_helper() {
  if command -v paru >/dev/null; then AUR=paru
  elif command -v yay >/dev/null; then AUR=yay
  else
    log "No AUR helper found — installing paru"
    run sudo pacman -S --needed --noconfirm base-devel git
    local tmp; tmp="$(mktemp -d)"
    run git clone https://aur.archlinux.org/paru.git "$tmp/paru"
    if [[ $DRY_RUN -eq 1 ]]; then
      printf '   [dry-run] cd %s/paru && makepkg -si --noconfirm\n' "$tmp"
    else
      ( cd "$tmp/paru" && makepkg -si --noconfirm )
    fi
    AUR=paru
  fi
}

# ---------------------------------------------------------------------
# Sections
# ---------------------------------------------------------------------

section_update()  { log "Updating system"; run sudo pacman -Syu --noconfirm; }

section_native() {
  ((${#PACMAN_PKGS[@]})) || { warn "PACMAN_PKGS empty — skipping"; return; }
  log "Installing ${#PACMAN_PKGS[@]} native packages"
  run sudo pacman -S --needed --noconfirm "${PACMAN_PKGS[@]}"
}

section_aur() {
  ((${#AUR_PKGS[@]})) || { warn "AUR_PKGS empty — skipping"; return; }
  ensure_aur_helper
  log "Installing ${#AUR_PKGS[@]} AUR packages via $AUR"
  run "$AUR" -S --needed --noconfirm "${AUR_PKGS[@]}"
}

section_flatpak() {
  ((${#FLATPAK_PKGS[@]})) || { warn "FLATPAK_PKGS empty — skipping"; return; }
  command -v flatpak >/dev/null || run sudo pacman -S --needed --noconfirm flatpak
  run flatpak remote-add --if-not-exists flathub \
    https://flathub.org/repo/flathub.flatpakrepo
  log "Installing ${#FLATPAK_PKGS[@]} flatpaks"
  for app in "${FLATPAK_PKGS[@]}"; do run flatpak install -y flathub "$app"; done
}

section_services() {
  ((${#SERVICES[@]})) || { warn "SERVICES empty — skipping"; return; }
  for svc in "${SERVICES[@]}"; do
    log "Enabling $svc"; run sudo systemctl enable --now "$svc"
  done
}

section_gaming() {
  log "Applying gaming tweaks"
  # Persist a large Mesa/RADV shader cache so shaders stop recompiling every
  # launch. Updates the value in place if you change it later. Takes effect on
  # next login (PAM reads /etc/environment at session start).
  log "Setting MESA_SHADER_CACHE_MAX_SIZE=$MESA_SHADER_CACHE_MAX_SIZE (was 1G by default)"
  set_environment_var MESA_SHADER_CACHE_MAX_SIZE "$MESA_SHADER_CACHE_MAX_SIZE"
  ok "Shader cache cap set — log out/in for it to apply. The 'maintain' section"
  ok "  is configured to NOT delete the Mesa/Steam shader caches."

  # Steam also does its own shader pre-caching (downloaded pipeline caches under
  # ~/.local/share/Steam/steamapps/shadercache). Keep it enabled for smoothness:
  ok "Steam tip: Settings ▸ Downloads ▸ enable 'Shader Pre-Caching' and 'Allow"
  ok "  background processing of Vulkan shaders' so precompiles happen up front."

  # gamemode is installed via PACMAN_PKGS; nothing to enable, it's on-demand.
  ok "Add 'gamemoderun %command%' to a game's Steam launch options to use gamemode."
}

section_maintain() {
  log "System maintenance / cleanup"

  # 1. Package cache: trim now and enable the weekly paccache timer so the cache
  #    can't grow without bound. (paccache ships with pacman-contrib.)
  command -v paccache >/dev/null || run sudo pacman -S --needed --noconfirm pacman-contrib
  log "Trimming package cache (keep $MAINT_PACCACHE_KEEP versions; drop uninstalled)"
  run sudo paccache -rk"$MAINT_PACCACHE_KEEP"   # keep N newest of installed pkgs
  run sudo paccache -ruk0                        # remove ALL cached uninstalled pkgs
  run sudo systemctl enable --now paccache.timer # weekly automatic trim

  # 2. Orphans: packages pulled in as deps that nothing needs anymore.
  local orphans
  orphans="$(pacman -Qtdq 2>/dev/null || true)"
  if [[ -n "$orphans" ]]; then
    log "Removing orphan packages:"; printf '     %s\n' $orphans
    run sudo pacman -Rns --noconfirm $orphans
  else
    ok "No orphan packages"
  fi

  # 3. Systemd journal: cap on-disk size (persistent drop-in) + vacuum now.
  log "Capping journal size at $MAINT_JOURNAL_MAX_SIZE"
  run sudo mkdir -p /etc/systemd/journald.conf.d
  run bash -c "printf '[Journal]\nSystemMaxUse=%s\n' '$MAINT_JOURNAL_MAX_SIZE' \
    | sudo tee /etc/systemd/journald.conf.d/00-maxuse.conf >/dev/null"
  run sudo journalctl --vacuum-size="$MAINT_JOURNAL_MAX_SIZE"

  # 4. User caches: clear the thumbnail cache only. We deliberately do NOT touch
  #    ~/.cache/mesa_shader_cache* or Steam's shadercache — wiping those would
  #    bring back the "recompile shaders every launch" problem we just fixed.
  if [[ -d "$HOME/.cache/thumbnails" ]]; then
    log "Clearing thumbnail cache"
    run bash -c "rm -rf \"$HOME/.cache/thumbnails\"/*"
  fi
  ok "Kept Mesa/Steam shader caches intact."
}

# Map a Catppuccin flavour/accent name to the numeric codes catppuccin/kde's
# install.sh expects (verified against its case statements, 2026-07).
#   flavour: 1=Mocha 2=Macchiato 3=Frappe 4=Latte
#   accent : 1=Rosewater 2=Flamingo 3=Pink 4=Mauve 5=Red 6=Maroon 7=Peach
#            8=Yellow 9=Green 10=Teal 11=Sky 12=Sapphire 13=Blue 14=Lavender
ctp_flavour_num() {
  case "$1" in
    mocha) echo 1 ;; macchiato) echo 2 ;; frappe) echo 3 ;; latte) echo 4 ;;
    *) echo "" ;;
  esac
}
ctp_accent_num() {
  case "$1" in
    rosewater) echo 1 ;; flamingo) echo 2 ;; pink) echo 3 ;; mauve) echo 4 ;;
    red) echo 5 ;; maroon) echo 6 ;; peach) echo 7 ;; yellow) echo 8 ;;
    green) echo 9 ;; teal) echo 10 ;; sky) echo 11 ;; sapphire) echo 12 ;;
    blue) echo 13 ;; lavender) echo 14 ;; *) echo "" ;;
  esac
}

CATPPUCCIN_KDE_REPO="https://github.com/catppuccin/kde"
CATPPUCCIN_KDE_DIR="$HOME/.local/src/catppuccin-kde"
CATPPUCCIN_WINDECO=1   # 1=Modern  2=Classic  (Aurorae window decoration)

# Install the Catppuccin KDE global look-and-feel theme (once). This clones the
# upstream repo and runs its install.sh in non-interactive 'auto' mode, which
# builds + registers the global theme, colour scheme and cursors, then applies
# them. Registers global theme id "Catppuccin-<Flavour>-<Accent>".
install_catppuccin_kde() {
  local flav acc
  flav="$(ctp_flavour_num "$CATPPUCCIN_FLAVOR")"
  acc="$(ctp_accent_num "$CATPPUCCIN_ACCENT")"
  [[ -z "$flav" || -z "$acc" ]] && { warn "Unknown flavour/accent — skipping global theme install"; return 1; }

  run mkdir -p "$(dirname "$CATPPUCCIN_KDE_DIR")"
  if [[ -d "$CATPPUCCIN_KDE_DIR/.git" ]]; then
    run git -C "$CATPPUCCIN_KDE_DIR" pull --ff-only
  else
    run git clone --depth=1 "$CATPPUCCIN_KDE_REPO" "$CATPPUCCIN_KDE_DIR"
  fi
  # <flavour> <accent> <window_decoration> auto  → non-interactive install+apply
  if [[ -d "$CATPPUCCIN_KDE_DIR" ]]; then
    ( cd "$CATPPUCCIN_KDE_DIR" && run ./install.sh "$flav" "$acc" "$CATPPUCCIN_WINDECO" auto )
  else
    printf '   [dry-run] cd %s && ./install.sh %s %s %s auto\n' \
      "$CATPPUCCIN_KDE_DIR" "$flav" "$acc" "$CATPPUCCIN_WINDECO"
  fi
}

section_kde() {
  local FL="$CATPPUCCIN_FLAVOR" AC="$CATPPUCCIN_ACCENT"
  local FLc="${FL^}" ACc="${AC^}"                 # capitalised: Mocha, Mauve
  local LNF="Catppuccin-${FLc}-${ACc}"            # Catppuccin-Mocha-Mauve
  log "Applying Catppuccin ${FLc} (${AC}) theme"

  # The global look-and-feel theme must be INSTALLED before it can be applied.
  # Its install.sh registers the id "$LNF" and applies it in 'auto' mode.
  if plasma-apply-lookandfeel --list 2>/dev/null | grep -q "$LNF"; then
    ok "Global theme '$LNF' already installed"
  else
    log "Installing Catppuccin KDE global theme (git clone + install.sh auto)"
    install_catppuccin_kde || warn "Global theme install failed — check output above."
  fi
  run plasma-apply-lookandfeel -a "$LNF" || warn "Couldn't apply look-and-feel '$LNF'"

  # Colours, cursor, icons, and Qt (Kvantum). '|| true' so a name mismatch
  # on your system warns instead of aborting — check the exact names with:
  #   ls ~/.local/share/color-schemes  and  ls ~/.local/share/icons
  # colorscheme file installed as "Catppuccin<Flavour><Accent>.colors".
  run plasma-apply-colorscheme "Catppuccin${FLc}${ACc}"         || warn "colorscheme name?"
  # cursor dir from catppuccin/cursors v2 is lowercase 'catppuccin-<fl>-<ac>-cursors'.
  run plasma-apply-cursortheme "catppuccin-${FL}-${AC}-cursors" || warn "cursor name?"
  run papirus-folders -C "cat-${FL}-${AC}" --theme Papirus-Dark || warn "papirus-folders?"
  # Kvantum theme folder is lowercase 'catppuccin-<fl>-<ac>' (verified upstream).
  command -v kvantummanager >/dev/null && \
    run kvantummanager --set "catppuccin-${FL}-${AC}"           || true

  # GTK apps match too (Catppuccin GTK theme: 'catppuccin-<fl>-<ac>-standard+default').
  command -v gsettings >/dev/null && \
    run gsettings set org.gnome.desktop.interface gtk-theme \
      "catppuccin-${FL}-${AC}-standard+default" || true

  # --- Resource manager (btop) themed to match ---
  run mkdir -p "$HOME/.config/btop/themes"
  run curl -fsSL -o "$HOME/.config/btop/themes/catppuccin_${FL}.theme" \
    "https://raw.githubusercontent.com/catppuccin/btop/main/themes/catppuccin_${FL}.theme" \
    || warn "Couldn't fetch btop theme — check your connection."
  if [[ -f "$HOME/.config/btop/btop.conf" ]]; then
    run sed -i "s/^color_theme = .*/color_theme = \"catppuccin_${FL}\"/" \
      "$HOME/.config/btop/btop.conf"
  else
    warn "Run btop once to create its config, then re-run 'kde' to set the theme."
  fi
  ok "KDE System Monitor follows the Plasma colour scheme automatically."
}

section_wallpaper() {
  # Install our native PySide6 client (./wallpaper-client) for the current user
  # and set it to restore the live wallpaper on login at native resolution.
  local SRC="$SCRIPT_DIR/wallpaper-client"
  if [[ ! -f "$SRC/install-local.sh" ]]; then
    warn "wallpaper-client/install-local.sh not found next to this script — skipping"
    return
  fi

  # Backend (linux-wallpaperengine) + steamcmd come from AUR_PKGS; the client
  # itself uses the system pyside6 installed in the 'native' section.
  log "Installing native Wallpaper Engine client"
  run bash "$SRC/install-local.sh"

  # Autostart entry: re-applies the saved wallpaper(s) at login. The client
  # always launches the backend bound to real outputs with '--scaling fill'
  # (native Wayland, true monitor resolution — never forced to 1080p).
  local autostart_dir="$HOME/.config/autostart"
  local desktop="$autostart_dir/we-client-wallpaper.desktop"
  run mkdir -p "$autostart_dir"
  if [[ $DRY_RUN -eq 1 ]]; then
    printf '   [dry-run] write %s (Exec=we-client --apply-last)\n' "$desktop"
  else
    cat > "$desktop" <<'EOF'
[Desktop Entry]
Type=Application
Name=Wallpaper Engine (restore wallpaper)
Comment=Re-apply the last live wallpaper at login (native Wayland, Fill scaling)
Exec=we-client --apply-last
Icon=we-client
X-KDE-autostart-phase=2
X-GNOME-Autostart-enabled=true
NoDisplay=true
EOF
    ok "Autostart entry written: $desktop"
  fi
  ok "Open 'Wallpaper Engine' from the launcher, pick a wallpaper per monitor, Apply."
}

section_dotfiles() {
  [[ -z "$DOTFILES_REPO" ]] && { warn "DOTFILES_REPO blank — skipping"; return; }
  if [[ -d "$DOTFILES_DIR/.git" ]]; then
    log "Updating dotfiles"; run git -C "$DOTFILES_DIR" pull --ff-only
  else
    log "Cloning dotfiles"; run git clone "$DOTFILES_REPO" "$DOTFILES_DIR"
  fi
  # If you use GNU stow:  ( cd "$DOTFILES_DIR" && run stow . )
}

# ---------------------------------------------------------------------
# Runner
# ---------------------------------------------------------------------

ALL_SECTIONS=(update native aur flatpak services gaming kde wallpaper dotfiles maintain)

run_section() {
  local name="$1"; local fn="section_$name"
  declare -F "$fn" >/dev/null || die "Unknown section: $name"
  if [[ ${ASSUME_YES:-0} -eq 1 ]] || confirm "$name"; then "$fn"; else warn "Skipped $name"; fi
}

main() {
  local sections=()
  for arg in "$@"; do
    case "$arg" in
      --all)     ASSUME_YES=1 ;;
      --dry-run) DRY_RUN=1 ;;
      --list)    printf '%s\n' "${ALL_SECTIONS[@]}"; exit 0 ;;
      all)       sections=("${ALL_SECTIONS[@]}") ;;
      -*)        die "Unknown flag: $arg" ;;
      *)         sections+=("$arg") ;;
    esac
  done
  ((${#sections[@]})) || sections=("${ALL_SECTIONS[@]}")

  preflight
  log "Sections: ${sections[*]}  (dry-run=$DRY_RUN)"
  for s in "${sections[@]}"; do run_section "$s"; done
  ok "Done."
}

main "$@"
