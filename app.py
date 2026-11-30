"""Start everything:  python app.py  then open http://127.0.0.1:47821"""
import logging
import os
import socket
import sys
import time

from flask import Flask, jsonify, render_template, request

import config
import database
import goals
import stats
import tracker

# When started hidden with pythonw there is no terminal, so write messages to a file
if sys.stdout is None:
    folder = os.path.dirname(os.path.abspath(__file__))
    sys.stdout = sys.stderr = open(os.path.join(folder, "codestreak.log"), "a", buffering=1)

app = Flask(__name__)


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/live")
def live():
    """The page asks for this every few seconds."""
    now = tracker.current
    name = now["app"]
    return jsonify(
        app=stats.friendly(name) if name else None,
        coding=now["coding"],
        reason=now["reason"],
        proof_on=bool(config.PROJECT_FOLDERS),
        # 'stopped' if the tracker hasn't reported for a while
        status=now["status"] if time.time() - now["updated"] < 15 else "stopped",
        summary=stats.summary(),
    )


@app.route("/api/day/<day>")
def day(day):
    return jsonify(stats.day_detail(day))


@app.route("/api/month/<month>")
def month(month):
    return jsonify(stats.month_detail(month))


def change(action):
    """Run a goal change. Only accepts JSON, so other websites can't send one."""
    data = request.get_json(silent=True) if request.is_json else None
    if not isinstance(data, dict):
        return jsonify(error="Expected JSON"), 400
    try:
        action(data)
    except ValueError as error:
        return jsonify(error=str(error)), 400
    return jsonify(ok=True)


@app.post("/api/goal")
def set_main_goal():
    return change(lambda d: goals.save_main(d.get("minutes"), d.get("days")))


@app.post("/api/goals")
def add_goal():
    return change(goals.save_extra)


@app.post("/api/goals/<int:goal_id>")
def edit_goal(goal_id):
    return change(lambda d: goals.save_extra(d, goal_id))


@app.post("/api/goals/<int:goal_id>/delete")
def remove_goal(goal_id):
    return change(lambda d: goals.delete_extra(goal_id))


@app.post("/api/goals/<int:goal_id>/tick")
def tick_goal(goal_id):
    return change(lambda d: goals.tick(goal_id, bool(d.get("done"))))


def already_running():
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", config.PORT)) == 0


if __name__ == "__main__":
    # Two copies would count your time twice
    if already_running():
        sys.exit(f"Port {config.PORT} is busy. Is the tracker already running?")
    database.setup()
    tracker.start_in_background()
    logging.getLogger("werkzeug").setLevel(logging.ERROR)  # hide per-request logs
    print(f"Open http://127.0.0.1:{config.PORT}")
    # 127.0.0.1 means only your own computer can see your activity
    app.run(host="127.0.0.1", port=config.PORT)
