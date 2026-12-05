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
    "billing-desk": "build",
}

BANNER = ('<style>.avtop{background:#0F1E2B;color:#fff;font:13px/1.35 system-ui,-apple-system,Segoe UI,sans-serif;padding:9px 16px;display:flex;align-items:center;gap:8px 16px;flex-wrap:wrap;position:sticky;top:0;z-index:60}'
          '.avtop.sm{padding:5px 16px}.avtop.sm .msg{display:none}.avtop.sm .all{padding:4px 10px}.avtop a{text-decoration:none}.avtop .nm{color:#fff;font-weight:800;font-size:15px;box-shadow:inset 0 -5px 0 #F5C518;display:inline-flex;align-items:center;gap:8px}'
          '.avtop .in{background:#0A66C2;color:#fff;border-radius:3px;width:19px;height:19px;line-height:19px;text-align:center;font-weight:800;font-size:11px;box-shadow:none}'
          '.avtop .msg{color:#b7c3cf;flex:1 1 220px}.avtop .all{background:#F5C518;color:#0F1E2B;font-weight:700;border-radius:6px;padding:6px 12px;margin-left:auto}'
          '.avtop .all:hover{background:#ffd84a}.avtop a:focus-visible{outline:3px solid #fff;outline-offset:2px}'
          '@media(max-width:560px){.avtop .msg{order:3;flex-basis:100%}}</style>'
          '<div class="avtop"><a class="nm" href="https://www.linkedin.com/in/eranguershon" target="_blank" rel="noopener" aria-label="Jerry Guershon on LinkedIn (opens in a new tab)">'
          '<span>Jerry Guershon</span><span class="in" aria-hidden="true">in</span></a>'
          '<span class="msg">Live demo on made-up data. Runs in your browser; nothing is saved or sent.</span>'
          '<a class="all" href="../../">&larr; All demos</a></div>'
          '<script>(function(){var b=document.querySelector(".avtop");function h(){document.documentElement.style.setProperty("--avh",b.offsetHeight+"px")}function f(){b.classList.toggle("sm",window.scrollY>40);h()}addEventListener("scroll",f,{passive:true});addEventListener("resize",h);if(window.ResizeObserver)new ResizeObserver(h).observe(b);f()})()</script>')

def stepper(cur):
    def t(n, label, href):
        return '<a data-s="%d" href="%s"%s><span class="n">%d</span> %s</a>' % (n, href, ' aria-current="page"' if cur == n else '', n, label)
    return ('<style>.avstep{position:sticky;top:var(--avh,0px);z-index:45;background:var(--surface-0,var(--s0,#f6f6f6));--l:#e4e4e4;--m:#666;--k:#191919;--b:#257de0;display:flex;align-items:flex-end;gap:4px;padding:8px 16px 0;border-bottom:1px solid var(--l);font:14px/1.3 system-ui,-apple-system,Segoe UI,sans-serif;overflow-x:auto;white-space:nowrap}'
            '@media(prefers-color-scheme:dark){.avstep{--l:#2e2e2e;--m:#9c9c9c;--k:#efefef;--b:#338ced}}'
            '.avstep em{font-style:normal;color:var(--m);font-size:12px;padding:0 10px 11px 0}'
            '.avstep a{color:var(--m);text-decoration:none;padding:9px 14px;border-bottom:2px solid transparent;margin-bottom:-1px}'
            '.avstep a[aria-current]{color:var(--k);font-weight:600;border-bottom-color:var(--b)}.avstep a:hover{color:var(--k)}.avstep a:focus-visible{outline:2px solid var(--b);outline-offset:-2px}'
            '@media(max-width:560px){.avstep{padding-left:8px;padding-right:8px}.avstep em{display:none}.avstep a{padding:9px 8px;font-size:13px}}</style>'
            '<nav class="avstep" aria-label="Site Health project"><em>Site Health project</em>'
            + t(1, "PDFs to Excel", "../report-converter/") + t(2, "Monitoring queue", "../site-health/#queue") + t(3, "Event guide", "../site-health/#guide") + '</nav>')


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



