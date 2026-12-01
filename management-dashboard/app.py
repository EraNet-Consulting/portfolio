"""Management Reporting Dashboard (demo build).

Turns a jobs spreadsheet into the numbers a manager asks for each week:
pipeline value, what was won recently, win rate, margin, where the money comes
from, and which quotes have gone quiet. Ships with synthetic sample data.

    python app.py   ->  http://127.0.0.1:5003
"""
import os
from collections import defaultdict
from datetime import date
from pathlib import Path

from flask import Flask, jsonify, render_template
from openpyxl import load_workbook

DATA = Path(os.environ.get("DEMO_XLSX", Path(__file__).parent / "data" / "demo_jobs.xlsx"))
OPEN = ("Lead", "Quoted")
WON = ("Won", "In Delivery", "Invoiced")
QUIET_DAYS = 21

app = Flask(__name__)


def load_jobs():
    ws = load_workbook(DATA, read_only=True, data_only=True).active
    rows = list(ws.iter_rows(values_only=True))
    head = [str(h) for h in rows[0]]
    jobs = [dict(zip(head, r)) for r in rows[1:] if any(r)]
    for j in jobs:
        j["created_d"] = date.fromisoformat(str(j["created"])[:10])
        j["closed_d"] = date.fromisoformat(str(j["closed"])[:10]) if j.get("closed") else None
    return jobs


INSTALLS = ("CCTV install", "Alarm system", "Access control", "Network / WiFi", "AV & intercom")
MIN_AGE = 60        # an install counts as "settled" this many days after it closed
LOST_CHANCE = 0.2   # a revisited lost quote is counted at 20% of its value
LOST_WAIT = 45      # revisit a lost quote after this many days


def opportunities(jobs, as_of):
    """Follow-up work hiding in the job history, ranked by estimated value."""
    contracts = [j for j in jobs if j["category"] == "Service contract" and j["stage"] in WON]
    plan = round(sum(j["value_ex_gst"] for j in contracts) / len(contracts) / 50) * 50 if contracts else 600
    by_client = defaultdict(list)
    for j in jobs:
        by_client[j["client_code"]].append(j)
    out = []
    for code, js in by_client.items():
        name = js[0]["client"]
        has_plan = any(j["category"] == "Service contract" and j["stage"] in WON for j in js)
        installs = [j for j in js if j["category"] in INSTALLS and j["stage"] in WON and j["closed_d"]
                    and (as_of - j["closed_d"]).days >= MIN_AGE]
        calls = [j for j in js if j["category"] == "Maintenance call-out" and j["stage"] in WON]
        if installs and not has_plan and len(calls) < 2:
            i = max(installs, key=lambda j: j["closed_d"])
            out.append({"type": "Service plan", "client": name, "code": code, "value": plan,
                        "why": f"{i['category']} finished {(as_of - i['closed_d']).days} days ago, no service plan"})
        if len(calls) >= 2 and not has_plan:
            out.append({"type": "Repeat call-outs", "client": name, "code": code, "value": plan,
                        "why": f"{len(calls)} paid call-outs and no service plan"})
        for j in js:
            if j["stage"] == "Lost" and j["closed_d"] and (as_of - j["closed_d"]).days >= LOST_WAIT \
               and j["category"] not in ("Maintenance call-out", "Service contract"):
                out.append({"type": "Lost quote", "client": name, "code": code, "value": round(j["value_ex_gst"] * LOST_CHANCE / 10) * 10,
                            "why": f"{j['category']} quote (${round(j['value_ex_gst']):,}) lost {(as_of - j['closed_d']).days} days ago"})
    seen, ranked = set(), []
    for o in sorted(out, key=lambda o: -o["value"]):
        k = (o["code"], o["type"])
        if k in seen:
            continue
        seen.add(k)
        if o["type"] == "Lost quote" and sum(r["type"] == "Lost quote" for r in ranked) >= 8:
            continue
        ranked.append(o)
    return ranked


def summarise():
    jobs = load_jobs()
    as_of = max([j["created_d"] for j in jobs] + [j["closed_d"] for j in jobs if j["closed_d"]])
    won = [j for j in jobs if j["stage"] in WON]
    lost = [j for j in jobs if j["stage"] == "Lost"]
    open_jobs = [j for j in jobs if j["stage"] in OPEN]

    won_30 = [j for j in won if j["closed_d"] and (as_of - j["closed_d"]).days <= 30]
    won_value = sum(j["value_ex_gst"] for j in won)
    margin = (won_value - sum(j["cost_ex_gst"] for j in won)) / won_value if won_value else 0

    months = sorted({(j["closed_d"].year, j["closed_d"].month) for j in won if j["closed_d"]})
    by_month = defaultdict(float)
    for j in won:
        if j["closed_d"]:
            by_month[(j["closed_d"].year, j["closed_d"].month)] += j["value_ex_gst"]

    def top(key, n=6):
        agg = defaultdict(float)
        for j in won:
            agg[j[key]] += j["value_ex_gst"]
        return [{"name": k, "value": round(v)} for k, v in sorted(agg.items(), key=lambda kv: -kv[1])[:n]]

    stage_rows = []
    for s in ("Lead", "Quoted", "Won", "In Delivery", "Invoiced"):
        sj = [j for j in jobs if j["stage"] == s]
        stage_rows.append({"stage": s, "count": len(sj), "value": round(sum(j["value_ex_gst"] for j in sj))})

    quiet = sorted((j for j in open_jobs if j["stage"] == "Quoted" and (as_of - j["created_d"]).days > QUIET_DAYS),
                   key=lambda j: j["created_d"])
    opps = opportunities(jobs, as_of)
    return {
        "opps": opps,
        "opp_total": sum(o["value"] for o in opps),
        "as_of": as_of.strftime("%d %b %Y"),
        "kpi": {
            "open_value": round(sum(j["value_ex_gst"] for j in open_jobs)),
            "open_count": len(open_jobs),
            "won_30": round(sum(j["value_ex_gst"] for j in won_30)),
            "won_30_count": len(won_30),
            "win_rate": round(100 * len(won) / (len(won) + len(lost))) if (won or lost) else 0,
            "avg_won": round(won_value / len(won)) if won else 0,
            "margin": round(100 * margin),
        },
        "months": [{"label": date(y, m, 1).strftime("%b"), "value": round(by_month[(y, m)])} for y, m in months],
        "stages": stage_rows,
        "categories": top("category"),
        "clients": top("client"),
        "quiet_days": QUIET_DAYS,
        "quiet": [{"id": j["id"], "client": j["client"], "category": j["category"], "value": round(j["value_ex_gst"]),
                   "age": (as_of - j["created_d"]).days} for j in quiet[:10]],
    }


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/summary")
def api_summary():
    return jsonify(summarise())


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5003, debug=False)
