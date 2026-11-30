"""Turns saved time into streaks, XP, levels and badges."""
from collections import defaultdict
from datetime import date, timedelta

import config
import database
import goals


def is_coding(app):
    return app in config.CODING_APPS


def friendly(app):
    return config.FRIENDLY_NAMES.get(app, app.title())


def load_days():
    """{'2026-01-31': {'code': (total_seconds, coding_seconds)}, ...}"""
    days = defaultdict(dict)
    for day, app, seconds, coded in database.all_rows():
        days[day][app] = (seconds, coded)
    return days


def coding_seconds(apps):
    return sum(coded for _, coded in apps.values())


def goal_for(day, goals):
    return goals.get(day) or database.goal_minutes() * 60


def goal_days(days):
    """The set of dates where you reached that day's coding goal."""
    locked = database.daily_goals()
    return {date.fromisoformat(d) for d, apps in days.items() if coding_seconds(apps) >= goal_for(d, locked)}


def current_streak(done, today):
    # If today isn't finished yet, the streak is still alive from yesterday
    day = today if today in done else today - timedelta(days=1)
    count = 0
    while day in done:
        count += 1
        day -= timedelta(days=1)
    return count


def best_streak(done):
    best = run = 0
    previous = None
    for day in sorted(done):
        run = run + 1 if previous and day - previous == timedelta(days=1) else 1
        best = max(best, run)
        previous = day
    return best


def summary():
    """Everything the top part of the website needs."""
    days = load_days()
    done = goal_days(days)
    today = date.today()

    total_coding = sum(coding_seconds(apps) for apps in days.values())
    xp = sum(
        int(coding_seconds(apps) // 60) * config.XP_PER_CODING_MINUTE for apps in days.values()
    ) + len(done) * config.XP_GOAL_BONUS
    best = best_streak(done)

    # Add your own badges here: (name, description, unlocked?)
    badges = [
        ("First Steps", "Hit your daily goal once", len(done) >= 1),
        ("On Fire", "3-day streak", best >= 3),
        ("Week Warrior", "7-day streak", best >= 7),
        ("Unstoppable", "30-day streak", best >= 30),
        ("Ten Hours", "Code 10 hours in total", total_coding >= 10 * 3600),
        ("Centurion", "Code 100 hours in total", total_coding >= 100 * 3600),
    ]

    week = []
    for back in range(6, -1, -1):
        day = today - timedelta(days=back)
        week.append({"label": day.strftime("%a"), "done": day in done, "today": back == 0})

    return {
        "today": today.isoformat(),
        "streak": current_streak(done, today),
        "best_streak": best,
        "xp": xp,
        "level": xp // config.XP_PER_LEVEL + 1,
        "level_xp": xp % config.XP_PER_LEVEL,
        "xp_per_level": config.XP_PER_LEVEL,
        "coding_today": coding_seconds(days.get(today.isoformat(), {})),
        "goal_seconds": goal_for(today.isoformat(), database.daily_goals()),
        "week": week,
        "main_goal": goals.main_goal(done),
        "extra_goals": goals.extras(days),
        "known_apps": sorted(
            ({"key": a, "name": friendly(a)} for a in {a for apps in days.values() for a in apps}),
            key=lambda item: item["name"].lower(),
        ),
        "badges": [{"name": n, "info": i, "unlocked": u} for n, i, u in badges],
    }


def day_detail(day):
    """Apps used on one date, biggest first."""
    apps = load_days().get(day, {})
    ordered = sorted(apps.items(), key=lambda item: item[1][0], reverse=True)
    return {
        "day": day,
        "total": sum(seconds for seconds, _ in apps.values()),
        "coding": coding_seconds(apps),
        "apps": [
            {"name": friendly(app), "seconds": seconds, "coding": coded > 0}
            for app, (seconds, coded) in ordered
        ],
    }


def month_detail(month):
    """For the calendar. month looks like '2026-01'."""
    goals = database.daily_goals()
    result = {}
    for day, apps in load_days().items():
        if day.startswith(month):
            coded = coding_seconds(apps)
            result[day] = "goal" if coded >= goal_for(day, goals) else "coded" if coded >= 60 else "used"
    return result
