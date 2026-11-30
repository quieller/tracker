"""Checks which app you're using and records the time.

app.py runs this automatically. You can also run `python tracker.py`
by itself to see what it detects.
"""
import os
import subprocess
import sys
import threading
import time
from datetime import date

import config
import database
import proof

# What's happening right now (the website reads this)
current = {"app": None, "status": "starting", "updated": 0, "coding": False, "reason": None}


def normalize_app_name(app, title=""):
    """Map VS Code variants and branded windows to the existing `code` category."""
    name = app.strip().lower() if app else ""
    if name in {
        "code",
        "code - insiders",
        "code - exploration",
        "visual studio code",
        "visual studio code - insiders",
        "visual studio code - exploration",
    } or "visual studio code" in title.lower():
        return "code"
    return name or None


# ---------- Windows ----------
if sys.platform == "win32":
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

    # Tell Python the argument types so 64-bit handles aren't cut off
    user32.GetForegroundWindow.restype = wintypes.HWND
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.QueryFullProcessImageNameW.argtypes = [
        wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)
    ]
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]

    class LASTINPUTINFO(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]

    def get_active_app():
        window = user32.GetForegroundWindow()
        if not window:
            return None
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(window, ctypes.byref(pid))

        name = None
        process = kernel32.OpenProcess(0x1000, False, pid.value)  # limited info access
        if process:
            path = ctypes.create_unicode_buffer(1024)
            size = wintypes.DWORD(1024)
            if kernel32.QueryFullProcessImageNameW(process, 0, path, ctypes.byref(size)):
                name = os.path.splitext(os.path.basename(path.value))[0]
            kernel32.CloseHandle(process)

        title = ctypes.create_unicode_buffer(256)
        user32.GetWindowTextW(window, title, 256)

        # Microsoft Store apps hide behind this host, so use the window title
        if name and name.lower() == "applicationframehost":
            name = title.value or name
        return normalize_app_name(name, title.value)

    def get_idle_seconds():
        info = LASTINPUTINFO()
        info.cbSize = ctypes.sizeof(info)
        if not user32.GetLastInputInfo(ctypes.byref(info)):
            return 0
        return ((kernel32.GetTickCount() - info.dwTime) & 0xFFFFFFFF) / 1000


# ---------- macOS ----------
elif sys.platform == "darwin":
    def get_active_app():
        script = ('tell application "System Events" to get name of '
                  'first application process whose frontmost is true')
        result = subprocess.run(["osascript", "-e", script], capture_output=True, text=True)
        return result.stdout.strip() or None

    def get_idle_seconds():
        return 0  # idle detection not included for macOS


# ---------- Linux (X11, needs xdotool) ----------
else:
    def get_active_app():
        try:
            result = subprocess.run(
                ["xdotool", "getactivewindow", "getwindowpid"], capture_output=True, text=True
            )
            pid = result.stdout.strip()
            if not pid:
                return None
            with open(f"/proc/{pid}/comm") as f:
                return f.read().strip()
        except OSError:
            return None

    def get_idle_seconds():
        return 0  # idle detection not included for Linux


# ---------- Main loop ----------
def check_coding(app):
    """Return (counts_as_coding, reason_it_does_not)."""
    if app not in config.CODING_APPS:
        return False, "not a coding app"
    changed = proof.recently_coded()  # always scan, so changes aren't missed
    if get_idle_seconds() >= config.CODING_IDLE_LIMIT:
        return False, "no keyboard or mouse input"
    if not changed:
        return False, "no new code or agent prompt lately"
    return True, None


def check_once():
    """Return (app_name, status). status is 'active', 'idle' or 'unknown'."""
    if get_idle_seconds() >= config.IDLE_LIMIT:
        return None, "idle"
    app = get_active_app()
    if not app or app.lower() in config.IGNORED_APPS:
        return None, "unknown"
    return normalize_app_name(app), "active"


def run(show=False):
    database.setup()
    last = time.monotonic()
    while True:
        time.sleep(config.CHECK_EVERY)
        now = time.monotonic()
        # The cap stops a sleeping laptop from adding hours of fake time
        passed = min(now - last, config.CHECK_EVERY * 2)
        last = now
        try:
            app, status = check_once()
            coding, reason = check_coding(app) if app else (False, None)
            if app:
                database.add_time(date.today().isoformat(), app, passed, passed if coding else 0)
            current.update(app=app, status=status, updated=time.time(), coding=coding, reason=reason)
            if show:
                print(status, app or "", "(coding)" if coding else reason or "")
        except Exception as error:  # keep tracking even if one check fails
            print("Tracker error:", error)


def start_in_background():
    threading.Thread(target=run, daemon=True).start()


if __name__ == "__main__":
    print("Tracking... press Ctrl+C to stop. (Don't run this while app.py is running.)")
    try:
        run(show=True)
    except KeyboardInterrupt:
        pass
