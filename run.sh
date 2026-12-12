#!/bin/bash
# MouseClip Development Runner
# Runs MouseClip directly from the source directory

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [[ ! -f "$SCRIPT_DIR/mouseclip/app.py" ]]; then
    echo "ERROR: Cannot find mouseclip/app.py next to this script." >&2
    echo "Run ./run.sh from the MouseClip project folder." >&2
    exit 1
fi

# Activate virtual environment if it exists
if [[ -f "$SCRIPT_DIR/.venv/bin/activate" ]]; then
    source "$SCRIPT_DIR/.venv/bin/activate"
fi

# Run as a module so relative imports keep working
export PYTHONPATH="$SCRIPT_DIR${PYTHONPATH:+:$PYTHONPATH}"
exec python3 -m mouseclip.app "$@"
