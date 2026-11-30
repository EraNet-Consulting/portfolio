"""Dispatch Desk (demo build): field-service job dispatch.

Five tabs: New Job (Find Best Slot: ranks technician/day slots using the Task
Scheduler's engine, suburb travel times, Likely / Tight fit and skills), Skills
(who can do what, and where cover is thin), Today (work the day's runsheet),
Calendar (swimlane day view and week view with overload and overlap flags) and
Dashboard (utilisation, risk alerts, suburb coverage).
Ships with synthetic data. Changes live in the browser only; the spreadsheet
is never modified.

    python app.py   ->  http://127.0.0.1:5004
"""
import os
from pathlib import Path

from flask import Flask, jsonify, render_template
from openpyxl import load_workbook

# Travel minutes between suburbs (the scheduler script's matrix, trimmed to the demo's suburbs). Symmetric.
_T = {("Northfield", "Eastvale"): 18, ("Northfield", "Port Alder"): 32, ("Northfield", "Westmoor"): 26, ("Northfield", "Southbrook"): 40,
      ("Northfield", "Midhaven"): 15, ("Eastvale", "Port Alder"): 24, ("Eastvale", "Westmoor"): 38, ("Eastvale", "Southbrook"): 28,
      ("Eastvale", "Midhaven"): 20, ("Port Alder", "Westmoor"): 45, ("Port Alder", "Southbrook"): 22, ("Port Alder", "Midhaven"): 30,
      ("Westmoor", "Southbrook"): 35, ("Westmoor", "Midhaven"): 22, ("Southbrook", "Midhaven"): 26}
SUBURBS = sorted({s for pair in _T for s in pair})
TRAVEL = {a: {b: (8 if a == b else _T.get((a, b), _T.get((b, a)))) for b in SUBURBS} for a in SUBURBS}
# Rota rules applied when booking: weekdays worked (0 = Monday) and earliest start.
RULES = {"Mateo Fernandez": {"days": [0, 1, 2, 3], "earliest": 8.0, "note": "Mon-Thu only, no starts before 08:00"}}
DAY_START, DAY_END, DAY_LIMIT, DEPOT_MIN, BUFFER_MIN = 7.5, 17.0, 8.0, 15, 30

DATA = Path(os.environ.get("DEMO_XLSX", Path(__file__).parent / "data" / "demo_schedule.xlsx"))

app = Flask(__name__)


def sheet(wb, name):
    rows = list(wb[name].iter_rows(values_only=True))
    head = [str(h) for h in rows[0]]
    return [dict(zip(head, r)) for r in rows[1:] if any(r)]


def build():
    wb = load_workbook(DATA, read_only=True, data_only=True)
    rows, skills, clients = sheet(wb, "Schedule"), sheet(wb, "Skills"), sheet(wb, "Clients")
    techs = sorted({r["tech"] for r in rows if r["tech"]})
    days = sorted({str(r["day"])[:10] for r in rows if r["day"]})
    jobs = [{
        "id": r["id"], "client": r["client"], "suburb": r["suburb"], "title": r["title"], "skill": r["skill"],
        "tech": r["tech"], "day": str(r["day"])[:10] if r["day"] else None,
        "start": r["start"], "hours": float(r["hours"]), "priority": r["priority"],
    } for r in rows]
    skill_list = list(dict.fromkeys(r["skill"] for r in skills))
    return {
        "techs": techs, "days": days, "jobs": jobs, "today": days[3], "now": 10.5,
        "skill_list": skill_list,
        "skills": {t: {r["skill"]: int(r["level"]) for r in skills if r["tech"] == t} for t in techs},
        "clients": [{"name": c["client"], "suburb": c["suburb"]} for c in clients],
        "travel": TRAVEL, "rules": RULES,
        "cfg": {"day_start": DAY_START, "day_end": DAY_END, "day_limit": DAY_LIMIT, "depot_min": DEPOT_MIN, "buffer_min": BUFFER_MIN},
    }


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/data")
def api_data():
    return jsonify(build())


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5004, debug=False)
