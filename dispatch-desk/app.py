"""Dispatch Desk (demo build): field-service job dispatch.

Four tabs: New Job (suggests the best technician and slot from skills and free
time), Skills (who can do what, and where coverage is thin), Today (work the
day's runsheet), Calendar (week view with overload and overlap flags).
Ships with synthetic data. Changes live in the browser only; the spreadsheet
is never modified.

    python app.py   ->  http://127.0.0.1:5004
"""
import os
from pathlib import Path

from flask import Flask, jsonify, render_template
from openpyxl import load_workbook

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
    }


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/data")
def api_data():
    return jsonify(build())


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5004, debug=False)
