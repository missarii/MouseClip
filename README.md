# MouseClip — Arch Linux desktop application

Lightweight offline-first Python desktop utility for GNOME Wayland.

Two floating buttons for mouse-only clipboard operations:

- **COPY:** Reads the text selected with your mouse and saves it to the clipboard
- **PASTE:** Pastes the saved text into the application where you want it

## Implementation

1. **Clipboard capture:** Reads Wayland's PRIMARY selection with the GTK clipboard
   API (`Gdk.Clipboard`)
2. **Clipboard storage:** The running app holds the text in the regular clipboard
   (`Gdk.Clipboard.set`), so no helper process is needed
3. **Floating interface:** GTK4 window pinned above other windows with `gtk4-layer-shell`
4. **Mouse-only paste:** The GNOME Shell extension puts the keyboard focus back on
   the last window, then `ydotool` sends Ctrl+V through Linux virtual input

`wl-copy` is not used. On GNOME, `wl-copy` and `wl-paste` open a hidden window to
get the clipboard. GNOME does not give that window the keyboard focus, so the
call blocks and the text is never stored. The GTK clipboard works from the
focused MouseClip window instead.

## Always on top

GTK4 alone cannot keep a window above other windows on Wayland. MouseClip uses
`gtk4-layer-shell` for that:

```bash
sudo pacman -S gtk4-layer-shell
```

**GNOME limitation:** GNOME Shell does not support the Wayland layer-shell
protocol. The library installs without error, but MouseClip stays a normal
window. Layer shell works on wlroots compositors (Sway, Hyprland). On GNOME the
only way to keep the window above the others is a GNOME Shell extension, so the
repo ships one: `extension/mouseclip-autotop@local`.

`./install.sh` copies that extension and enables it. GNOME Shell loads a new
extension only at session start, so **log out and log in once** after the first
install. From then on the MouseClip window stays above the other windows, and
`Alt+F2` is not needed again.

Check the extension after the re-login:

```bash
gnome-extensions info mouseclip-autotop@local   # State: ENABLED
```

If it shows `DISABLED`, enable it in the Extensions app, or run
`gnome-extensions enable mouseclip-autotop@local`.

The window becomes a layer surface on the `OVERLAY` layer in the top-right
corner and stays visible above other applications. Keyboard input is set to
`NONE`, so a click on COPY or PASTE does not take the keyboard focus away from
the application you work in. This is what makes ydotool paste into the right
window.

GNOME does not support layer shell and always moves the focus to a normal
window when it is clicked. The extension therefore remembers the last focused
window that is not MouseClip. PASTE asks the extension over D-Bus
(`org.mouseclip.MouseClipControl.Paste`) to focus that window again and send
Ctrl+V there.

Without `gtk4-layer-shell` the app still runs, but as a normal window. On GNOME,
the extension keeps it above the other windows.

## After an update

The GNOME Shell keeps the extension code in memory. After you change the
extension files, **log out and log in once** so the new code loads. Only
`gnome-extensions disable/enable` is not enough.

## Troubleshooting

- **`mouseclip` exits with "Cannot find mouseclip/app.py"** - an old `run.sh`
  copy is in `/usr/local/bin`. Remove it: `sudo rm /usr/local/bin/mouseclip`.
- **Status shows `ydotoold is not running`** - the daemon has no permission for
  `/dev/uinput`. Run `sudo gpasswd -a $USER input`, then log out and in again,
  then `systemctl --user enable --now ydotoold.service`.
- **Paste works in MouseClip but `ydotool` in a terminal says "No such file or
  directory"** - an old daemon used `/tmp/ydotool.sock`. The unit now starts
  `ydotoold` with its default socket in `$XDG_RUNTIME_DIR`, and MouseClip uses
the same path. Restart the daemon: `systemctl --user restart ydotoold`.
- **Nothing else works** - read `~/.local/state/mouseclip/mouseclip.log`.

## Installation on Arch Linux

```bash
# Install dependencies
sudo pacman -S python-gobject gtk4 gtk4-layer-shell ydotool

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

## Build a single executable

`build.sh` makes one self-contained file, `dist/mouseclip`. It holds Python,
GTK bindings and the app, so the app does not need the source folder.

```bash
chmod +x build.sh install.sh
./build.sh          # writes dist/mouseclip (about 112 MB)
./install.sh        # copies it to ~/.local/bin/mouseclip
```

After `./install.sh`, the desktop entry runs `~/.local/bin/mouseclip`.
Click **MouseClip** in the GNOME application grid to start it.

`install.sh` builds the executable for you when `dist/mouseclip` is missing.

## Running

```bash
# From project directory (development)
./run.sh

# The built executable, without the source folder
./dist/mouseclip

# Or installed globally (the same executable)
mouseclip

# Or open "MouseClip" from the GNOME application grid
```

## Project Structure

```
mouseclip/
├── mouseclip/
│   ├── __init__.py
│   └── app.py          # Main GTK4 application
├── desktop/
│   └── mouseclip.desktop # Entry for the GNOME application grid
├── extension/
│   └── mouseclip-autotop@local/ # GNOME Shell extension: keeps the window above
├── systemd/
│   └── ydotoold.service # Systemd user service
├── build.sh            # Builds the single executable dist/mouseclip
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