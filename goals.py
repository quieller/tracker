"""The goals you edit on the website.

Anti-cheat: raising the main goal counts right away,
but lowering it only starts tomorrow.
"""
from datetime import date, timedelta

import config
import database


def number(value, low, high, label):
    try:
        value = int(value)
    except (TypeError, ValueError):
        raise ValueError(f"{label} must be a whole number")
    if not low <= value <= high:
        raise ValueError(f"{label} must be from {low} to {high}")
    return value


def progress(start, days, today):
    """Where you are in a goal that lasts a set number of days (0 = forever)."""
    if not days:
        return {"days": 0, "day": 0, "ends": None, "finished": False}
    first = date.fromisoformat(start)
    passed = (today - first).days + 1
    return {
        "days": days,
        "day": max(1, min(passed, days)),
        "ends": (first + timedelta(days=days - 1)).isoformat(),
        "finished": passed > days,
    }


def main_goal(done):
    """done = the set of dates where the coding goal was reached."""
    today = date.today()
    with database.connect() as db:
        minutes = int(database.read_setting(db, "goal_minutes", config.DAILY_GOAL_MINUTES))
        days = int(database.read_setting(db, "goal_days", 0))
        start = database.read_setting(db, "goal_start", today.isoformat())
    result = progress(start, days, today)
    first = date.fromisoformat(start)
    result["hit"] = sum(1 for d in done if days and 0 <= (d - first).days < days)
    result["minutes"] = minutes
    return result


def save_main(minutes, days):
    minutes = number(minutes, 1, 1440, "Minutes")
    days = number(days, 0, 3650, "Days")
    today = date.today()
    with database.connect() as db:
        old_days = int(database.read_setting(db, "goal_days", 0))
        start = database.read_setting(db, "goal_start", today.isoformat())
        # A new or finished challenge starts today. Otherwise keep the start date.
        if days != old_days and (not old_days or progress(start, old_days, today)["finished"]):
            start = today.isoformat()
        for name, value in (("goal_minutes", minutes), ("goal_days", days), ("goal_start", start)):
            db.execute("INSERT OR REPLACE INTO settings VALUES (?, ?)", (name, str(value)))
        # Today's goal can only go up
        db.execute(
            "UPDATE goals SET seconds = MAX(seconds, ?) WHERE day = ?",
            (minutes * 60, today.isoformat()),
        )


def extras(days_data):
    """Your extra goals with today's progress."""
    today = date.today()
    apps_today = days_data.get(today.isoformat(), {})
    with database.connect() as db:
        rows = db.execute("SELECT id, name, app, minutes, days, start FROM extra_goals ORDER BY id").fetchall()
        ticked = {r[0] for r in db.execute("SELECT goal FROM ticks WHERE day = ?", (today.isoformat(),))}
    result = []
    for goal_id, name, app, minutes, days, start in rows:
        seconds = apps_today.get(app, (0, 0))[0] if app else 0
        item = progress(start, days, today)
        item.update(
            id=goal_id, name=name, app=app, minutes=minutes, seconds=seconds,
            done=seconds >= minutes * 60 if app else goal_id in ticked,
        )
        result.append(item)
    return result


def save_extra(data, goal_id=None):
    """Add a goal, or change the one with goal_id."""
    name = str(data.get("name", "")).strip()[:60]
    if not name:
        raise ValueError("Give the goal a name")
    app = str(data.get("app", ""))[:100]
    minutes = number(data.get("minutes"), 1, 1440, "Minutes") if app else 0
    days = number(data.get("days", 0), 0, 3650, "Days")
    today = date.today()
    with database.connect() as db:
        if goal_id is None:
            db.execute(
                "INSERT INTO extra_goals (name, app, minutes, days, start) VALUES (?, ?, ?, ?, ?)",
                (name, app, minutes, days, today.isoformat()),
            )
            return
        old = db.execute("SELECT days, start FROM extra_goals WHERE id = ?", (goal_id,)).fetchone()
        if not old:
            raise ValueError("That goal no longer exists")
        old_days, start = old
        if days != old_days and (not old_days or progress(start, old_days, today)["finished"]):
            start = today.isoformat()
        db.execute(
            "UPDATE extra_goals SET name = ?, app = ?, minutes = ?, days = ?, start = ? WHERE id = ?",
            (name, app, minutes, days, start, goal_id),
        )


def delete_extra(goal_id):
    with database.connect() as db:
        db.execute("DELETE FROM extra_goals WHERE id = ?", (goal_id,))
        db.execute("DELETE FROM ticks WHERE goal = ?", (goal_id,))


def tick(goal_id, done):
    today = date.today().isoformat()
    with database.connect() as db:
        if done:
            db.execute("INSERT OR IGNORE INTO ticks VALUES (?, ?)", (goal_id, today))
        else:
            db.execute("DELETE FROM ticks WHERE goal = ? AND day = ?", (goal_id, today))
