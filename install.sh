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
check_command "wl-paste" "wl-clipboard" || exit 1
check_command "wl-copy" "wl-clipboard" || exit 1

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

# Install a launcher instead of copying this file, so the sources are found
echo "Installing launcher to $BIN_DIR/mouseclip ..."
mkdir -p "$BIN_DIR"
cat > "$BIN_DIR/mouseclip" <<EOF
#!/bin/bash
# MouseClip launcher
export PYTHONPATH="$SCRIPT_DIR\${PYTHONPATH:+:\$PYTHONPATH}"
exec python3 -m mouseclip.app "\$@"
EOF
chmod +x "$BIN_DIR/mouseclip"

# Install systemd user service for the ydotool daemon
install -Dm644 "$SCRIPT_DIR/systemd/ydotoold.service" \
    "$HOME/.config/systemd/user/ydotoold.service"

echo ""
echo "=== Installation Complete ==="
echo ""
echo "To run MouseClip:"
echo "  1. Ensure Wayland is running (GNOME on Wayland)"
echo "  2. Run: mouseclip"
echo ""
echo "Make sure $BIN_DIR is in your PATH."
if [[ -x /usr/local/bin/mouseclip ]]; then
    echo ""
    echo "Note: an old copy exists at /usr/local/bin/mouseclip."
    echo "Remove it with: sudo rm /usr/local/bin/mouseclip"
fi
