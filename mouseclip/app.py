#!/usr/bin/env python3
"""
MouseClip - A lightweight offline-first Python desktop utility for GNOME Wayland

Features:
- COPY: Reads the text selected with your mouse and saves it to the clipboard
- PASTE: Pastes the saved text into the application where you want it
- Stays above other windows through gtk4-layer-shell (optional dependency)
"""

import os
import subprocess
import sys
import threading
import traceback

# gtk4-layer-shell must be linked before libwayland-client, so load it
# before gi imports GTK. Missing library is not an error here.
try:
    from ctypes import CDLL
    for _lib in ("libgtk4-layer-shell.so.0", "libgtk4-layer-shell.so"):
        try:
            CDLL(_lib)
            break
        except OSError:
            continue
except Exception:
    pass

import gi

gi.require_version('Gtk', '4.0')
gi.require_version('Gdk', '4.0')
gi.require_version('Gio', '2.0')
from gi.repository import Gdk, Gio, GLib, Gtk

APP_ID = "org.mouseclip.MouseClip"

STATE_DIR = os.environ.get(
    "XDG_STATE_HOME", os.path.join(os.path.expanduser("~"), ".local", "state")
)
LOG_PATH = os.path.join(STATE_DIR, "mouseclip", "mouseclip.log")

# ydotoold socket used by the paste action.
YDOTOOL_SOCKET = os.environ.get("YDOTOOL_SOCKET", "/tmp/ydotool.sock")

COMMAND_TIMEOUT = 3


def log(message):
    """Append a line to the MouseClip log. Never raises."""
    try:
        os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
        with open(LOG_PATH, "a", encoding="utf-8") as handle:
            handle.write(message.rstrip() + "\n")
    except OSError:
        pass


def load_layer_shell():
    """Return the Gtk4LayerShell module, or None when it is not installed."""
    try:
        gi.require_version("Gtk4LayerShell", "1.0")
        from gi.repository import Gtk4LayerShell
        return Gtk4LayerShell
    except (ValueError, ImportError) as error:
        log(f"layer shell import failed: {error!r}")
        return None


