"""Optional system-tray icon so the app keeps monitoring after the window is closed.

Uses infi.systray (pure-python, Windows-only — no Pillow/compiler needed). Falls back
gracefully (start() returns False) when it is not installed. Menu callbacks run on the
tray's own thread; the main window marshals them back onto the Tk thread with `after`.
"""
from .appicon import ico_path

try:
    from infi.systray import SysTrayIcon
except Exception:  # pragma: no cover - optional dependency
    SysTrayIcon = None


def _fix_infi_64bit():
    """infi.systray calls the Win32 API with no argtypes/restype, so ctypes treats every
    handle as a 32-bit int. When Windows loads the exe above 4 GB (ASLR, random per launch),
    GetModuleHandle's result is truncated and RegisterClass crashes with an access violation
    on some PCs. Give infi private copies of those functions with 64-bit-safe signatures
    (separate WinDLL objects, so nothing else in the process is affected)."""
    import ctypes
    from ctypes import c_char_p, c_int, c_size_t, c_uint, c_ushort, c_void_p
    from ctypes.wintypes import LPARAM, WPARAM
    from infi.systray import traybar, win32_adapter

    user32, kernel32, shell32 = (ctypes.WinDLL(n) for n in ("user32", "kernel32", "shell32"))
    V, H = c_void_p, c_size_t            # handles in: pointer-size; out: unsigned int, 0 = NULL
    sigs = {
        "GetModuleHandle": (kernel32.GetModuleHandleA, [c_char_p], H),
        "LoadCursor": (user32.LoadCursorA, [V, V], H),
        "LoadIcon": (user32.LoadIconA, [V, V], H),
        "LoadImage": (user32.LoadImageA, [V, c_char_p, c_uint, c_int, c_int, c_uint], H),
        "RegisterClass": (user32.RegisterClassA, [V], c_ushort),
        "CreateWindowEx": (user32.CreateWindowExA, [c_uint, c_char_p, c_char_p, c_uint, c_int,
                                                    c_int, c_int, c_int, V, V, V, V], H),
        "UpdateWindow": (user32.UpdateWindow, [V], c_int),
        "DefWindowProc": (user32.DefWindowProcA, [V, c_uint, WPARAM, LPARAM],
                          win32_adapter.LRESULT),
        "PostMessage": (user32.PostMessageA, [V, c_uint, WPARAM, LPARAM], c_int),
        "DestroyWindow": (user32.DestroyWindow, [V], c_int),
        "SetForegroundWindow": (user32.SetForegroundWindow, [V], c_int),
        "TrackPopupMenu": (user32.TrackPopupMenu, [V, c_uint, c_int, c_int, c_int, V, V], c_int),
        "CreatePopupMenu": (user32.CreatePopupMenu, [], H),
        "InsertMenuItem": (user32.InsertMenuItemA, [V, c_uint, c_int, V], c_int),
        "DestroyIcon": (user32.DestroyIcon, [V], c_int),
        "Shell_NotifyIcon": (shell32.Shell_NotifyIconA, [c_uint, V], c_int),
    }
    for name, (fn, args, res) in sigs.items():
        fn.argtypes, fn.restype = args, res
        setattr(win32_adapter, name, fn)
        setattr(traybar, name, fn)        # traybar did `from .win32_adapter import *`


if SysTrayIcon is not None:
    try:
        _fix_infi_64bit()
    except Exception:
        SysTrayIcon = None                # better no tray icon than a crash


class Tray:
    def __init__(self, on_open, on_exit):
        self.on_open = on_open
        self.on_exit = on_exit
        self.icon = None
        self._quitting = False

    def start(self):
        if SysTrayIcon is None:
            return False
        ico = ico_path()
        if not ico:
            return False
        # infi.systray can only render ASCII reliably and always appends an English "Quit",
        # so keep the tray menu in English (independent of the UI language) and always visible.
        menu = (("Open", None, lambda _s: self.on_open()),)
        self.icon = SysTrayIcon(ico, "USBWatch", menu, on_quit=self._on_quit, default_menu_index=0)
        self.icon.start()
        return True

    def _on_quit(self, _systray):
        # Fired for the tray's built-in Quit item and when we call shutdown(); ignore the latter.
        self.icon = None
        if not self._quitting:
            self.on_exit()

    def stop(self):
        self._quitting = True
        if self.icon:
            try:
                self.icon.shutdown()
            except Exception:
                pass
            self.icon = None
