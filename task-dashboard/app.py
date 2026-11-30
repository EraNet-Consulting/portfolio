"""Workflow Task Dashboard (demo build).

A copy of the real dashboard's layout running on made-up tasks: Pipeline by
status, Tech workload, Status vs last updated (staleness) and All tasks.
In the real tool the rows come from a task export or a live API pull; here they
come from a spreadsheet. Point DEMO_XLSX at another file with the same columns
to use your own.

    python app.py   ->  http://127.0.0.1:5001
"""
import os
from datetime import datetime
from pathlib import Path

from flask import Flask, jsonify, render_template
from openpyxl import load_workbook

DATA = Path(os.environ.get("DEMO_XLSX", Path(__file__).parent / "data" / "demo_tasks.xlsx"))
STATUS_ORDER = ["New", "Quoted", "Scheduled", "In Progress", "Awaiting Parts", "Awaiting Client"]
STALE_DEFAULT_DAYS = 7
STALE_OVERRIDES = {"Quoted": 14, "Awaiting Parts": 10}

app = Flask(__name__)


def load_tasks():
    ws = load_workbook(DATA, read_only=True, data_only=True).active
    rows = list(ws.iter_rows(values_only=True))
    head = [str(h) for h in rows[0]]
    return [dict(zip(head, r)) for r in rows[1:] if any(r)]


def build():
    raw = [t for t in load_tasks() if t["status"] in STATUS_ORDER]  # workflow tasks = not completed
    as_of = max(datetime.fromisoformat(str(t["updated"])) for t in raw)  # keeps the demo stable over time
    tasks = []
    for t in raw:
        since = (as_of - datetime.fromisoformat(str(t["updated"]))).days
        limit = STALE_OVERRIDES.get(t["status"], STALE_DEFAULT_DAYS)
        tasks.append({
            "number": t["number"], "name": t["title"], "client": t["client"], "location": t["location"] or "",
            "status": t["status"], "tech": t["tech"] or "Unassigned",
            "created": str(t["created"])[:10], "updated": str(t["updated"])[:10],
            "scheduled": str(t["scheduled"])[:10] if t["scheduled"] else "",
            "days_since_update": since, "threshold": limit, "stale": since > limit,
        })
    return {"mode": "demo", "loaded": as_of.strftime("%Y-%m-%d %H:%M"), "status_order": STATUS_ORDER,
            "techs": sorted({t["tech"] for t in tasks}), "tasks": tasks}


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/data")
def api_data():
    return jsonify(build())


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5001, debug=False)