class MouseClipApp(Gtk.Window):
    """Main application window with COPY and PASTE buttons."""

    def __init__(self):
        super().__init__(title="MouseClip", default_width=190, default_height=110)

        self.captured_text = None
        self.layer_shell = None
        self.pinned = False

        self.set_opacity(0.95)
        self.set_decorated(False)

        # Keep pointer clicks usable but do not take the keyboard focus away
        # from the application the user works in. That focus is what makes
        # the Ctrl+V from ydotool land in the right place.
        try:
            self.set_focusable(False)
            self.set_can_focus(False)
            self.set_focus_on_click(False)
        except (AttributeError, TypeError) as error:
            log(f"focus flags not applied: {error!r}")

        self.setup_css()
        self.setup_always_on_top()

        vbox = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=6,
            margin_start=10,
            margin_end=10,
            margin_top=8,
            margin_bottom=8,
        )
        self.set_child(vbox)

        # Title row with a close button, because the window has no decorations.
        title_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        vbox.append(title_box)

        title = Gtk.Label(label="MouseClip", xalign=0.0)
        title.add_css_class("dim-label")
        title.set_hexpand(True)
        title_box.append(title)

        close_button = Gtk.Button(label="\u00d7")
        close_button.set_tooltip_text("Quit MouseClip")
        close_button.add_css_class("flat")
        close_button.connect("clicked", self.on_close_clicked)
        title_box.append(close_button)

        # Status label
        self.status_label = Gtk.Label(label=self.default_status(), wrap=True)
        vbox.append(self.status_label)

        # Button box
        button_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        vbox.append(button_box)

        self.copy_button = Gtk.Button(label="COPY")
        self.copy_button.add_css_class("suggested-action")
        self.copy_button.connect("clicked", self.on_copy_clicked)
        button_box.append(self.copy_button)

        self.paste_button = Gtk.Button(label="PASTE")
        self.paste_button.add_css_class("destructive-action")
        self.paste_button.connect("clicked", self.on_paste_clicked)
        button_box.append(self.paste_button)

    # ---------------------------------------------------------------- setup

    def default_status(self):
        """Startup message that reports the pin state."""
        if self.pinned:
            return "Ready (pinned above)"
        return "Ready (not pinned)"

    def setup_css(self):
        """Apply CSS styling to the application."""
        try:
            css_provider = Gtk.CssProvider()
            css_provider.load_from_data(b'''
                button {
                    padding: 4px 10px;
                }
                label {
                    font-size: 9pt;
                }
            ''')

            display = Gdk.Display.get_default()
            if display is None:
                return
            Gtk.StyleContext.add_provider_for_display(
                display, css_provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
            )
        except (GLib.Error, AttributeError) as error:
            # CSS is not critical for functionality.
            log(f"css not applied: {error!r}")

    def setup_always_on_top(self):
        """Pin the window above other windows when gtk4-layer-shell exists."""
        self.layer_shell = load_layer_shell()
        if self.layer_shell is None:
            log("gtk4-layer-shell not found, running as a normal window")
            return

        shell = self.layer_shell
        try:
            if not shell.is_supported():
                log("compositor does not support layer shell, not pinned")
                return
            shell.init_for_window(self)
            shell.set_namespace(self, "mouseclip")
            shell.set_layer(self, shell.Layer.OVERLAY)
            shell.set_anchor(self, shell.Edge.TOP, True)
            shell.set_anchor(self, shell.Edge.RIGHT, True)
            shell.set_margin(self, shell.Edge.TOP, 32)
            shell.set_margin(self, shell.Edge.RIGHT, 32)
            # Pointer clicks keep working, but the keyboard focus stays in the
            # other application, so Ctrl+V lands there.
            shell.set_keyboard_mode(self, shell.KeyboardMode.NONE)
            self.pinned = True
        except GLib.Error as error:
            self.pinned = False
            log(f"layer shell setup failed: {error!r}")

    # -------------------------------------------------------------- helpers

    def set_status(self, message):
        """Update the status label."""
        self.status_label.set_text(message)

    def run_in_background(self, work, done):
        """Run a slow command off the UI thread, then call done(result)."""

        def target():
            try:
                result = work()
            except Exception as error:  # never kill the app from a worker
                log(f"worker failed: {error!r}\n{traceback.format_exc()}")
                result = str(error)
            GLib.idle_add(done, result)

        threading.Thread(target=target, daemon=True).start()

    # -------------------------------------------------------------- actions

    def on_copy_clicked(self, _button):
        """Handle COPY button click - capture selected text from PRIMARY."""
        self.set_status("Capturing...")
        self.run_in_background(self.copy_task, self.on_copy_done)

    def copy_task(self):
        """Read the PRIMARY selection and store it in the clipboard."""
        try:
            result = subprocess.run(
                ['wl-paste', '--primary', '--no-newline'],
                capture_output=True,
                text=True,
                timeout=COMMAND_TIMEOUT,
            )
        except FileNotFoundError:
            return None, "wl-paste not found"
        except subprocess.TimeoutExpired:
            return None, "No text selected"

        text = result.stdout or ""
        if result.returncode != 0 or not text.strip():
            return None, "No text selected"

        try:
            # wl-copy forks a child that serves the selection. Redirect the
            # output to /dev/null, otherwise the parent waits for pipes that
            # the child still holds open and the call times out.
            subprocess.run(
                ['wl-copy'],
                input=text.encode(),
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=COMMAND_TIMEOUT,
                check=True,
            )
        except FileNotFoundError:
            return None, "wl-copy not found"
        except subprocess.TimeoutExpired:
            return None, "wl-copy timeout"
        except subprocess.CalledProcessError as error:
            log(f"wl-copy failed: {error!r}")
            return None, "Clipboard save failed"

        return text, f"Copied {len(text)} chars"

    def on_copy_done(self, result):
        text, message = result
        self.captured_text = text
        self.set_status(message)

    def on_paste_clicked(self, _button):
        """Handle PASTE button click - paste the captured text."""
        if not self.captured_text:
            self.set_status("No text captured")
            return

        self.set_status("Pasting...")
        self.run_in_background(self.paste_task, self.set_status)

    def paste_task(self):
        """Send Ctrl+V through the ydotool virtual input device."""
        env = os.environ.copy()
        env['YDOTOOL_SOCKET'] = YDOTOOL_SOCKET
        try:
            result = subprocess.run(
                ['ydotool', 'key', 'ctrl+v'],
                capture_output=True,
                timeout=COMMAND_TIMEOUT,
                env=env,
            )
        except FileNotFoundError:
            return "ydotool not installed"
        except subprocess.TimeoutExpired:
            return "ydotool timeout"

        if result.returncode != 0:
            # ydotool writes its connection errors to stdout, not to stderr.
            output = (result.stdout or b"") + (result.stderr or b"")
            text = output.decode(errors="replace")
            log(f"ydotool failed: {text!r}")
            if "Connection refused" in text or "not be running" in text:
                return "ydotoold is not running"
            if "Permission denied" in text:
                return "No /dev/uinput permission"
            return "Paste failed"

        if self.pinned:
            return "Pasted"
        return "Pasted (click target first)"

    def on_close_clicked(self, _button):
        self.close()


class MouseClipApplication(Gtk.Application):
    """GTK4 Application wrapper for MouseClip."""

    def __init__(self):
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.FLAGS_NONE)
        self.app_window = None

    def do_activate(self):
        """Called when the application is activated."""
        if not self.app_window:
            try:
                self.app_window = MouseClipApp()
            except Exception:
                log(f"window creation failed:\n{traceback.format_exc()}")
                raise
            # A Gtk.Window must be owned by the application, otherwise the
            # application exits as soon as activation finishes.
            self.add_window(self.app_window)
            self.app_window.connect("close-request", self.on_window_close)
        self.app_window.set_visible(True)
        self.app_window.present()

    def do_startup(self):
        """Called when the application starts up."""
        Gtk.Application.do_startup(self)

    def on_window_close(self, _window):
        self.quit()
        return False


def main():
    """Main entry point."""
    app = MouseClipApplication()
    try:
        return app.run(sys.argv)
    except Exception:
        log(f"application crashed:\n{traceback.format_exc()}")
        raise


if __name__ == "__main__":
    main()
