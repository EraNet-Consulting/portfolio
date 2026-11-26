"""Report Converter (demo build).

Turns a folder of daily monitoring-report PDFs into one master workbook with a
tab per report type: the layout the Site Health demo reads. Safe to re-run:
rows already in the master are skipped, so you can drop in each day's PDFs and
run it again.

    python convert.py                      # sample_pdfs/  ->  output/master.xlsx
    python convert.py <pdf_folder> <master.xlsx>
"""
import re
import sys
from pathlib import Path

import pdfplumber
from openpyxl import Workbook, load_workbook

HERE = Path(__file__).parent
COLUMNS = ["date", "client_code", "client", "event", "severity"]

# Severity isn't printed on the PDFs, so it's assigned from the event wording.
# Edit this to match how you rank faults; higher = more urgent.
SEVERITY = {
    "no signals received": 3, "loss of polling": 3,
    "battery test failure": 2, "battery low": 2, "serial connection": 2,
}
DEFAULT_SEVERITY = 1

REPORT_RE = re.compile(r"Report:\s*(.+?)\s+Date:\s*(\d{4}-\d{2}-\d{2})")


def severity(event):
    low = event.lower()
    return next((v for k, v in SEVERITY.items() if k in low), DEFAULT_SEVERITY)


def parse_pdf(path):
    """Return (report_type, date, [records]) or raise ValueError with a reason."""
    with pdfplumber.open(path) as pdf:
        text = "\n".join(page.extract_text() or "" for page in pdf.pages)
        m = REPORT_RE.search(text)
        if not m:
            raise ValueError("no 'Report: ... Date: ...' header found")
        report, day = m.group(1), m.group(2)
        records = []
        for page in pdf.pages:
            for table in page.extract_tables():
                head = [(c or "").strip().lower() for c in table[0]]
                if "client code" not in head:
                    continue
                idx = {name: head.index(name) for name in ("client code", "client", "event")}
                for row in table[1:]:
                    cells = [(c or "").replace("\n", " ").strip() for c in row]
                    if not cells[idx["client code"]]:
                        continue
                    ev = cells[idx["event"]]
                    records.append({"date": day, "client_code": cells[idx["client code"]],
                                    "client": cells[idx["client"]], "event": ev, "severity": severity(ev)})
        if not records:
            raise ValueError("header found but no table rows parsed")
    return report, day, records


def load_master(path):
    """Existing master -> {tab: [record, ...]}"""
    master = {}
    if path.exists():
        try:
            sheets = load_workbook(path, read_only=True, data_only=True).worksheets
        except Exception as exc:
            sys.exit(f"Can't open existing master {path} ({exc.__class__.__name__}). Move or delete it and re-run.")
        for ws in sheets:
            rows = list(ws.iter_rows(values_only=True))
            if rows:
                head = [str(h) for h in rows[0]]
                master[ws.title] = [dict(zip(head, r)) for r in rows[1:] if any(r)]
    return master


def save_master(master, path):
    wb = Workbook()
    wb.remove(wb.active)
    for tab, rows in sorted(master.items()):
        ws = wb.create_sheet(tab[:31])
        ws.append(COLUMNS)
        for r in sorted(rows, key=lambda r: (str(r["date"]), r["client_code"])):
            ws.append([r.get(c) for c in COLUMNS])
        for col in ws.columns:
            ws.column_dimensions[col[0].column_letter].width = min(40, max(len(str(c.value or "")) for c in col) + 2)
        ws.freeze_panes = "A2"
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)


def main(pdf_dir, master_path):
    master = load_master(master_path)
    seen = {tab: {(str(r["date"])[:10], r["client_code"], r["event"]) for r in rows} for tab, rows in master.items()}
    added = skipped = 0
    problems = []
    pdfs = sorted(pdf_dir.glob("*.pdf"))
    for pdf in pdfs:
        try:
            report, day, records = parse_pdf(pdf)
        except Exception as exc:  # keep going; report at the end
            problems.append(f"{pdf.name}: {exc}")
            continue
        tab, keys = report[:31], seen.setdefault(report[:31], set())
        bucket = master.setdefault(tab, [])
        for r in records:
            key = (r["date"], r["client_code"], r["event"])
            if key in keys:
                skipped += 1
            else:
                keys.add(key); bucket.append(r); added += 1
    if master and (added or not master_path.exists()):
        save_master(master, master_path)
    print(f"{len(pdfs)} PDFs read, {added} rows added, {skipped} duplicates skipped -> {master_path}")
    if problems:
        print("Could not read:\n  " + "\n  ".join(problems))
        return 1
    return 0


if __name__ == "__main__":
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "sample_pdfs"
    target = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "output" / "master.xlsx"
    sys.exit(main(folder, target))
