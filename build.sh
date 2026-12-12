#!/bin/bash
# MouseClip Build Script
# Builds one executable file: dist/mouseclip
# Start it with a double click or from the GNOME application grid.

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Use the project virtual environment when it exists
if [[ -f "$SCRIPT_DIR/.venv/bin/activate" ]]; then
    source "$SCRIPT_DIR/.venv/bin/activate"
fi

PYTHON="${PYTHON:-python3}"

if ! "$PYTHON" -c "import gi" 2>/dev/null; then
    echo "ERROR: PyGObject (gi) is not installed for $PYTHON." >&2
    echo "  Install with: sudo pacman -S python-gobject gtk4" >&2
    exit 1
fi

if ! "$PYTHON" -c "import PyInstaller" 2>/dev/null; then
    echo "Installing PyInstaller..."
    "$PYTHON" -m pip install --quiet pyinstaller
fi

echo "Building the MouseClip executable..."
"$PYTHON" -m PyInstaller \
    --noconfirm \
    --clean \
    --onefile \
    --windowed \
    --name mouseclip \
    --specpath build \
    --collect-all gi \
    mouseclip/app.py

echo ""
echo "Build complete: $SCRIPT_DIR/dist/mouseclip"
echo "Install it with: ./install.sh"
