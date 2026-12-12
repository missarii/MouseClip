// MouseClip Always On Top: puts the MouseClip window above every other window
// and puts the keyboard focus back before a paste.
//
// GNOME Shell has no Wayland protocol for "always on top", so the window state
// is set from inside the shell, like the built-in "Always on Top" window menu
// item. GNOME also moves the keyboard focus to a normal window when it is
// clicked. That is why a Ctrl+V sent by ydotool lands in MouseClip instead of
// the application the user works in. The shell remembers the last focused
// window, so the app can ask it to focus that window again and paste there.
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';

const NAME_MATCH = /mouseclip/i;
const RETRY_DELAYS = [0, 300, 1000, 2500];

const BUS_NAME = 'org.mouseclip.MouseClipControl';
const OBJECT_PATH = '/org/mouseclip/MouseClipControl';

const IFACE_XML = `
<node>
  <interface name="org.mouseclip.MouseClipControl">
    <method name="Paste">
      <arg type="b" name="ok" direction="out"/>
    </method>
  </interface>
</node>`;

// Give the window manager time to hand the focus back before the keys go out.
const FOCUS_DELAY_MS = 250;

export default class MouseClipAutoTopExtension {
    enable() {
        this._handler = global.display.connect('window-created',
            (_display, win) => this._track(win));
        for (const actor of global.get_window_actors())
            this._track(actor.meta_window);

        this._lastWindow = this._currentWindow();
        this._focusHandler = global.display.connect('notify::focus-window',
            () => this._rememberFocus());

        this._pasteTimeout = 0;
        this._bus = Gio.bus_get_sync(Gio.BusType.SESSION, null);
        this._ownerId = Gio.bus_own_name_on_connection(
            this._bus, BUS_NAME, Gio.BusNameOwnerFlags.NONE, null, null);
        this._dbus = Gio.DBusExportedObject.wrapJSObject(IFACE_XML, this);
        this._dbus.export(this._bus, OBJECT_PATH);
        console.log(`mouseclip-autotop: control on ${BUS_NAME} (owner id ${this._ownerId})`);

        console.log('mouseclip-autotop: enabled');
    }

    _isMouseClip(win) {
        if (!win)
            return false;
        const title = win.get_title() || '';
        const wmClass = win.get_wm_class() || '';
        return NAME_MATCH.test(title) || NAME_MATCH.test(wmClass);
    }

    _currentWindow() {
        try {
            return global.display.get_focus_window();
        } catch (error) {
            console.error(`mouseclip-autotop: focus query failed: ${error}`);
            return null;
        }
    }

    _rememberFocus() {
        const win = this._currentWindow();
        if (win && !this._isMouseClip(win))
            this._lastWindow = win;
    }

    // -------------------------------------------------------------- D-Bus

    Paste() {
        const target = this._lastWindow;
        if (target) {
            try {
                target.focus(global.get_current_time());
                console.log(`mouseclip-autotop: focus back to "${target.get_title()}"`);
            } catch (error) {
                console.error(`mouseclip-autotop: refocus failed: ${error}`);
            }
        } else {
            console.log('mouseclip-autotop: no remembered window to focus');
        }

        if (this._pasteTimeout) {
            GLib.source_remove(this._pasteTimeout);
            this._pasteTimeout = 0;
        }
        this._pasteTimeout = GLib.timeout_add(GLib.PRIORITY_DEFAULT, FOCUS_DELAY_MS, () => {
            this._pasteTimeout = 0;
            this._sendCtrlV();
            return GLib.SOURCE_REMOVE;
        });

        return true;
    }

    _sendCtrlV() {
        try {
            const env = GLib.get_environ();
            const runtimeDir = GLib.getenv('XDG_RUNTIME_DIR');
            let socket = GLib.getenv('YDOTOOL_SOCKET');
            if (!socket && runtimeDir) {
                socket = `${runtimeDir}/.ydotool_socket`;
                env.push(`YDOTOOL_SOCKET=${socket}`);
            }

            const launcher = new Gio.SubprocessLauncher({
                flags: Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_PIPE,
            });
            launcher.set_environ(env);
            const proc = launcher.spawnv(['ydotool', 'key', 'ctrl+v']);
            proc.wait_check_async(null, (_proc, result) => {
                try {
                    proc.wait_check_finish(result);
                } catch (error) {
                    console.error(`mouseclip-autotop: ydotool failed: ${error.message}`);
                }
            });
        } catch (error) {
            console.error(`mouseclip-autotop: ydotool could not start: ${error}`);
        }
    }

    // ------------------------------------------------------- always on top

    _track(win) {
        for (const delay of RETRY_DELAYS) {
            if (delay === 0) {
                this._keepAbove(win);
                continue;
            }
            GLib.timeout_add(GLib.PRIORITY_DEFAULT, delay, () => {
                this._keepAbove(win);
                return GLib.SOURCE_REMOVE;
            });
        }
    }

    _keepAbove(win) {
        if (!win || !this._isMouseClip(win))
            return;
        try {
            win.make_above();
            console.log(`mouseclip-autotop: above set on "${win.get_title()}"`);
        } catch (error) {
            console.error(`mouseclip-autotop: make_above failed: ${error}`);
        }
    }

    disable() {
        if (this._pasteTimeout) {
            GLib.source_remove(this._pasteTimeout);
            this._pasteTimeout = 0;
        }
        if (this._dbus) {
            this._dbus.unexport();
            this._dbus = null;
        }
        if (this._ownerId) {
            Gio.bus_unown_name(this._ownerId);
            this._ownerId = 0;
        }
        this._bus = null;
        this._lastWindow = null;
        if (this._focusHandler) {
            global.display.disconnect(this._focusHandler);
            this._focusHandler = 0;
        }
        if (this._handler) {
            global.display.disconnect(this._handler);
            this._handler = 0;
        }
        for (const actor of global.get_window_actors()) {
            const win = actor.meta_window;
            if (!this._isMouseClip(win))
                continue;
            try {
                win.unmake_above();
            } catch (error) {
                console.error(`mouseclip-autotop: unmake_above failed: ${error}`);
            }
        }
    }
}
