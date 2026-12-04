"""Record unhandled errors and native crashes in logs\\crash.log.

The built exe has no console, so without this an error on another PC leaves nothing to
diagnose. Python exceptions (main thread, worker threads, Tk callbacks) get a full
traceback; native crashes (access violation etc.) get a faulthandler stack dump.
"""
import ctypes
import datetime as dt
import faulthandler
import os
import sys
import threading
import traceback

from . import __version__, config

_file = None


def path():
    return os.path.join(config.LOGDIR, "crash.log")


def _write(kind, exc_type, exc, tb):
    if not _file:
        return
    try:
        _file.write(f"\n=== {dt.datetime.now():%Y-%m-%d %H:%M:%S}  {kind}  "
                    f"(USBWatch {__version__}, Python {sys.version.split()[0]}, "
                    f"Windows {sys.getwindowsversion().build if hasattr(sys, 'getwindowsversion') else '?'}) ===\n")
        traceback.print_exception(exc_type, exc, tb, file=_file)
        _file.flush()
    except Exception:
        pass


def _show(text):
    try:
        ctypes.windll.user32.MessageBoxW(None, text, config.APP, 0x10)   # MB_ICONERROR
    except Exception:
        pass


def install():
    global _file
    try:
        os.makedirs(config.LOGDIR, exist_ok=True)
        _file = open(path(), "a", encoding="utf-8", buffering=1)
    except OSError:
        return
    faulthandler.enable(_file, all_threads=True)

    def main_hook(exc_type, exc, tb):
        _write("main", exc_type, exc, tb)
        _show(f"{exc_type.__name__}: {exc}\n\nTafsilotlar: {path()}")

    def thread_hook(args):
        name = args.thread.name if args.thread else "?"
        _write(f"thread {name}", args.exc_type, args.exc_value, args.exc_traceback)

    sys.excepthook = main_hook
    threading.excepthook = thread_hook

    import tkinter
    tkinter.Tk.report_callback_exception = (
        lambda _self, exc_type, exc, tb: _write("tk callback", exc_type, exc, tb))


def watch(root, timeout=15):
    """Hang detector ("Not responding"): a heartbeat on the Tk loop re-arms a faulthandler
    timer every second. If the UI thread stops for `timeout` seconds, faulthandler's own C
    thread (which needs no GIL) writes every thread's stack to crash.log, repeating while
    the hang lasts, so the log shows exactly where the program is stuck."""
    if not _file:
        return

    def beat():
        try:
            faulthandler.dump_traceback_later(timeout, repeat=True, file=_file)
            root.after(1000, beat)
        except Exception:
            pass
    beat()


def unwatch():
    try:
        faulthandler.cancel_dump_traceback_later()
    except Exception:
        pass
