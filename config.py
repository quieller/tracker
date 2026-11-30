"""Settings. Change these to fit how you work, then restart app.py."""

# How often (seconds) the tracker checks which app you're using
CHECK_EVERY = 2

# No mouse/keyboard input for this long = you're away, so nothing is counted.
# Raise it if you often watch tutorials without touching anything.
IDLE_LIMIT = 5 * 60

# Starting value only. After this, change the goal on the website.
DAILY_GOAL_MINUTES = 30

# XP rewards
XP_PER_CODING_MINUTE = 1
XP_GOAL_BONUS = 20      # extra XP each day you hit the goal
XP_PER_LEVEL = 100

# Apps that count as coding (lowercase, as shown on the website).
# Tip: run the tracker, look at the app names on the page, and add yours here.
CODING_APPS = [
    "code",            # VS Code
    "cursor",
    "pycharm64",
    "pycharm",
    "idea64",
    "devenv",          # Visual Studio
    "sublime_text",
    "notepad++",
    "pythonw",         # IDLE usually runs as pythonw
    "thonny",
]

# ---------- Anti-cheat ----------
# Coding only counts if you changed real code recently in one of these folders.
# Use r"..." so backslashes work, e.g. [r"C:\Users\you\Documents\projects"]
# Leave it empty to turn this check off (easier to cheat).
PROJECT_FOLDERS = [r"C:\Users\Ezecquiel\OneDrive\Desktop\TEMPORARY"]
CODE_FILE_TYPES = [".py", ".js", ".ts", ".html", ".css", ".java", ".c", ".cpp", ".cs", ".php", ".sql"]
PROOF_MINUTES = 10          # one real change counts for this long

# Prompting an agent also counts: these chat files grow when you chat.
# "~" is your user folder, "*" matches anything. Make it [] to turn this off.
_VSCODE = [r"%APPDATA%\Code\User", r"%APPDATA%\Code - Insiders\User"]
AGENT_CHAT_FILES = [
    *(v + r"\workspaceStorage\*\chatSessions\*.json*" for v in _VSCODE),
    *(v + r"\globalStorage\emptyWindowChatSessions\*.json*" for v in _VSCODE),
    r"~/.copilot/session-state/**/*.jsonl",   # Copilot agent / CLI sessions
    r"~/.claude/projects/**/*.jsonl",         # Claude Code
    r"~/.codex/sessions/**/*.jsonl",          # Codex
]
CODING_IDLE_LIMIT = 2 * 60  # coding stops counting after this long with no input

# Nicer names for the website (anything not listed shows its normal name)
FRIENDLY_NAMES = {
    "code": "VS Code",
    "chrome": "Google Chrome",
    "msedge": "Microsoft Edge",
    "explorer": "File Explorer",
    "pycharm64": "PyCharm",
    "windowsterminal": "Terminal",
    "devenv": "Visual Studio",
    "pythonw": "Python / IDLE",
}

# Apps that should never be counted (lock screen etc.)
IGNORED_APPS = ["lockapp", "logonui", "loginwindow"]

PORT = 47821
