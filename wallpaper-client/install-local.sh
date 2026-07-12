#!/usr/bin/env bash
# install-local.sh — install the Wallpaper Engine client for the current user.
#
# Uses the SYSTEM PySide6 (pacman: pyside6) instead of pulling it from PyPI, so
# this works offline right after a fresh install. Installs:
#   - sources  -> ~/.local/share/we-client/we_client
#   - launcher -> ~/.local/bin/we-client
#   - desktop  -> ~/.local/share/applications/we-client.desktop
#   - icon     -> ~/.local/share/icons/hicolor/scalable/apps/we-client.svg
#
# Safe to re-run (idempotent). Run as your normal user, NOT root.

set -euo pipefail

SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
APP_DIR="$DATA_HOME/we-client"
BIN_DIR="$HOME/.local/bin"
APPS_DIR="$DATA_HOME/applications"
ICON_DIR="$DATA_HOME/icons/hicolor/scalable/apps"

echo "==> Installing Wallpaper Engine client to $APP_DIR"

# 1. Dependency sanity check (don't fail hard — just warn).
if ! python3 -c 'import PySide6' 2>/dev/null; then
  echo "  ! PySide6 not importable. Install it with:  sudo pacman -S --needed pyside6"
fi

# 2. Copy the Python package.
install -d "$APP_DIR" "$BIN_DIR" "$APPS_DIR" "$ICON_DIR"
rm -rf "$APP_DIR/we_client"
cp -r "$SRC_DIR/we_client" "$APP_DIR/we_client"

# 3. Launcher on PATH.
cat > "$BIN_DIR/we-client" <<EOF
#!/usr/bin/env bash
export PYTHONPATH="$APP_DIR\${PYTHONPATH:+:\$PYTHONPATH}"
exec python3 -m we_client "\$@"
EOF
chmod +x "$BIN_DIR/we-client"

# 4. Icon + desktop entry (Exec uses the absolute launcher path so it works even
#    if ~/.local/bin is not on PATH for the desktop session).
cp "$SRC_DIR/we-client.svg" "$ICON_DIR/we-client.svg"
sed "s|^Exec=we-client|Exec=$BIN_DIR/we-client|" \
  "$SRC_DIR/we-client.desktop" > "$APPS_DIR/we-client.desktop"

# 5. Refresh caches if the tools are present.
command -v update-desktop-database >/dev/null && \
  update-desktop-database "$APPS_DIR" >/dev/null 2>&1 || true
command -v gtk-update-icon-cache >/dev/null && \
  gtk-update-icon-cache -qtf "$DATA_HOME/icons/hicolor" >/dev/null 2>&1 || true

case ":$PATH:" in
  *":$BIN_DIR:"*) : ;;
  *) echo "  ! $BIN_DIR is not on your PATH; the desktop entry still works." ;;
esac

echo "  ✓ Installed. Launch 'Wallpaper Engine' from your app launcher or run: we-client"
