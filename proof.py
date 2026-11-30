"""Anti-cheat: checks that your code is really changing.

Leaving VS Code open, or pressing Ctrl+S on the same file, doesn't count.
Spaces and blank lines are ignored, and undoing back to an old version
doesn't count either. File contents are only compared, never saved.
"""
import glob
import hashlib
import os
import time

import config

SKIP_FOLDERS = {".git", "node_modules", "venv", ".venv", "env", "__pycache__", "dist", "build"}
SCAN_EVERY = 15  # seconds

seen = {}           # path -> fingerprints of every version seen
modified = {}       # path -> last modified time
last_change = None  # when real code last changed
last_scan = None
first_scan = True


def fingerprint(path):
    with open(path, "rb") as f:
        text = b"".join(f.read().split())  # remove all spaces and new lines
    return hashlib.sha256(text).hexdigest() if text else None


def scan():
    """Return True if any code file has content we haven't seen before."""
    global first_scan
    changed = False
    for folder in config.PROJECT_FOLDERS:
        for root, folders, files in os.walk(folder):
            folders[:] = [d for d in folders if d not in SKIP_FOLDERS]
            for name in files:
                if not name.lower().endswith(tuple(config.CODE_FILE_TYPES)):
                    continue
                path = os.path.join(root, name)
                try:
                    info = os.stat(path)
                    if info.st_size > 1_000_000 or modified.get(path) == info.st_mtime_ns:
                        continue
                    mark = fingerprint(path)
                    modified[path] = info.st_mtime_ns
                except OSError:
                    continue
                versions = seen.setdefault(path, set())
                if mark and mark not in versions:
                    versions.add(mark)
                    changed = changed or not first_scan  # first scan is just the starting point
    first_scan = False
    return changed


chat_sizes = {}     # agent chat file -> biggest size seen
first_chat_scan = True


def scan_chats():
    """Return the agent chat files that are new or have grown since last time."""
    global first_chat_scan
    grown = []
    for pattern in config.AGENT_CHAT_FILES:
        pattern = os.path.expanduser(os.path.expandvars(pattern))
        for path in glob.glob(pattern, recursive=True):
            try:
                size = os.path.getsize(path)
            except OSError:
                continue
            if size > chat_sizes.get(path, 0):
                chat_sizes[path] = size
                if not first_chat_scan:  # first scan is just the starting point
                    grown.append(path)
    first_chat_scan = False
    return grown


def recently_coded():
    global last_change, last_scan
    if not config.PROJECT_FOLDERS:
        return True  # check is turned off
    now = time.monotonic()
    if last_scan is None or now - last_scan >= SCAN_EVERY:
        last_scan = now
        code_changed = scan()
        chatted = bool(scan_chats())  # run both, so neither misses changes
        if code_changed or chatted:
            last_change = now
    return last_change is not None and now - last_change <= config.PROOF_MINUTES * 60


if __name__ == "__main__":
    # Test: python proof.py  -> then send a prompt and watch for your chat file
    scan_chats()
    print(f"Watching {len(chat_sizes)} chat files. Send a prompt now (Ctrl+C to stop).")
    try:
        while True:
            time.sleep(3)
            for path in scan_chats():
                print("Detected:", path)
    except KeyboardInterrupt:
        pass
