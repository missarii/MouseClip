#!/usr/bin/env python3
"""
MouseClip - A lightweight offline-first Python desktop utility for GNOME Wayland

Features:
- COPY: Reads the text selected with your mouse and saves it to the clipboard
- PASTE: Pastes the saved text into the application where you want it
"""

import gi
import subprocess
import tempfile
import os
import signal
import sys

gi.require_version('Gtk', '4.0')
gi.require_version('Gio', '2.0')
from gi.repository import Gtk, Gio, Gdk, GLib


class MouseClipApp(Gtk.Window):
    """Main application window with COPY and PASTE buttons."""

    def __init__(self):
        super().__init__(title="MouseClip", default_width=180, default_height=100)
        
        self.set_opacity(0.95)
        
        # Set to be a utility window (should stay on top in Wayland)
        self.set_type_hint(Gdk.WindowTypeHint.UTILITY)
        
        # Try to set non-focusable (Wayland-specific)
        try:
            self.set_focusable(False)
        except GLib.Error:
            pass
        
        # Remove window decorations
        self.set_decorated(False)
        
        # Create header bar with title
        header = Gtk.HeaderBar()
        header.set_title("MouseClip")
        header.set_show_close_button(False)
        self.set_titlebar(header)

        # Main vertical box
        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, margin_start=10, margin_end=10, margin_top=10, margin_bottom=10)
        header.pack_start(vbox)

        # Status label
        self.status_label = Gtk.Label(label="Ready")
        vbox.append(self.status_label)

        # Button box
        button_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        vbox.append(button_box)

        # COPY button
        self.copy_button = Gtk.Button(label="COPY")
        self.copy_button.add_css_class("suggested-action")
        self.copy_button.connect("clicked", self.on_copy_clicked)
        button_box.append(self.copy_button)

        # PASTE button
        self.paste_button = Gtk.Button(label="PASTE")
        self.paste_button.add_css_class("destructive")
        self.paste_button.connect("clicked", self.on_paste_clicked)
        button_box.append(self.paste_button)

        # Store captured text
        self.captured_text = None

        # Set up CSS for styling
        self.setup_css()

    def setup_css(self):
        """Apply CSS styling to the application."""
        try:
            css_provider = Gtk.CssProvider()
            css_provider.load_from_data(b'''
                window {
                    background-color: @background_color;
                }
                button {
                    padding: 6px 12px;
                }
                label {
                    font-size: 10pt;
                    color: @text_color;
                }
            ''')
            
            screen = Gdk.Display.get_default().get_default_screen()
            Gtk.StyleContext.add_provider_for_screen(screen, css_provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        except Exception:
            # CSS not critical for functionality
            pass

    def on_copy_clicked(self, button):
        """Handle COPY button click - capture selected text from PRIMARY selection."""
        self.set_status("Capturing...")
        
        try:
            # Use wl-paste to get PRIMARY selection (mouse-selected text)
            result = subprocess.run(
                ['wl-paste', '--primary'],
                capture_output=True,
                text=True,
                timeout=3
            )
            
            if result.returncode == 0 and result.stdout.strip():
                self.captured_text = result.stdout.strip()
                self.save_to_clipboard()
                self.set_status(f"Copied: {len(self.captured_text)} chars")
            else:
                self.captured_text = None
                self.set_status("No text selected")
                
        except subprocess.TimeoutExpired:
            self.set_status("Timeout")
        except FileNotFoundError:
            self.set_status("wl-paste not found")
        except Exception as e:
            self.set_status(f"Error: {str(e)[:20]}")

    def save_to_clipboard(self):
        """Save the captured text to the clipboard using wl-copy."""
        if not self.captured_text:
            return
            
        try:
            subprocess.run(
                ['wl-copy', self.captured_text],
                capture_output=True,
                check=True
            )
        except Exception as e:
            self.set_status(f"Save failed: {str(e)[:20]}")

    def on_paste_clicked(self, button):
        """Handle PASTE button click - paste the captured text."""
        if not self.captured_text:
            self.set_status("No text captured")
            return
        
        self.set_status("Pasting...")
        
        try:
            # Use ydotool to send Ctrl+V for paste action
            subprocess.run(
                ['ydotool', 'key', 'ctrl+v'],
                capture_output=True,
                timeout=2
            )
            self.set_status("Pasted!")
        except subprocess.TimeoutExpired:
            self.set_status("ydotool timeout")
        except FileNotFoundError:
            self.set_status("ydotool not installed")
        except Exception as e:
            self.set_status(f"Paste error: {str(e)[:20]}")

    def set_status(self, message):
        """Update the status label."""
        self.status_label.set_text(message)

    def show_about(self, button):
        """Show about dialog."""
        about = Gtk.AboutDialog()
        about.set_transient_for(self)
        about.set_modal(True)
        about.set_program_name("MouseClip")
        about.set_version("0.1.0")
        about.set_comments("Lightweight clipboard utility for GNOME Wayland")
        about.set_authors(["MouseClip Contributors"])
        about.show()


def main():
    """Main entry point."""
    app = MouseClipApp()
    
    # Handle close button
    app.connect("destroy", on_destroy)
    
    # Show the window
    app.show()
    
    # Start the GTK main loop
    Gtk.Application().run([])


def on_destroy(widget):
    """Handle window destroy event."""
    Gtk.main_quit()


if __name__ == "__main__":
    main()