BRIEFS = {
    "task-dashboard": {"pipe": ["Pipeline", "Shows every open task by status, so you can see where work is piling up. Use it each morning to spot stages that are filling faster than they clear."],
        "work": ["Technician workload", "Compares how many tasks each technician holds and how old they are. Use it to rebalance work before someone is overloaded."],
        "stale": ["Stale tasks", "Lists tasks whose status has not changed for too long. Open it to find jobs that were forgotten and need a nudge or a call."],
        "all": ["All tasks", "A searchable list of every task. Use it to look up a job by client, number or status."]},
    "site-health": {"main": ["Site Health queue", "Turns the daily monitoring reports into a short list of client sites that need attention. Each card shows the repeating faults. Raise a task to send a technician, or dismiss it with a reason. Nothing leaves this page. The Event guide tab explains each event type."],
        "guide": ["Event guide", "A reference for every event type in the monitoring reports: what it indicates, the recommended action, and how often it has occurred. Press View clients to see who is affected, or open them in the queue."]},
    "management-dashboard": {"main": ["Management dashboard", "Three tabs: Summary shows where the money comes from and which quotes have gone quiet. Opportunities finds follow-up work in the job history. Outreach drafts a personal message for each."],
        "p-opp": ["Opportunities", "Finds clients with no service plan, repeat call-outs, and old lost quotes worth revisiting. Value is an estimate. Lost quotes count at 20 percent of their price."],
        "p-out": ["Outreach", "Pick a client to see a ready-to-edit message. Mark it contacted to track progress. This demo does not send anything."]},
    "dispatch-desk": {"p-newjob": ["New Job", "Finds the best technician and time for a new job. Choose a client from the menu, or press Random, then compare slots. The score weighs fit, travel time, a 30 minute gap between jobs and skills. The map shows that day's route. Confirm to book a demo task."],
        "p-skills": ["Skills", "Shows who can do which type of job: first choice, backup and others. The scheduler uses this to match a job to the right technician."],
        "p-today": ["Today", "Each technician's day at a glance, with a route map of the day's jobs. Tap a status to move a job along, or a pin for details. Use it to check the day is workable before the first job."],
        "p-calendar": ["Calendar", "Day and week view by technician. Free time lists gaps, All jobs lists the day, and the arrows jump between days."],
        "p-dashboard": ["Dashboard", "Workload and capacity across the week, so overloaded days and unscheduled jobs are easy to spot."]},
    "parcel-desk": {"p-deliveries": ["Deliveries", "Tracks purchase orders as parcels arrive. Tick items off, then print a label so stock goes to the right job."],
        "p-returns": ["Returns", "Records faulty or unwanted stock and the action to take, such as an RMA. Fill in the form and print the return label, or press Random to fill every box with sample data."],
        "p-label": ["Postage label", "Makes a label for outgoing parcels. The preview shows exactly what the label printer receives. Press Random to fill every box with sample data."]},
    "billing-desk": {"p-process": ["Process", "Shows how billing changed: the manual steps before, and what Stripe now does by itself every cycle. Switch to Setting up a client to see the steps done once per client."],
        "p-migrate": ["Migrate a client", "Pick a sample client and walk through the seven setup steps, from the periodic invoice to the confirmation email. This demo only simulates each step."],
        "p-exceptions": ["Failed payments", "A demo of the only step that needs a person: payments Stripe could not recover and flagged in Stripe. Review the drafted message, edit it, then approve. Nothing is sent in this demo."],
        "p-results": ["Results", "The outcome figures, all from the made-up sample data, plus how the demo was made."]},
    "campaign-desk": {"p-find": ["Find clients", "Lists clients who have not had a service for a while. Choose who to contact."],
        "p-text": ["Personal paragraph", "Write one personal line per client. It goes into the email in bold so each message reads as individual."],
        "p-send": ["Review and send", "Check each email, then send in batches of 25 so mail providers do not treat it as bulk mail. This demo only simulates sending."],
        "p-results": ["Results", "Shows who opened, clicked and booked. Follow up by phone with people who clicked but did not book. In production an email service such as Mailchimp supplies the open and click data; here the numbers are simulated."]},
}
BRIEF_CSS = "<style>.brief{display:flex;gap:10px;align-items:flex-start;background:#eef4ff;border:1px solid #cfe0fb;border-left:4px solid #1b64be;border-radius:8px;padding:8px 12px;margin:0 0 12px;font:13px/1.45 system-ui,sans-serif;color:#1f2a37;max-width:100%}.brief b{display:block;margin-bottom:1px}.brief .i{flex:none;width:18px;height:18px;border-radius:50%;background:#1b64be;color:#fff;font-size:12px;line-height:18px;text-align:center;font-weight:700}.brief.min{padding:5px 12px;align-items:center}.brief.min div span{display:none}.brief.min b{margin:0}.brief button{margin-left:auto;flex:none;border:0;background:none;color:#1b64be;cursor:pointer;font-size:12px;padding:0 0 0 8px}@media(min-width:1100px){#p-newjob>.brief,#p-calendar>.brief{max-width:760px}}</style>"
def brief_js(folder):
    return "<script>(function(){var B=" + json.dumps(BRIEFS[folder]) + ";var hide={};function add(el,k){var b=B[k];if(!el||!b||hide[k])return;if(el.firstElementChild&&el.firstElementChild.classList.contains('brief'))return;var d=document.createElement('div');d.className='brief';d.innerHTML='<span class=\"i\">i</span><div><b></b><span></span></div><button type=\"button\">Hide</button>';d.querySelector('b').textContent=b[0];d.querySelector('span:not(.i)').textContent=b[1];if(b[2]){var a=document.createElement('a');a.href=b[3];a.textContent=b[2]+' \\u2192';a.style.cssText='display:block;margin-top:3px;color:#1b64be;font-weight:600';d.querySelector('div').appendChild(a);}var bt=d.querySelector('button');bt.onclick=function(){var m=d.classList.toggle('min');bt.textContent=m?'Show info':'Hide';};el.insertBefore(d,el.firstChild);}function run(){Object.keys(B).forEach(function(k){add(k==='main'?document.querySelector('main'):document.getElementById(k),k);});}document.addEventListener('DOMContentLoaded',function(){run();new MutationObserver(run).observe(document.body,{childList:true,subtree:true});});})();</script>"

