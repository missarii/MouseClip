#!/bin/bash
# MouseClip Development Runner
# Runs MouseClip directly from the source directory

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Check if we're running from the project directory
if [[ ! -f "$SCRIPT_DIR/mouseclip/app.py" ]]; then
    echo "ERROR: Cannot find mouseclip/app.py"
    echo "Please run from the project root directory"
    exit 1
fi

# Add script directory to Python path and run
PYTHONPATH="$SCRIPT_DIR" python3 "$SCRIPT_DIR/mouseclip/app.py"