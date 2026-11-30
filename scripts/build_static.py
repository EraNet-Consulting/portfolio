"""Build in-browser versions of every demo into site/demos/<name>/.

Each Flask demo is a thin page plus a JSON endpoint. Here we call the same data
code once, save the result as data.json, and copy the page with its fetch()
pointed at that file. The result runs on any static host (GitHub Pages) and on
a phone, with no server. Run after changing any app or the sample data:

    python scripts/build_static.py
"""
import importlib.util
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "site" / "demos"

# folder -> function in app.py that returns the JSON the page fetches
APPS = {
    "task-dashboard": "build",
    "site-health": "build_queue",
    "management-dashboard": "summarise",
    "dispatch-desk": "build",
    "parcel-desk": "build",
    "campaign-desk": "build",
}

BANNER = ('<div style="background:#1b64be;color:#fff;font:13px system-ui,sans-serif;padding:8px 16px;display:flex;'
          'justify-content:space-between;gap:12px;flex-wrap:wrap"><span>Live demo &middot; runs in your browser on made-up '
          'sample data &middot; nothing is saved or sent</span><a style="color:#fff" href="../../">&larr; Back to portfolio</a></div>')

# Slides every date in the sample data so the demo's "today" is the visitor's real today.
# The data was generated as of 2026-11-26; all gaps (ages, overdue days) stay the same.
SHIFT_JS = """<script>
(() => {
  const M = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"], n = new Date();
  const delta = Math.round((Date.UTC(n.getFullYear(), n.getMonth(), n.getDate()) - Date.UTC(2026, 10, 26)) / 864e5);
  const p2 = x => String(x).padStart(2, "0"), mv = (y, m, d) => new Date(Date.UTC(y, m, d + delta));
  const shift = s => s
    .replace(/(\\d{4})-(\\d{2})-(\\d{2})/g, (_, y, m, d) => { const x = mv(+y, m - 1, +d); return x.getUTCFullYear() + "-" + p2(x.getUTCMonth() + 1) + "-" + p2(x.getUTCDate()); })
    .replace(/\\b(\\d{1,2}) (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)( \\d{4})?/g, (_, d, mo, y) => { const x = mv(y ? +y : 2026, M.indexOf(mo), +d); return (d.length > 1 ? p2(x.getUTCDate()) : x.getUTCDate()) + " " + M[x.getUTCMonth()] + (y ? " " + x.getUTCFullYear() : ""); });
  const f = window.fetch.bind(window);
  window.fetch = (u, o) => /data\\.json$/.test(String(u)) && delta ? f(u, o).then(r => r.text()).then(t => new Response(shift(t), {headers: {"Content-Type": "application/json"}})) : f(u, o);
})();
</script>"""


def load_app(folder):
    spec = importlib.util.spec_from_file_location(f"app_{folder.replace('-', '_')}", ROOT / folder / "app.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def build_app(folder, func):
    mod = load_app(folder)
    data = getattr(mod, func)()
    html = (ROOT / folder / "templates" / "index.html").read_text()
    html, n = re.subn(r'fetch\("/api/[a-z]+"\)', 'fetch("data.json")', html)
    assert n == 1, f"{folder}: expected one fetch() call, found {n}"
    html = html.replace("<body>", "<body>\n" + SHIFT_JS + BANNER, 1)
    dest = OUT / folder
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "index.html").write_text(html)
    (dest / "data.json").write_text(json.dumps(data, default=str))
    print(f"  {folder}: ok ({len(json.dumps(data, default=str)) // 1024} KB data)")


