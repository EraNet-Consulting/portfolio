"""Parcel Desk (demo build): purchase-order deliveries, returned stock and the three label types.

Tabs: Deliveries (purchase orders by supplier, delivery state, with a label per PO),
Returns (log returned equipment, working status, condition, action; label per item),
Postage Label (a To / From parcel label). Labels are drawn 100 x 150 mm at 300 dpi
in the browser and downloaded as a PDF of exactly that size.
Ships with synthetic data. Changes live in the browser only; the spreadsheet is never modified.

    python app.py   ->  http://127.0.0.1:5005
"""
import json
import os
from datetime import date
from pathlib import Path

from flask import Flask, jsonify, render_template
from openpyxl import load_workbook

DATA = Path(os.environ.get("DEMO_XLSX", Path(__file__).parent / "data" / "demo_parcels.xlsx"))

RETURN_CONDITIONS = ["Brand new - unopened, original",
                     "Brand new - opened with original box, all accessories",
                     "Brand new - unit only and/or non-original box, no accessories",
                     "Refurbished sellable (max value) - Demo stock / Good condition",
                     "Refurbished sellable (discount allowed) - Working, cosmetic marks",
                     "Refurbished unsellable - Working, usable, testing/last resort replacement only"]
RETURN_ACTIONS = ["None - Customer's property", "Data wipe / Reset & return to stock", "Return to stock as new", "To be tested",
                  "Tested & return to client", "Arrange RMA / return to supplier for credit/replacement",
                  "Send to supplier/repairer for repair", "Keep for parts", "Dispose / e-waste"]
RETURN_WORKING = ["Faulty", "Working - new", "Working - Tested", "Faulty - intermittent / suspected fault", "Unknown"]
SENDER = {"name": "", "company": "Kestrel Bay Systems (fictional)", "address": "12 Placeholder Ave", "suburb": "Northfield",
          "state": "VIC", "postcode": "9999", "phone": "0000 000 000"}

app = Flask(__name__)


def rows(wb, name):
    data = list(wb[name].iter_rows(values_only=True))
    head = [str(h) for h in data[0]]
    return [{k: ("" if v is None else v) for k, v in zip(head, r)} for r in data[1:] if any(v is not None for v in r)]


def build():
    wb = load_workbook(DATA, read_only=True, data_only=True)
    pos = rows(wb, "PurchaseOrders")
    for i, p in enumerate(pos):
        p["id"] = f"PO{i + 1}"
        p["items"] = json.loads(p["items"] or "[]")
        p["job"] = json.loads(p["job"]) if p["job"] else None
    returns = rows(wb, "ReturnedStock")
    for r in returns:
        r["jn"], r["tested"] = str(r["jn"]), str(r["tested"])
        r["history"] = []
    as_of = max(date.fromisoformat(p["date"]) for p in pos).isoformat()
    return {"as_of": "2026-11-26" if as_of < "2026-11-26" else as_of, "pos": pos, "returns": returns, "jobs": rows(wb, "Jobs"),
            "pms": sorted({p["job"]["pm"] for p in pos if p["job"]}), "conditions": RETURN_CONDITIONS, "actions": RETURN_ACTIONS,
            "working": RETURN_WORKING, "sender": SENDER}


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/data")
def api_data():
    return jsonify(build())


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5005, debug=False)
