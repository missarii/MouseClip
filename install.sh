#!/bin/bash
# MouseClip Installation Script
# Installs MouseClip system-wide

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
INSTALL_PREFIX="${INSTALL_PREFIX:-/usr/local}"

echo "=== MouseClip Installation ==="
echo "Install prefix: $INSTALL_PREFIX"

# Check for required dependencies
echo "Checking dependencies..."

check_command() {
    if ! command -v "$1" &> /dev/null; then
        echo "ERROR: $1 is not installed"
        return 1
    fi
    echo "  ✓ $1 found"
    return 0
}

check_command "python3" || exit 1

# Check for GTK4
if ! pkg-config --exists gtk4 2>/dev/null; then
    echo "ERROR: GTK4 is not installed"
    echo "  Install with: sudo pacman -S gtk4"
    exit 1
fi
echo "  ✓ GTK4 found"

# Check for Wayland tools
check_command "wl-paste" || echo "  WARNING: wl-paste not found (weston/pipewire-media-session)"
check_command "wl-copy" || echo "  WARNING: wl-copy not found"

# Check for ydotool (optional for paste functionality)
if ! check_command "ydotool" 2>/dev/null; then
    echo "  Note: ydotool optional - paste button will show warning without it"
fi

# Install Python package (creates entry point)
echo "Installing MouseClip..."
pip3 install --user "$SCRIPT_DIR" 2>/dev/null || pip3 install "$SCRIPT_DIR"

# Install systemd service
install -Dm644 "$SCRIPT_DIR/systemd/ydotoold.service" \
    "$HOME/.config/systemd/user/ydotoold.service"

echo ""
echo "=== Installation Complete ==="
echo ""
echo "To run MouseClip:"
echo "  1. Ensure Wayland is running (GNOME on Wayland)"
echo "  2. Run: mouseclip"
echo ""
echo "Install script not installed (using pip entry point instead)."