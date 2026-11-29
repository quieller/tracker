"""Start everything:  python app.py  then open http://127.0.0.1:5000"""
import logging
import os
import socket
import sys
import time

from flask import Flask, jsonify, render_template

import config
import database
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
