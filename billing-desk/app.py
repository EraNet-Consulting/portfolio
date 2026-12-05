"""Payment Automation (demo build): quarterly and yearly subscription billing run by Stripe, with a person handling only exceptions.

Shows how clients moved from "AroFlo invoice, email it, chase it, reconcile in Xero"
to Stripe subscription billing: the setup steps done once per client, the automatic
cycle after that, and an exceptions queue for payments Stripe could not recover.
A person reviews and approves every message before it would be sent.
Ships with synthetic data (a fictional company, "Kestrel Bay Systems"). There is no
live Stripe, AroFlo or Xero connection, and nothing is sent. Changes live in the browser only.

    python app.py   ->  http://127.0.0.1:5007
"""
import os
from datetime import date
from pathlib import Path

from flask import Flask, jsonify, render_template
from openpyxl import load_workbook

DATA = Path(os.environ.get("DEMO_XLSX", Path(__file__).parent / "data" / "demo_billing.xlsx"))
app = Flask(__name__)
DATE_COLS = ("due_date", "last_payment", "card_expiry", "link_sent")


def sheet(wb, name):
    rows = list(wb[name].iter_rows(values_only=True))
    head = [str(h) for h in rows[0]]
    out = []
    for r in rows[1:]:
        if any(r):
            d = dict(zip(head, r))
            for k in DATE_COLS:
                if d.get(k):
                    d[k] = str(d[k])[:10]
            out.append(d)
    return out


def build():
    wb = load_workbook(DATA, read_only=True, data_only=True)
    return {"today": date(2026, 11, 26).isoformat(), "clients": sheet(wb, "Clients"), "results": sheet(wb, "Results")}


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/data")
def api_data():
    return jsonify(build())


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5007, debug=False)
