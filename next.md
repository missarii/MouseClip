# MouseClip — fixes and next steps

This file records what was fixed in this change and what is left for the user
to do by hand.

## Problems reported

1. The window goes behind other applications. The user must bring it forward
   before COPY or PASTE can be clicked.
2. The application crashes when it starts.

## What was fixed

### 1. Crash on start

`install.sh` used to copy `run.sh` into `/usr/local/bin/mouseclip`. That copy
looked for `mouseclip/app.py` next to itself, in `/usr/local/bin`, and stopped
with exit code 1. Starting `mouseclip` from a terminal therefore failed at once.

- `install.sh` now writes a launcher into `~/.local/bin/mouseclip` that points
  at the real project folder.
- `run.sh` checks that `mouseclip/app.py` exists and starts the app as a module
  (`python3 -m mouseclip.app`).
- The old broken copy stays at `/usr/local/bin/mouseclip`. Remove it with
  `sudo rm /usr/local/bin/mouseclip`; the new launcher wins anyway because
  `~/.local/bin` is earlier in `PATH`.

### 2. Always on top and clickable

- `mouseclip/app.py` now uses **gtk4-layer-shell** when it is installed.
  The window is a Wayland layer surface on the `OVERLAY` layer, anchored to the
  top-right corner. It stays above all normal application windows, so COPY and
  PASTE are always reachable.
- Keyboard mode is set to `NONE`. A click on the buttons does not take the
  keyboard focus away from the application the user works in. This is also what
  makes the Ctrl+V from ydotool paste into the right window.
- Without gtk4-layer-shell the app still starts as a normal window and the
  status line shows `Ready (not pinned)`.

To get the always-on-top behavior:

```bash
sudo pacman -S gtk4-layer-shell
```

Then start MouseClip again. The status line shows `Ready (pinned above)`.

### 3. Other bugs found and fixed

- `wl-copy` runs in the background and kept the pipes open, so the call timed
  out after 3 seconds and the text was never saved. The output now goes to
  `/dev/null` and the copy works.
- Slow commands (`wl-paste`, `wl-copy`, `ydotool`) run in a worker thread, so
  the window no longer freezes while they work.
- Errors are written to `~/.local/state/mouseclip/mouseclip.log` instead of
  killing the app.
- The window has no decorations, so it now has a small `×` button to quit.
- Paste errors are reported in plain words: `ydotoold is not running`,
  `ydotool not installed`, `No /dev/uinput permission`.

## Still needed: paste does not work yet on this machine

`ydotoold` cannot open `/dev/uinput`. The user is not in the `input` group, so
the service restarts in a loop and PASTE shows `ydotoold is not running`.

Run these two commands, then log out and log in again:

```bash
sudo gpasswd -a $USER input
systemctl --user enable --now ydotoold.service
```

Check it with:

```bash
systemctl --user status ydotoold
```

## Next steps

1. Add a `.desktop` file so MouseClip starts from the GNOME application grid.
2. Remember the window position when the user moves it.
3. Add a keyboard shortcut to bring the window to the front when it is not
   pinned.
4. Keep a short clipboard history.
5. Replace the Python window with a GNOME Shell extension if the layer surface
   is not enough on some setups.
