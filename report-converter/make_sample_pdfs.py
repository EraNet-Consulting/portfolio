"""Create fake monitoring-report PDFs so the converter has something to chew on.

Reads the synthetic events from ../demo_data/events.json and writes one PDF per
report type per day into ./sample_pdfs. All names and codes are invented.

    python make_sample_pdfs.py
"""
import json
from collections import defaultdict
from datetime import date
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

HERE = Path(__file__).parent
OUT = HERE / "sample_pdfs"
DAYS = 7


def main():
    events = json.loads((HERE.parent / "demo_data" / "events.json").read_text())
    latest = max(e["date"] for e in events)
    days = sorted({e["date"] for e in events})[-DAYS:]
    by_key = defaultdict(list)
    for e in events:
        if e["date"] in days:
            by_key[(e["report"], e["date"])].append(e)

    OUT.mkdir(exist_ok=True)
    styles = getSampleStyleSheet()
    for (report, day), rows in sorted(by_key.items()):
        name = f"{report.replace(' ', '_')}_{day}.pdf"
        doc = SimpleDocTemplate(str(OUT / name), pagesize=A4, title=f"{report} {day}")
        data = [["Client Code", "Client", "Event", "Time"]]
        for i, r in enumerate(sorted(rows, key=lambda r: r["client_code"])):
            data.append([r["client_code"], r["client"], r["event"], f"{6 + (i * 7) % 15:02d}:{(i * 13) % 60:02d}"])
        table = Table(data, repeatRows=1, colWidths=[75, 150, 190, 45])
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1b64be")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
        ]))
        doc.build([
            Paragraph("Kestrel Bay Monitoring Centre (fictional)", styles["Title"]),
            Paragraph(f"Report: {report} &nbsp;&nbsp; Date: {day}", styles["Normal"]),
            Spacer(1, 12), table, Spacer(1, 12),
            Paragraph(f"{len(rows)} record(s). Generated for demonstration only.", styles["Italic"]),
        ])
    print(f"wrote {len(by_key)} PDFs to {OUT} (latest day {latest})")


if __name__ == "__main__":
    main()
