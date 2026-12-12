# MouseClip — Arch Linux desktop application

Lightweight offline-first Python desktop utility for GNOME Wayland.

Two floating buttons for mouse-only clipboard operations:

- **COPY:** Reads the text selected with your mouse and saves it to the clipboard
- **PASTE:** Pastes the saved text into the application where you want it

## Implementation

1. **Clipboard capture:** Uses Wayland's PRIMARY selection via `wl-paste --primary`
2. **Clipboard storage:** Uses `wl-copy` to store captured text in the regular clipboard
3. **Floating interface:** GTK4 window with always-on-top behavior
4. **Mouse-only paste:** Uses `ydotool` to send Ctrl+V through Linux virtual input

## Limitation

Wayland deliberately restricts applications from controlling other applications. 
A floating GTK window cannot guarantee that clicking PASTE preserves the previous 
application's focus. The implementation attempts non-focusable overlay behavior 
and provides status feedback.

## Installation on Arch Linux

```bash
# Install dependencies
sudo pacman -S python-gobject gtk4 wl-clipboard ydotool

# Configure uinput permissions (may require additional setup)
sudo gpasswd -a $USER input

# Install MouseClip
git clone <repo-url>
cd mouseclip
chmod +x install.sh run.sh
./install.sh
```

For paste functionality (ydotool), you may need to:
```bash
# Enable the daemon (may require sudo for uinput access)
systemctl --user enable --now ydotoold.service

# Or run manually with elevated permissions:
sudo ydotoold -p /tmp/ydotool.sock
```

**Note:** ydotoold requires access to `/dev/uinput` which may require root permissions on some systems. Ensure proper udev rules are configured.

## Running

```bash
# From project directory (development)
./run.sh

# Or installed globally
mouseclip
```

## Project Structure

```
mouseclip/
├── mouseclip/
│   ├── __init__.py
│   └── app.py          # Main GTK4 application
├── systemd/
│   └── ydotoold.service # Systemd user service
├── install.sh          # Installation script
├── run.sh              # Development runner
├── README.md
└── .gitignore
```

## Testing

The application tests:
1. PRIMARY selection capture (highlighted text)
2. Clipboard storage
3. Paste behavior via ydotool
4. GNOME Wayland compatibility

Test workflow:
1. Select some text in any application with your mouse
2. Click COPY in MouseClip
3. Switch to target application
4. Click PASTE in MouseClip
5. Verify text is pasted

**Important:** Test whether clicking PASTE preserves the destination application's focus. 
This determines if we need a GNOME Shell extension for reliable mouse-only operation.

## Recommended Improvements

1. GNOME Shell extension for genuine floating controls
2. Draggable and repositionable floating buttons
3. Minimize into two compact icons
4. Reliable preservation of target application's keyboard focus
5. Clipboard history