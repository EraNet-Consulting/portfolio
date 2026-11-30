"""Campaign Desk (demo build): plan, preview, send and measure a client email campaign.

Four steps: Audience (filter clients and see who gets skipped and why), Message
(pick a template and preview it merged for a real row), Send (pre-flight checks,
then a simulated send, nothing is emailed) and Results (open, click and
outcome rates for past campaigns, plus the one you just sent).
Ships with synthetic data. Changes live in the browser only.

    python app.py   ->  http://127.0.0.1:5006
"""
import os
from datetime import date
from pathlib import Path

from flask import Flask, jsonify, render_template
from openpyxl import load_workbook

DATA = Path(os.environ.get("DEMO_XLSX", Path(__file__).parent / "data" / "demo_campaigns.xlsx"))
app = Flask(__name__)


def sheet(wb, name):
    rows = list(wb[name].iter_rows(values_only=True))
    head = [str(h) for h in rows[0]]
    out = []
    for r in rows[1:]:
        if any(r):
            d = dict(zip(head, r))
            for k in ("renewal", "last_service", "sent"):
                if d.get(k):
                    d[k] = str(d[k])[:10]
            out.append(d)
    return out


def build():
    wb = load_workbook(DATA, read_only=True, data_only=True)
    return {"today": date(2026, 11, 26).isoformat(), "clients": sheet(wb, "Clients"),
            "templates": sheet(wb, "Templates"), "outreach": sheet(wb, "Outreach")}


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/data")
def api_data():
    return jsonify(build())


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5006, debug=False)