CONVERTER_PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Report Converter (demo)</title>
<style>
  :root { color-scheme: light dark; --s0:#f6f6f6; --s1:#fff; --line:#e4e4e4; --t1:#191919; --t2:#666; --blue:#257de0; --bad:#c62828; }
  @media (prefers-color-scheme: dark) { :root { --s0:#111; --s1:#191919; --line:#2e2e2e; --t1:#efefef; --t2:#9c9c9c; --blue:#338ced; --bad:#eb6263; } }
  * { box-sizing:border-box; }
  body { margin:0; font:14px/1.45 system-ui,-apple-system,"Segoe UI",sans-serif; background:var(--s0); color:var(--t1); }
  header { padding:18px 16px 6px; max-width:1100px; margin:auto; }
  h1 { font-size:20px; margin:0 0 2px; } .sub { color:var(--t2); font-size:13px; }
  main { max-width:1100px; margin:auto; padding:8px 16px 40px; display:grid; gap:14px; }
  .card { background:var(--s1); border:1px solid var(--line); border-radius:10px; padding:14px 16px; }
  h2 { font-size:14px; margin:0 0 10px; }
  .pdfs { display:flex; flex-wrap:wrap; gap:8px; }
  .pdfs a { border:1px solid var(--line); border-radius:8px; padding:6px 10px; text-decoration:none; color:var(--blue); font-size:13px; }
  .tabs { display:flex; gap:6px; flex-wrap:wrap; margin-bottom:10px; }
  .tabs button { font:inherit; font-size:13px; border:1px solid var(--line); background:var(--s1); color:var(--t1); border-radius:99px; padding:4px 12px; cursor:pointer; }
  .tabs button[aria-pressed="true"] { background:var(--blue); border-color:var(--blue); color:#fff; }
  .scroll { overflow-x:auto; }
  table { width:100%; border-collapse:collapse; }
  th, td { text-align:left; padding:7px 8px; border-bottom:1px solid var(--line); font-size:13px; white-space:nowrap; }
  th { color:var(--t2); font-weight:500; font-size:12px; }
  td.sev3::before { content:"\\25B2 "; color:var(--bad); font-size:10px; }
  .steps { display:grid; grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); gap:10px; }
  .steps div { border:1px solid var(--line); border-radius:8px; padding:10px 12px; font-size:13px; }
  .steps b { display:block; margin-bottom:2px; }
  main { grid-template-columns:minmax(0,1fr); } .card { overflow-x:auto; }
  @media (max-width:700px) {
    table.stack tr:first-child { display:none; }
    table.stack, table.stack tbody, table.stack tr, table.stack td { display:block; }
    table.stack tr { border:1px solid var(--line); border-radius:8px; margin:0 0 8px; padding:4px 10px; }
    table.stack td { display:flex; justify-content:space-between; gap:12px; border:0; padding:4px 0; white-space:normal; }
    table.stack td::before { content:attr(data-label); color:var(--t2); font-size:12px; flex:none; }
  }
  footer { text-align:center; color:var(--t2); font-size:12px; padding:0 16px 28px; }
</style></head>
<body>
""" + BANNER + """
<header><h1>Report Converter</h1><div class="sub">Kestrel Bay Systems (fictional) &middot; fake report PDFs &middot; <span id="count"></span></div></header>
<main>
  <section class="card"><h2>How it works</h2>
    <div class="steps">
      <div><b>1. Reports arrive as PDFs</b>One file per report type per day. Open a sample below.</div>
      <div><b>2. convert.py reads them</b>Finds the report type and date, extracts the table, assigns a severity.</div>
      <div><b>3. One master workbook</b>A tab per report type. Re-running skips rows it already has.</div>
      <div><b>4. Dashboard reads the master</b>The Site Health demo is built on exactly this layout.</div>
    </div></section>
  <section class="card"><h2>Sample input PDFs <span class="sub">(3 of the 22 shown)</span></h2><div class="pdfs" id="pdfs"></div></section>
  <section class="card"><h2>Output: master workbook</h2>
    <div class="tabs" id="tabs"></div><div class="scroll"><table id="t" class="stack"></table></div></section>
</main>
<footer>All names, codes and reports are generated. Run it yourself: see the project README on GitHub.</footer>
<script>
const $ = id => document.getElementById(id);
fetch("data.json").then(r => r.json()).then(d => {
  const tabs = Object.keys(d.tabs); let cur = tabs[0];
  $("count").textContent = d.pdf_total + " PDFs in, " + tabs.reduce((n, t) => n + d.tabs[t].length, 0) + " rows out";
  $("pdfs").innerHTML = d.pdfs.map(p => `<a href="pdfs/${p}" target="_blank" rel="noopener">${p}</a>`).join("");
  const draw = () => {
    $("tabs").innerHTML = tabs.map(t => `<button aria-pressed="${t === cur}" data-t="${t}">${t} (${d.tabs[t].length})</button>`).join("");
    $("tabs").querySelectorAll("button").forEach(b => b.onclick = () => { cur = b.dataset.t; draw(); });
    $("t").innerHTML = "<tr><th>date</th><th>client_code</th><th>client</th><th>event</th><th>severity</th></tr>" +
      d.tabs[cur].map(r => `<tr><td>${r.date}</td><td>${r.client_code}</td><td>${r.client}</td><td>${r.event}</td><td class="${r.severity >= 3 ? "sev3" : ""}">${r.severity}</td></tr>`).join("");
    const t = $("t"), hs = [...t.rows[0].cells].map(c => c.textContent);
    [...t.rows].slice(1).forEach(r => [...r.cells].forEach((c, i) => c.dataset.label = hs[i]));
  };
  draw();
});
</script></body></html>
"""


def build_converter():
    from openpyxl import load_workbook
    rc = ROOT / "report-converter"
    wb = load_workbook(rc / "output" / "master.xlsx", read_only=True, data_only=True)
    tabs = {}
    for ws in wb.worksheets:
        rows = list(ws.iter_rows(values_only=True))
        head = [str(h) for h in rows[0]]
        tabs[ws.title] = [dict(zip(head, r)) for r in rows[1:] if any(r)]
    dest = OUT / "report-converter"
    (dest / "pdfs").mkdir(parents=True, exist_ok=True)
    pdfs = sorted(p.name for p in (rc / "sample_pdfs").glob("*.pdf") if p.name.endswith("2026-11-26.pdf"))
    for name in pdfs:
        shutil.copy(rc / "sample_pdfs" / name, dest / "pdfs" / name)
    (dest / "index.html").write_text(CONVERTER_PAGE)
    total = len(list((rc / "sample_pdfs").glob("*.pdf")))
    (dest / "data.json").write_text(json.dumps({"tabs": tabs, "pdfs": pdfs, "pdf_total": total}, default=str))
    print(f"  report-converter: ok ({len(pdfs)} sample PDFs linked)")


if __name__ == "__main__":
    print("Building static demos into site/demos/")
    for folder, func in APPS.items():
        build_app(folder, func)
    build_converter()
