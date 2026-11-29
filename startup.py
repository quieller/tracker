"""Start CodeStreak hidden every time you log in to Windows.

    python startup.py install
    python startup.py remove
"""
import os
import subprocess
import sys

NAME = "CodeStreak"
KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def main():
    action = sys.argv[1] if len(sys.argv) > 1 else ""
    if sys.platform != "win32" or action not in ("install", "remove"):
        sys.exit("On Windows, run: python startup.py install   (or: remove)")

    import winreg

    # pythonw.exe is Python without a black terminal window
    pythonw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "app.py")

    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, KEY, 0, winreg.KEY_SET_VALUE) as key:
        if action == "install":
            winreg.SetValueEx(key, NAME, 0, winreg.REG_SZ, f'"{pythonw}" "{script}"')
            subprocess.Popen([pythonw, script])  # also start it right now
            print("Installed. CodeStreak is running and will start when you log in.")
        else:
            try:
                winreg.DeleteValue(key, NAME)
            except FileNotFoundError:
                pass
            print("Removed from startup. To stop it now, end pythonw.exe in Task Manager.")


if __name__ == "__main__":
    main()
