#!/bin/bash
# MouseClip Installation Script
# Installs MouseClip for the current user

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN_DIR="${HOME}/.local/bin"

echo "=== MouseClip Installation ==="

# Check for required dependencies
echo "Checking dependencies..."

check_command() {
    if ! command -v "$1" &> /dev/null; then
        echo "ERROR: $1 is not installed"
        echo "  Install with: sudo pacman -S $2"
        return 1
    fi
    echo "  OK: $1"
    return 0
}

check_command "python3" "python" || exit 1

if ! python3 -c "import gi" 2>/dev/null; then
    echo "ERROR: PyGObject is not installed"
    echo "  Install with: sudo pacman -S python-gobject gtk4"
    exit 1
fi
echo "  OK: python-gobject"

# Always-on-top needs gtk4-layer-shell on Wayland
if python3 -c "
import gi
gi.require_version('Gtk4LayerShell', '1.0')
" 2>/dev/null; then
    echo "  OK: gtk4-layer-shell (window stays above other windows)"
else
    echo "  WARNING: gtk4-layer-shell is missing."
    echo "  Without it the window can go behind other windows."
    echo "  Install with: sudo pacman -S gtk4-layer-shell"
fi

# ydotool is needed for the paste action
if ! check_command "ydotool" "ydotool"; then
    echo "  Note: paste button will show an error without ydotool"
fi

# Install the built executable when it exists, so the app also starts from the
# application grid without the source folder. Otherwise install a launcher.
mkdir -p "$BIN_DIR"
if [[ -x "$SCRIPT_DIR/dist/mouseclip" ]]; then
    echo "Installing the executable to $BIN_DIR/mouseclip ..."
    install -m755 "$SCRIPT_DIR/dist/mouseclip" "$BIN_DIR/mouseclip"
else
    echo "dist/mouseclip not found. Building it first..."
    "$SCRIPT_DIR/build.sh"
    echo "Installing the executable to $BIN_DIR/mouseclip ..."
    install -m755 "$SCRIPT_DIR/dist/mouseclip" "$BIN_DIR/mouseclip"
fi

# Install the desktop entry, with the full path of the launcher
APPS_DIR="${HOME}/.local/share/applications"
mkdir -p "$APPS_DIR"
sed "s|^Exec=mouseclip$|Exec=$BIN_DIR/mouseclip|" \
    "$SCRIPT_DIR/desktop/mouseclip.desktop" > "$APPS_DIR/mouseclip.desktop"
chmod 644 "$APPS_DIR/mouseclip.desktop"
update-desktop-database "$APPS_DIR" 2>/dev/null || true

echo "  OK: desktop entry in $APPS_DIR"

# GNOME Shell cannot pin a window from an application, so install a small
# extension that keeps the MouseClip window above the other windows.
EXT_DIR="${HOME}/.local/share/gnome-shell/extensions"
UUID="mouseclip-autotop@local"
if [[ -d "$SCRIPT_DIR/extension/$UUID" ]]; then
    mkdir -p "$EXT_DIR"
    rm -rf "$EXT_DIR/$UUID"
    cp -r "$SCRIPT_DIR/extension/$UUID" "$EXT_DIR/"
    echo "  OK: GNOME Shell extension in $EXT_DIR"
    CURRENT="$(gsettings get org.gnome.shell enabled-extensions 2>/dev/null || echo '[]')"
    if [[ "$CURRENT" != *"$UUID"* ]]; then
        if [[ "$CURRENT" == *"'"* ]]; then
            NEW="${CURRENT%]}, '$UUID']"
        else
            NEW="['$UUID']"
        fi
        gsettings set org.gnome.shell enabled-extensions "$NEW" 2>/dev/null || true
        echo "  Note: log out and back in once, so GNOME Shell loads the extension"
    fi
fi

# Install systemd user service for the ydotool daemon
install -Dm644 "$SCRIPT_DIR/systemd/ydotoold.service" \
    "$HOME/.config/systemd/user/ydotoold.service"

echo ""
echo "=== Installation Complete ==="
echo ""
echo "To run MouseClip:"
echo "  1. Ensure Wayland is running (GNOME on Wayland)"
echo "  2. Run: mouseclip, or open MouseClip from the application grid"
echo ""
echo "Make sure $BIN_DIR is in your PATH."
if [[ -x /usr/local/bin/mouseclip ]]; then
    echo ""
    echo "Note: an old copy exists at /usr/local/bin/mouseclip."
    echo "Remove it with: sudo rm /usr/local/bin/mouseclip"
fi