ICONS = '<link rel="icon" href="../../favicon.ico" sizes="48x48"><link rel="icon" type="image/png" sizes="32x32" href="../../favicon-32.png"><link rel="icon" type="image/png" sizes="16x16" href="../../favicon-16.png"><link rel="apple-touch-icon" href="../../apple-touch-icon.png">'
STICKY_CSS = "<style>nav.tabs,.tabs,#seg{position:sticky;top:var(--avh,0px);z-index:45}nav.tabs{background:var(--surface-0,#f6f6f6)}.tabs{background:var(--bg,#f5f6f8)}#seg{background:var(--surface-0,#f6f6f6);padding:6px 0}</style>"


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
    html = html.replace("</head>", BRIEF_CSS + "</head>", 1)
    html = html.replace("<head>", "<head>" + ICONS + STICKY_CSS, 1)
    html = html.replace("<body>", "<body>\n" + SHIFT_JS + BANNER + (stepper(2) if folder == "site-health" else "") + brief_js(folder), 1)
    dest = OUT / folder
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "index.html").write_text(html)
    (dest / "data.json").write_text(json.dumps(data, default=str))
    print(f"  {folder}: ok ({len(json.dumps(data, default=str)) // 1024} KB data)")


CONVERTER_PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Report Converter (demo)</title>
@@ICONS@@<style>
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
  .brief { display:flex; gap:10px; align-items:flex-start; background:#eef4ff; border:1px solid #cfe0fb; border-left:4px solid #1b64be; border-radius:8px; padding:8px 12px; margin:0 0 12px; font-size:13px; line-height:1.45; color:#1f2a37; } .brief b { display:block; margin-bottom:1px; } .brief .i { flex:none; width:18px; height:18px; border-radius:50%; background:#1b64be; color:#fff; font-size:12px; line-height:18px; text-align:center; font-weight:700; } .brief button { margin-left:auto; flex:none; border:0; background:none; color:#1b64be; cursor:pointer; font:inherit; font-size:12px; padding:0 0 0 8px; }
  .brief.min { padding:5px 12px; align-items:center; } .brief.min div span { display:none; } .brief.min b { margin:0; }
  .xl .brief { margin:8px 16px 4px; }
  .xl { padding:0; overflow:hidden; } .xl h2 { padding:12px 16px 0; }
  .xlbar { display:flex; justify-content:space-between; align-items:center; gap:10px; flex-wrap:wrap; background:#217346; color:#fff; padding:8px 14px; font-size:13px; margin-top:8px; }
  .xlbar .xlsub { opacity:.8; margin-left:6px; } .xldl { background:#fff; color:#217346; text-decoration:none; font-weight:600; border-radius:5px; padding:5px 12px; font-size:13px; }
  .xlgrid { background:#fff; max-height:420px; overflow:auto; } .xlgrid table { border-collapse:separate; border-spacing:0; }
  .xlgrid th { position:sticky; top:0; background:#e6e9ec; color:#333; border:1px solid #c9ced3; text-align:center; font-weight:600; }
  .xlgrid td { border:1px solid #e1e5e9; } .xlgrid td.rn, .xlgrid th.rn { background:#e6e9ec; color:#555; text-align:center; border:1px solid #c9ced3; font-size:12px; width:36px; }
  .xltabs { display:flex; gap:0; background:#e6e9ec; border-top:1px solid #c9ced3; padding:0 8px; overflow-x:auto; }
  .xltabs button { font:inherit; font-size:13px; border:0; border-right:1px solid #c9ced3; background:transparent; color:#333; padding:7px 16px; cursor:pointer; white-space:nowrap; }
  .xltabs button[aria-selected="true"] { background:#fff; color:#217346; font-weight:600; box-shadow:inset 0 -3px 0 #217346; }
  .xlnote { margin:0; padding:8px 16px 12px; font-size:12px; color:var(--t2); }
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
    .xlgrid td.rn, .xlgrid th.rn { display:none; } table.stack tr:first-child { display:none; }
    table.stack, table.stack tbody, table.stack tr, table.stack td { display:block; }
    table.stack tr { border:1px solid var(--line); border-radius:8px; margin:0 0 8px; padding:4px 10px; }
    table.stack td { display:flex; justify-content:space-between; gap:12px; border:0; padding:4px 0; white-space:normal; }
    table.stack td::before { content:attr(data-label); color:var(--t2); font-size:12px; flex:none; }
  }
  footer { text-align:center; color:var(--t2); font-size:12px; padding:0 16px 28px; }
</style></head>
<body>
""" + BANNER + stepper(1) + """
<header><h1>Report Converter</h1><div class="sub">Kestrel Bay Systems (fictional) &middot; fake report PDFs &middot; <span id="count"></span></div></header>
<main>
  <section class="card"><h2>How it works</h2>
    <div class="steps">
      <div><b>1. Reports arrive as PDFs</b>One file per report type per day. Open a sample below.</div>
      <div><b>2. convert.py reads them</b>Finds the report type and date, extracts the table, assigns a severity.</div>
      <div><b>3. One master workbook</b>A tab per report type. Re-running skips rows it already has.</div>
      <div><b>4. Dashboard reads the master</b>The <a href="../site-health/">Site Health demo</a> is built on exactly this layout.</div>
    </div></section>
  <section class="card"><div class="brief"><span class="i">i</span><div><b>Sample input PDFs</b><span>These are the daily reports as monitoring companies send them: one PDF per report type per day. Open one to see what the script has to read.</span></div><button type="button" onclick="var d=this.parentNode,m=d.classList.toggle('min');this.textContent=m?'Show info':'Hide'">Hide</button></div><h2>Sample input PDFs <span class="sub">(3 of the 22 shown)</span></h2><div class="pdfs" id="pdfs"></div></section>
  <section class="card xl"><h2>Output: the master Excel workbook</h2><div class="brief"><span class="i">i</span><div><b>Master workbook</b><span>The result of running convert.py over all the PDFs. Each worksheet is one report type with one row per event and a severity score, which the Site Health demo reads. Download it to open in Excel.</span></div><button type="button" onclick="var d=this.parentNode,m=d.classList.toggle('min');this.textContent=m?'Show info':'Hide'">Hide</button></div>
    <div class="xlbar"><span class="xlname"><b>master.xlsx</b> <span class="xlsub" id="xlsub"></span></span><a class="xldl" href="master.xlsx" download>Download master.xlsx</a></div>
    <div class="scroll xlgrid"><table id="t" class="stack"></table></div>
    <div class="xltabs" id="tabs" role="tablist" aria-label="Worksheets"></div>
    <p class="xlnote">This is the same file the script writes: one worksheet per report type, one row per event. The table above and the download hold the same sample data (21&ndash;26 Nov 2026).</p></section>
</main>
<footer>All names, codes and reports are generated.</footer>
<script>
const $ = id => document.getElementById(id);
fetch("data.json").then(r => r.json()).then(d => {
  const tabs = Object.keys(d.tabs); let cur = tabs[0];
  $("count").textContent = d.pdf_total + " PDFs in, " + tabs.reduce((n, t) => n + d.tabs[t].length, 0) + " rows out";
  $("pdfs").innerHTML = d.pdfs.map(p => `<a href="pdfs/${p}" target="_blank" rel="noopener">${p}</a>`).join("");
  const draw = () => {
    $("tabs").innerHTML = tabs.map(t => `<button role="tab" aria-selected="${t === cur}" data-t="${t}">${t}</button>`).join("");
    $("tabs").querySelectorAll("button").forEach(b => b.onclick = () => { cur = b.dataset.t; draw(); });
    $("xlsub").textContent = "· sheet \u201c" + cur + "\u201d, " + d.tabs[cur].length + " rows";
    $("t").innerHTML = '<tr><th class="rn"></th><th>date</th><th>client_code</th><th>client</th><th>event</th><th>severity</th></tr>' +
      d.tabs[cur].map((r, i) => `<tr><td class="rn">${i + 2}</td><td>${r.date}</td><td>${r.client_code}</td><td>${r.client}</td><td>${r.event}</td><td class="${r.severity >= 3 ? "sev3" : ""}">${r.severity}</td></tr>`).join("");
    const t = $("t"), hs = [...t.rows[0].cells].map(c => c.textContent);
    [...t.rows].slice(1).forEach(r => [...r.cells].forEach((c, i) => { if (i) c.dataset.label = hs[i]; }));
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
    shutil.copy(rc / "output" / "master.xlsx", dest / "master.xlsx")
    (dest / "index.html").write_text(CONVERTER_PAGE.replace("@@ICONS@@", ICONS))
    total = len(list((rc / "sample_pdfs").glob("*.pdf")))
    (dest / "data.json").write_text(json.dumps({"tabs": tabs, "pdfs": pdfs, "pdf_total": total}, default=str))
    print(f"  report-converter: ok ({len(pdfs)} sample PDFs linked)")


if __name__ == "__main__":
    print("Building static demos into site/demos/")
    for folder, func in APPS.items():
        build_app(folder, func)
    build_converter()
