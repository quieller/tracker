"""Saves and loads your activity. Everything lives in activity.db (SQLite).

Only app names and seconds are stored, never window titles or what you type.
"""
import hashlib
import hmac
import os
import sqlite3
from contextlib import contextmanager

import config

SECRET = b"codestreak-row-seal"  # don't change: old rows would stop counting

DB_FILE = os.environ.get(
    "ACTIVITY_DB", os.path.join(os.path.dirname(os.path.abspath(__file__)), "activity.db")
)


@contextmanager
def connect():
    """Open the database, save changes, and always close it."""
    db = sqlite3.connect(DB_FILE, timeout=10)
    try:
        with db:
            yield db
    finally:
        db.close()


def sign(day, app, seconds, coded):
    """A seal on each row, so hand-editing activity.db doesn't work."""
    text = f"{day}|{app}|{seconds:.3f}|{coded:.3f}".encode()
    return hmac.new(SECRET, text, hashlib.sha256).hexdigest()


def setup():
    with connect() as db:
        db.execute(
            """CREATE TABLE IF NOT EXISTS usage (
                   day     TEXT NOT NULL,   -- like 2026-01-31
                   app     TEXT NOT NULL,
                   seconds REAL NOT NULL,
                   coded   REAL NOT NULL DEFAULT 0,  -- seconds that counted as coding
                   sig     TEXT NOT NULL DEFAULT '',
                   PRIMARY KEY (day, app)
               )"""
        )
        # The goal is locked per day, so lowering it later doesn't rewrite history
        db.execute("CREATE TABLE IF NOT EXISTS goals (day TEXT PRIMARY KEY, seconds REAL NOT NULL)")

        # Goal settings and the extra goals you add on the website
        db.execute("CREATE TABLE IF NOT EXISTS settings (name TEXT PRIMARY KEY, value TEXT NOT NULL)")
        db.execute(
            """CREATE TABLE IF NOT EXISTS extra_goals (
                   id      INTEGER PRIMARY KEY AUTOINCREMENT,
                   name    TEXT NOT NULL,
                   app     TEXT NOT NULL DEFAULT '',   -- empty = tick it off yourself
                   minutes INTEGER NOT NULL DEFAULT 0,
                   days    INTEGER NOT NULL DEFAULT 0, -- 0 = no end date
                   start   TEXT NOT NULL
               )"""
        )
        db.execute("CREATE TABLE IF NOT EXISTS ticks (goal INTEGER, day TEXT, PRIMARY KEY (goal, day))")

        # Upgrade data from the first version (happens only once)
        columns = [row[1] for row in db.execute("PRAGMA table_info(usage)")]
        if "coded" not in columns:
            db.execute("ALTER TABLE usage ADD COLUMN coded REAL NOT NULL DEFAULT 0")
            db.execute("ALTER TABLE usage ADD COLUMN sig TEXT NOT NULL DEFAULT ''")
            old = db.execute("SELECT day, app, seconds FROM usage").fetchall()
            for day, app, seconds in old:
                coded = seconds if app in config.CODING_APPS else 0
                db.execute(
                    "UPDATE usage SET coded = ?, sig = ? WHERE day = ? AND app = ?",
                    (coded, sign(day, app, seconds, coded), day, app),
                )
                db.execute(
                    "INSERT OR IGNORE INTO goals VALUES (?, ?)",
                    (day, config.DAILY_GOAL_MINUTES * 60),
                )


def read_setting(db, name, default):
    row = db.execute("SELECT value FROM settings WHERE name = ?", (name,)).fetchone()
    return row[0] if row else default


def goal_minutes():
    with connect() as db:
        return int(read_setting(db, "goal_minutes", config.DAILY_GOAL_MINUTES))


def add_time(day, app, seconds, coded=0):
    with connect() as db:
        minutes = int(read_setting(db, "goal_minutes", config.DAILY_GOAL_MINUTES))
        db.execute("INSERT OR IGNORE INTO goals VALUES (?, ?)", (day, minutes * 60))
        # Clock set back to an older day? Record the time, but no coding credit
        newest = db.execute("SELECT MAX(day) FROM usage").fetchone()[0]
        if newest and day < newest:
            coded = 0
        row = db.execute(
            "SELECT seconds, coded, sig FROM usage WHERE day = ? AND app = ?", (day, app)
        ).fetchone()
        if row and row[2] == sign(day, app, row[0], row[1]):
            seconds += row[0]
            coded += row[1]
        db.execute(
            "INSERT OR REPLACE INTO usage (day, app, seconds, coded, sig) VALUES (?, ?, ?, ?, ?)",
            (day, app, seconds, coded, sign(day, app, seconds, coded)),
        )


def all_rows():
    """Every untampered row as (day, app, seconds, coded)."""
    with connect() as db:
        rows = db.execute("SELECT day, app, seconds, coded, sig FROM usage").fetchall()
    return [row[:4] for row in rows if row[4] == sign(*row[:4])]


def daily_goals():
    """{day: goal in seconds}"""
    with connect() as db:
        return dict(db.execute("SELECT day, seconds FROM goals").fetchall())
