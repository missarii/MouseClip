# MouseClip — Arch Linux desktop application

Lightweight offline-first Python desktop utility for GNOME Wayland.

Two floating buttons for mouse-only clipboard operations:

- **COPY:** Reads the text selected with your mouse and saves it to the clipboard
- **PASTE:** Pastes the saved text into the application where you want it

## Implementation

1. **Clipboard capture:** Uses Wayland's PRIMARY selection via `wl-paste --primary`
2. **Clipboard storage:** Uses `wl-copy` to store captured text in the regular clipboard
3. **Floating interface:** GTK4 window pinned above other windows with `gtk4-layer-shell`
4. **Mouse-only paste:** Uses `ydotool` to send Ctrl+V through Linux virtual input

## Always on top

GTK4 alone cannot keep a window above other windows on Wayland. MouseClip uses
`gtk4-layer-shell` for that:

```bash
sudo pacman -S gtk4-layer-shell
```

The window becomes a layer surface on the `OVERLAY` layer in the top-right
corner and stays visible above other applications. Keyboard input is set to
`NONE`, so a click on COPY or PASTE does not take the keyboard focus away from
the application you work in. This is what makes ydotool paste into the right
window.

Without `gtk4-layer-shell` the app still runs, but as a normal window, and the
status line shows `Ready (not pinned)`.

## Troubleshooting

- **`mouseclip` exits with "Cannot find mouseclip/app.py"** - an old `run.sh`
  copy is in `/usr/local/bin`. Remove it: `sudo rm /usr/local/bin/mouseclip`.
- **Status shows `ydotoold is not running`** - the daemon has no permission for
  `/dev/uinput`. Run `sudo gpasswd -a $USER input`, then log out and in again,
  then `systemctl --user enable --now ydotoold.service`.
- **Nothing else works** - read `~/.local/state/mouseclip/mouseclip.log`.

## Installation on Arch Linux

```bash
# Install dependencies
sudo pacman -S python-gobject gtk4 gtk4-layer-shell wl-clipboard ydotool

# Configure uinput permissions, then log out and log in again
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