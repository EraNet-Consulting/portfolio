"""Parcel Desk (demo build): deliveries, returns and postage labels.

Three tabs: Deliveries (what's on order and what's late), Returns (supplier
returns from request to credit, with a flag for ones that need chasing), and
Postage Label (print a shipping label, optionally pre-filled from a return).
Ships with synthetic data. Changes live in the browser only; the spreadsheet
is never modified. The label is a generic demo layout, not any carrier's format.

    python app.py   ->  http://127.0.0.1:5005
"""
import os
from datetime import date
from pathlib import Path

from flask import Flask, jsonify, render_template
from openpyxl import load_workbook

DATA = Path(os.environ.get("DEMO_XLSX", Path(__file__).parent / "data" / "demo_parcels.xlsx"))
# Invented addresses for the invented suppliers (used to pre-fill return labels).
SUPPLIER_ADDRESS = {
    "Alder Distribution": ("Returns Dept", "Unit 4, 18 Sample Rd", "Eastvale", "VIC", "9999"),
    "Bramble Electronics Wholesale": ("Returns Dept", "22 Example St", "Midhaven", "VIC", "9999"),
    "Cinder Cable Supply": ("Goods Inward", "7 Placeholder Ave", "Westmoor", "VIC", "9999"),
    "Dune Security Parts": ("RMA Desk", "Shed 3, 51 Demo Pde", "Port Alder", "VIC", "9999"),
}

app = Flask(__name__)


def sheet(wb, name):
    rows = list(wb[name].iter_rows(values_only=True))
    head = [str(h) for h in rows[0]]
    return [{k: (str(v)[:10] if k in ("ordered", "expected", "opened", "updated") and v else v) for k, v in zip(head, r)}
            for r in rows[1:] if any(r)]


def build():
    wb = load_workbook(DATA, read_only=True, data_only=True)
    deliveries, returns = sheet(wb, "Deliveries"), sheet(wb, "Returns")
    as_of = max(date.fromisoformat(r["ordered"]) for r in deliveries)
    latest = max(date.fromisoformat(r["updated"]) for r in returns)
    return {"as_of": max(as_of, latest).isoformat(), "deliveries": deliveries, "returns": returns,
            "suppliers": {k: dict(zip(("attn", "street", "suburb", "state", "postcode"), v)) for k, v in SUPPLIER_ADDRESS.items()}}


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/data")
def api_data():
    return jsonify(build())


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5005, debug=False)
