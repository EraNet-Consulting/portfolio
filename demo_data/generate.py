"""Synthetic demo data for the portfolio dashboards.

Everything here is invented: the company ("Kestrel Bay Systems"), clients,
technicians, addresses and events. No real data is read or derived.
Seeded so every run produces the same dataset.

Usage: python generate.py  -> writes tasks.json, sites.json, events.json
"""
import json
import random
from datetime import datetime, timedelta
from pathlib import Path

SEED = 20261126
random.seed(SEED)
NOW = datetime(2026, 11, 26, 9, 0)
OUT = Path(__file__).parent

TECHS = ["Sam Okafor", "Priya Lindqvist"]

CLIENT_NAMES = [
    "Ashgrove Dental", "Bluegum Cafe", "Corvus Logistics", "Delmar Apartments",
    "Eastfield Veterinary", "Fernbank Primary", "Gantry Print Co", "Harlow Physio",
    "Ironbark Storage", "Juniper Hair Studio", "Kelvin Auto Group", "Lanternfish Bistro",
    "Marlow Accounting", "Nettle & Co Florist", "Oakridge Church Hall", "Pelican Marine Supplies",
    "Quarry Lane Gym", "Redwater Pharmacy", "Saltbush Childcare", "Tallow Bakery",
    "Umber Architects", "Vesper Wine Bar", "Wattle Street Medical", "Yarrow Retirement Village",
    "Zephyr Cycles", "Birchwood Law", "Cobalt Data Rooms", "Driftwood Motel",
    "Emberly Bookshop", "Foxglove Nursery",
]
STREETS = ["Example St", "Sample Rd", "Placeholder Ave", "Demo Pde", "Test Crt", "Mock Lane"]
SUBURBS = ["Northfield", "Eastvale", "Port Alder", "Westmoor", "Southbrook", "Midhaven"]

JOB_TYPES = [
    ("CCTV camera offline", "CCTV"),
    ("NVR storage check", "CCTV"),
    ("Alarm keypad fault", "Alarm"),
    ("Panel battery replacement", "Alarm"),
    ("Access reader not working", "Access"),
    ("WiFi dropouts in back office", "Network"),
    ("Switch replacement", "Network"),
    ("Annual service visit", "Service"),
    ("New camera install quote", "Quote"),
    ("Intercom audio issue", "AV"),
]
STATUSES = ["New", "Quoted", "Scheduled", "In Progress", "Awaiting Parts", "Awaiting Client", "Completed"]
STATUS_W = [10, 8, 18, 14, 8, 10, 32]


def client_code(i):
    return f"DEMO{i + 1:03d}"


def make_sites():
    sites = []
    for i, name in enumerate(CLIENT_NAMES):
        sites.append({
            "code": client_code(i),
            "name": name,
            "address": f"{random.randint(1, 199)} {random.choice(STREETS)}, {random.choice(SUBURBS)}",
            "monitoring": random.choice(["Provider A", "Provider B", "Provider C", None]),
        })
    return sites


def make_tasks(sites):
    tasks = []
    for n in range(1, 91):
        site = random.choice(sites)
        title, category = random.choice(JOB_TYPES)
        status = random.choices(STATUSES, STATUS_W)[0]
        created = NOW - timedelta(days=random.randint(0, 60), hours=random.randint(0, 8))
        age_since_update = random.choice([0, 0, 1, 1, 2, 3, 5, 8, 12, 20])
        updated = min(NOW, created + timedelta(days=random.randint(0, 30)))
        if status != "Completed":
            updated = NOW - timedelta(days=age_since_update, hours=random.randint(0, 6))
            updated = max(updated, created)
        tasks.append({
            "id": f"T{1000 + n}",
            "title": title,
            "category": category,
            "client_code": site["code"],
            "client": site["name"],
            "status": status,
            "tech": random.choice(TECHS + [None]) if status in ("New", "Quoted") else random.choice(TECHS),
            "created": created.isoformat(timespec="minutes"),
            "updated": updated.isoformat(timespec="minutes"),
        })
    return tasks


EVENT_TYPES = [
    ("No Signals Received from Client", "Delinquency", 3),
    ("Alarm Repeated Loss of Polling", "Delinquency", 3),
    ("Battery Test Failure", "System Trouble", 2),
    ("Sensor Battery Low", "Alarm Events", 2),
    ("Zone Isolate", "Alarm Events", 1),
    ("Panel Serial Connection Issue", "System Trouble", 2),
    ("TICKET FOR DEALER", "Incident", 1),
]


def make_events(sites):
    """30 days of events. A handful of sites get recurring issues so the
    'needs attention' queue has realistic, repeating patterns."""
    problem_sites = random.sample(sites, 7)
    events = []
    for day in range(30):
        date = (NOW - timedelta(days=day)).date()
        for s in problem_sites:
            if random.random() < 0.55:
                et, report, sev = random.choice(EVENT_TYPES)
                events.append({"date": date.isoformat(), "client_code": s["code"],
                               "client": s["name"], "event": et, "report": report, "severity": sev})
        # background noise on other sites
        for s in random.sample(sites, 3):
            et, report, sev = random.choice(EVENT_TYPES)
            events.append({"date": date.isoformat(), "client_code": s["code"],
                           "client": s["name"], "event": et, "report": report, "severity": sev})
    return events


def write_xlsx():
    """Write the same synthetic data as Excel workbooks for the local demos."""
    from collections import defaultdict
    from openpyxl import Workbook

    sites = json.loads((OUT / "sites.json").read_text())
    tasks = json.loads((OUT / "tasks.json").read_text())
    events = json.loads((OUT / "events.json").read_text())

    def sheet(ws, rows, headers):
        ws.append(headers)
        for r in rows:
            ws.append([r.get(h) for h in headers])
        for col in ws.columns:
            ws.column_dimensions[col[0].column_letter].width = min(
                40, max(len(str(c.value or "")) for c in col) + 2)
        ws.freeze_panes = "A2"

    rnd = random.Random(SEED + 8)
    addr = {x["code"]: x["address"] for x in sites}
    for n, t in enumerate(tasks):
        t["number"] = f"J{2400 + n}"
        t["location"] = addr.get(t["client_code"], "")
        if t["tech"] and t["status"] not in ("New", "Quoted") and rnd.random() < 0.28:
            t["tech"] = "Mateo Fernandez"
        upd = datetime.fromisoformat(t["updated"])
        t["scheduled"] = (upd + timedelta(days=rnd.randint(1, 9))).strftime("%Y-%m-%d") if t["status"] in ("Scheduled", "In Progress", "Awaiting Parts") or (t["status"] == "Awaiting Client" and rnd.random() < 0.4) else None
    wb = Workbook()
    ws = wb.active
    ws.title = "Tasks"
    sheet(ws, tasks, ["number", "id", "title", "client", "location", "status", "tech", "created", "updated", "scheduled", "category", "client_code"])
    wb.save(OUT / "demo_tasks.xlsx")

    wb = Workbook()
    wb.remove(wb.active)
    by_report = defaultdict(list)
    for e in events:
        by_report[e["report"]].append(e)
    for report, rows in by_report.items():
        sheet(wb.create_sheet(report[:31]), rows, ["date", "client_code", "client", "event", "severity"])
    ws = wb.create_sheet("Sites")
    sheet(ws, sites, ["code", "name", "address", "monitoring"])
    wb.save(OUT / "demo_monitoring_master.xlsx")
    print("wrote demo_tasks.xlsx, demo_monitoring_master.xlsx")



# ---------------------------------------------------------------- jobs (management dashboard)
JOB_CATEGORIES = [("CCTV install", 4200, 1.0), ("Access control", 6800, 1.4), ("Alarm system", 3100, 0.8),
                  ("Network / WiFi", 2600, 0.7), ("AV & intercom", 5200, 1.1), ("Service contract", 900, 0.3),
                  ("Maintenance call-out", 450, 0.2)]
STAGES = ["Lead", "Quoted", "Won", "In Delivery", "Invoiced", "Lost"]
STAGE_W = [8, 14, 6, 10, 46, 16]


def make_jobs(sites):
    jobs = []
    start = datetime(2026, 6, 1)
    for n in range(1, 181):
        site = random.choice(sites)
        cat, base, spread = random.choice(JOB_CATEGORIES)
        created = start + timedelta(days=random.randint(0, 175))
        stage = random.choices(STAGES, STAGE_W)[0]
        age = (NOW - created).days
        if age < 14 and stage in ("Invoiced", "Lost"):
            stage = random.choice(["Lead", "Quoted", "Won", "In Delivery"])
        if age > 70 and stage in ("Lead", "Quoted") and random.random() < 1.0:
            stage = random.choice(["Invoiced", "Lost"])
        value = round(base * random.uniform(0.5, 1.0 + spread) / 10) * 10
        margin = random.uniform(0.18, 0.46)
        closed = None
        if stage in ("Won", "In Delivery", "Invoiced", "Lost"):
            closed = min(NOW, created + timedelta(days=random.randint(4, 35)))
        jobs.append({
            "id": f"J{2000 + n}", "client_code": site["code"], "client": site["name"],
            "category": cat, "stage": stage, "value_ex_gst": value,
            "cost_ex_gst": round(value * (1 - margin) / 10) * 10,
            "created": created.date().isoformat(),
            "closed": closed.date().isoformat() if closed else None,
        })
    return jobs


# ---------------------------------------------------------------- week schedule (dispatch app)
DISPATCH_TECHS = ["Sam Okafor", "Priya Lindqvist", "Mateo Fernandez"]
WEEK_START = datetime(2026, 11, 23)  # Monday
VISITS = ["Camera realignment", "NVR health check", "Keypad replacement", "Reader install", "WiFi survey",
          "Annual service", "Intercom repair", "Panel battery swap", "Switch install", "Fault finding",
          "Door controller swap", "Site walk for quote"]


VISIT_SKILL = {"Camera realignment": "CCTV", "NVR health check": "CCTV", "Keypad replacement": "Alarm",
               "Reader install": "Access control", "WiFi survey": "Network", "Annual service": "General",
               "Intercom repair": "AV & intercom", "Panel battery swap": "Alarm", "Switch install": "Network",
               "Fault finding": "General", "Door controller swap": "Access control", "Site walk for quote": "General"}
SKILLS = ["CCTV", "Access control", "Alarm", "Network", "AV & intercom"]


def fmt_time(h):
    return f"{int(h):02d}:{int(round((h % 1) * 60)):02d}"


def make_schedule(sites):
    rows, n = [], 0

    def job(client, tech, day, start, hours, prio):
        nonlocal n
        n += 1
        s = random.choice(sites)
        return {"id": f"V{3000 + n}", "client": s["name"], "suburb": s["address"].split(", ")[-1],
                "title": (t := random.choice(VISITS)), "skill": VISIT_SKILL[t], "tech": tech, "day": (WEEK_START + timedelta(days=day)).date().isoformat() if day is not None else None,
                "start": fmt_time(start) if start is not None else None, "hours": hours, "priority": prio}

    for tech in DISPATCH_TECHS:
        for day in range(5):
            cursor = 7.5
            for _ in range(random.choice([2, 3, 3, 4])):
                hours = random.choice([0.5, 1, 1.5, 2, 2.5])
                if cursor + hours > 16.5:
                    break
                rows.append(job(None, tech, day, cursor, hours, random.choice(["Normal", "Normal", "High"])))
                cursor += hours + random.choice([0.0, 0.5, 0.5])
    # deliberately messy so the app has something to flag
    for k in range(5):
        rows.append(job(None, "Sam Okafor", 2, [8, 10, 12, 14, 15][k], 2, "Normal"))   # overload Wednesday
    clash = [r for r in rows if r["tech"] == "Priya Lindqvist" and r["day"] == (WEEK_START + timedelta(days=1)).date().isoformat()][0]
    rows.append({**job(None, "Priya Lindqvist", 1, float(clash["start"][:2]) + 0.25, 1.5, "High")})  # overlap
    for _ in range(8):
        rows.append(job(None, None, None, None, random.choice([1, 1.5, 2, 3]), random.choice(["Normal", "Normal", "High", "Urgent"])))
    return rows


def _write_sheet(wb, title, rows, headers, first=False):
    ws = wb.active if first else wb.create_sheet(title)
    ws.title = title
    ws.append(headers)
    for r in rows:
        ws.append([r.get(h) for h in headers])
    for col in ws.columns:
        ws.column_dimensions[col[0].column_letter].width = min(34, max(len(str(c.value or "")) for c in col) + 2)
    ws.freeze_panes = "A2"


def make_skills():
    rows = []
    for ti, tech in enumerate(DISPATCH_TECHS):
        for si, skill in enumerate(SKILLS):
            rows.append({"tech": tech, "skill": skill, "level": (ti * 2 + si * 3 + random.randint(0, 2)) % 4})
    for si, skill in enumerate(SKILLS):  # make sure every skill is covered by someone
        if not any(r["skill"] == skill and r["level"] >= 2 for r in rows):
            next(r for r in rows if r["skill"] == skill)["level"] = 3
    return rows


SUPPLIERS = ["Alder Distribution", "Bramble Electronics Wholesale", "Cinder Cable Supply", "Dune Security Parts"]
ITEMS = ["8-ch NVR", "4MP dome camera x4", "Cat6 cable box 305m", "12V 7Ah battery x6", "Door reader x2",
         "PoE switch 24-port", "Wireless keypad", "Intercom handset x3", "Mounting brackets x10", "Power supply 12V 5A"]
RETURN_REASONS = ["Faulty on arrival", "Wrong item supplied", "Ordered in error", "Warranty fault", "Damaged in transit"]
DELIVERY_STATUSES = ["Ordered", "Shipped", "Out for delivery", "Delivered"]
RETURN_STATUSES = ["Requested", "Approved", "Sent to supplier", "Credit received", "Rejected"]


def make_deliveries(sites):
    rows = []
    for n in range(1, 41):
        ordered = NOW - timedelta(days=random.randint(0, 24))
        expected = ordered + timedelta(days=random.randint(2, 9))
        status = random.choices(DELIVERY_STATUSES, [14, 26, 10, 50])[0]
        if expected < NOW - timedelta(days=1) and status in ("Ordered", "Shipped") and random.random() < 0.4:
            status = "Delivered"
        rows.append({"id": f"D{4000 + n}", "supplier": random.choice(SUPPLIERS), "item": random.choice(ITEMS),
                     "job_ref": f"J{2000 + random.randint(1, 180)}", "client": random.choice(sites)["name"],
                     "ordered": ordered.date().isoformat(), "expected": expected.date().isoformat(),
                     "status": status, "tracking": f"KB{random.randint(10**8, 10**9 - 1)}"})
    return rows


def make_returns(sites):
    rows = []
    for n in range(1, 19):
        opened = NOW - timedelta(days=random.randint(1, 50))
        status = random.choices(RETURN_STATUSES, [16, 18, 26, 34, 6])[0]
        updated = min(NOW, opened + timedelta(days=random.randint(0, 25)))
        rows.append({"id": f"R{5000 + n}", "item": random.choice(ITEMS), "client": random.choice(sites)["name"],
                     "supplier": random.choice(SUPPLIERS), "reason": random.choice(RETURN_REASONS),
                     "status": status, "opened": opened.date().isoformat(), "updated": updated.date().isoformat(),
                     "value": random.choice([85, 140, 210, 320, 480, 640, 990])})
    return rows


PO_SUPPLIERS = SUPPLIERS + ["Ember Audio Visual", "Fathom Network Supply"]
PO_CATALOGUE = [("HN-808", "8-channel NVR 2TB"), ("HD-4MP", "4MP dome camera"), ("CB-6305", "Cat6 cable box 305m"), ("PB-7A", "12V 7Ah battery"),
                ("RD-20", "Door reader"), ("SW-24P", "PoE switch 24-port"), ("KP-W1", "Wireless keypad"), ("IC-H3", "Intercom handset"),
                ("MB-10", "Mounting brackets (pack of 10)"), ("PS-125", "Power supply 12V 5A"), ("AP-AC6", "WiFi access point"), ("SP-C4", "Ceiling speaker pair")]
PM_NAMES = ["Dana Whitfield", "Marcus Hale", "Imogen Reyes"]
RET_ITEMS = ["Halden HN-808 8-channel NVR", "Ostrava HD-4MP dome camera", "Lumen KP-W1 wireless keypad", "Corvid SW-24P PoE switch", "Brightwater AP-AC6 access point",
             "Tern RD-20 door reader", "Pennant IC-H3 intercom handset", "Marlin PS-125 power supply", "Tern PB-7A 12V battery x4", "Halden HN-416 4-channel NVR"]
RET_CONDITIONS = ["Brand new - unopened, original", "Brand new - opened with original box, all accessories", "Brand new - unit only and/or non-original box, no accessories",
                  "Refurbished sellable (max value) - Demo stock / Good condition", "Refurbished sellable (discount allowed) - Working, cosmetic marks",
                  "Refurbished unsellable - Working, usable, testing/last resort replacement only"]
RET_ACTIONS = ["None - Customer's property", "Data wipe / Reset & return to stock", "Return to stock as new", "To be tested", "Tested & return to client",
               "Arrange RMA / return to supplier for credit/replacement", "Send to supplier/repairer for repair", "Keep for parts", "Dispose / e-waste"]


def make_pos(sites):
    r = random.Random(SEED + 9)
    rows, num = [], 7600
    for n in range(46):
        num += r.randint(1, 4)
        ordered = NOW - timedelta(days=r.randint(0, 44))
        state = r.choices(["waiting", "received", "invoiced", "pending"], [52, 28, 8, 12])[0]
        status = {"waiting": "In progress", "received": "Processed", "invoiced": "Processed", "pending": r.choice(["Pending approval", "Approved"])}[state]
        received = (ordered + timedelta(days=r.randint(2, 9))) if state == "received" else None
        invoiced = (ordered + timedelta(days=r.randint(3, 11))) if state in ("received", "invoiced") else None
        lines = r.sample(PO_CATALOGUE, r.choice([1, 1, 2, 3, 4]))
        items = [{"qty": r.choice([1, 1, 2, 4, 6]), "part": c[0], "item": c[1]} for c in lines]
        stock = r.random() < 0.2
        site = r.choice(sites)
        job = None if stock else {"jn": str(2000 + r.randint(1, 180)), "where": site["address"], "client": site["name"], "pm": r.choice(PM_NAMES)}
        rows.append({"number": str(num), "supplier": r.choice(PO_SUPPLIERS), "status": status, "date": ordered.date().isoformat(),
                     "received": received.date().isoformat() if received else "", "invoiced": invoiced.date().isoformat() if invoiced else "",
                     "items": json.dumps(items), "job": json.dumps(job) if job else "", "part": ""})
    for k in (6, 17, 29):                      # three orders split in two: part 1 received, part 2 still waiting
        a = rows[k]; b = dict(a)
        a.update(status="Processed", received=(datetime.fromisoformat(a["date"]) + timedelta(days=4)).date().isoformat(), part="1/2")
        b.update(status="In progress", received="", invoiced="", part="2/2")
        rows.append(b)
    return rows


def make_returned(sites):
    r = random.Random(SEED + 10)
    rows = []
    for n in range(14):
        site = r.choice(sites)
        item = r.choice(RET_ITEMS)
        action = r.choice(RET_ACTIONS)
        faulty = action in (RET_ACTIONS[5], RET_ACTIONS[6], RET_ACTIONS[7], RET_ACTIONS[8])
        working = "Faulty" if faulty and r.random() < .8 else r.choice(["Working - new", "Working - Tested", "Unknown", "Faulty - intermittent / suspected fault"])
        d = NOW - timedelta(days=r.randint(0, 40))
        rows.append({"id": 101 + n, "date": d.date().isoformat(), "item": item, "qty": 1, "jn": str(2000 + r.randint(1, 180)), "client": site["name"],
                     "addr": site["address"], "by": r.choice(DISPATCH_TECHS), "condition": r.choice(RET_CONDITIONS), "status": action,
                     "note": r.choice(["", "", "Login admin / see job notes", "Keep original box", "Customer wants it back by Friday", "IP 192.0.2.40 on site"]),
                     "working": working, "tested": (d + timedelta(days=2)).date().isoformat() if working == "Working - Tested" else ""})
    return rows


def write_more_xlsx():
    from openpyxl import Workbook
    sites = make_sites_cached()
    jobs = make_jobs(sites)
    sched = make_schedule(sites)
    wb = Workbook()
    _write_sheet(wb, "Jobs", jobs, ["id", "client_code", "client", "category", "stage", "value_ex_gst", "cost_ex_gst", "created", "closed"], first=True)
    wb.save(OUT / "demo_jobs.xlsx")

    for r in sched:  # one technician has a rota rule: Mon-Thu only, nothing before 08:00 (keeps the demo consistent)
        if r["tech"] == "Mateo Fernandez" and r["day"]:
            if r["day"] == (WEEK_START + timedelta(days=4)).date().isoformat():
                r["tech"] = r["day"] = r["start"] = None
            elif r["start"] and r["start"] < "08:00":
                hh, mm = map(int, r["start"].split(":")); r["start"] = fmt_time(hh + mm / 60 + 0.5)
    wb = Workbook()
    _write_sheet(wb, "Schedule", sched, ["id", "client", "suburb", "title", "skill", "tech", "day", "start", "hours", "priority"], first=True)
    _write_sheet(wb, "Skills", make_skills(), ["tech", "skill", "level"])
    _write_sheet(wb, "Clients", [{"client": x["name"], "suburb": x["address"].split(", ")[-1]} for x in sites], ["client", "suburb"])
    wb.save(OUT / "demo_schedule.xlsx")

    wb = Workbook()
    _write_sheet(wb, "PurchaseOrders", make_pos(sites), ["number", "supplier", "status", "date", "received", "invoiced", "items", "job", "part"], first=True)
    _write_sheet(wb, "ReturnedStock", make_returned(sites), ["id", "date", "item", "qty", "jn", "client", "addr", "by", "condition", "status", "note", "working", "tested"])
    _write_sheet(wb, "Jobs", [{"jn": str(2000 + i), "client": x["name"], "addr": x["address"]} for i, x in enumerate((sites * 7)[:180], 1)], ["jn", "client", "addr"])
    wb.save(OUT / "demo_parcels.xlsx")
    clients = make_campaign_clients(sites)
    wb = Workbook()
    _write_sheet(wb, "Clients", clients, ["code", "client", "first_name", "type", "suburb", "system", "job", "last_job", "jobs", "email", "outstanding_debt", "property_sold", "system_removed", "opted_out"], first=True)
    _write_sheet(wb, "Outreach", make_campaign_outreach(clients), ["campaign_id", "campaign", "sent", "code", "opened", "clicked", "outcome"])
    wb.save(OUT / "demo_campaigns.xlsx")
    print("wrote demo_jobs.xlsx, demo_schedule.xlsx (+Skills, Clients), demo_parcels.xlsx, demo_campaigns.xlsx")


# ---- campaign desk: annual health check re-engagement --------------------
FIRST_NAMES = ["Alex", "Jordan", "Sam", "Casey", "Morgan", "Riley", "Taylor", "Jamie", "Robin", "Drew", "Kai", "Quinn"]
SYSTEM_JOBS = {
    "CCTV system": ["installed your CCTV system", "upgraded your CCTV system with the additional cameras", "attended to your cameras"],
    "alarm system": ["installed your alarm system", "serviced your alarm and replaced the batteries", "upgraded your alarm panel"],
    "intercom": ["installed your new intercom", "replaced your old intercom"],
    "Wi-Fi network": ["set up your Wi-Fi network", "upgraded your Wi-Fi coverage"],
    "access control": ["supplied your programmed access fobs", "installed your door access system"],
    "TV and sound system": ["installed your TVs and sound system", "mounted your TV and soundbar"],
    "lighting control": ["programmed your lighting control", "replaced and programmed your dimmers"],
}
CAMPAIGN_HISTORY = [("C1", "Annual health check: wave 1", datetime(2026, 8, 17)), ("C2", "Annual health check: wave 2", datetime(2026, 10, 12))]


def make_campaign_clients(sites):
    rnd = random.Random(SEED + 6)
    suburbs = SUBURBS
    rows = []
    for i in range(90):
        base = sites[i % len(sites)]
        if i < len(sites):
            name = base["name"]
        else:
            name = f"{rnd.choice(['North', 'South', 'Bay', 'Hill', 'River', 'Park'])}side {rnd.choice(['Dental', 'Cafe', 'Storage', 'Clinic', 'Offices', 'Motors'])}"
        residential = rnd.random() < 0.4
        first = rnd.choice(FIRST_NAMES)
        if residential:
            name = f"{first} {rnd.choice(['Ng', 'Walsh', 'Moretti', 'Park', 'Hale', 'Okoye', 'Brandt'])} (home)"
        system = rnd.choice(list(SYSTEM_JOBS))
        last = NOW - timedelta(days=rnd.randint(30, 1500))
        rows.append({
            "code": f"CL{i + 1:03d}", "client": name, "first_name": first, "type": "Residential" if residential else "Commercial",
            "suburb": rnd.choice(suburbs), "system": system, "job": rnd.choice(SYSTEM_JOBS[system]),
            "last_job": last.strftime("%Y-%m-%d"), "jobs": rnd.choices([1, 2, 3, 4, 5], [45, 25, 15, 10, 5])[0],
            "email": None if rnd.random() < 0.05 else f"{first.lower()}{i + 1}@example.test",
            "outstanding_debt": "Yes" if rnd.random() < 0.05 else "No", "property_sold": "Yes" if rnd.random() < 0.05 else "No",
            "system_removed": "Yes" if rnd.random() < 0.04 else "No", "opted_out": "Yes" if rnd.random() < 0.04 else "No"})
    return rows


def make_campaign_outreach(clients):
    rnd = random.Random(SEED + 7)
    rows = []
    eligible = [c for c in clients if c["email"] and c["opted_out"] == "No"]
    for cid, cname, sent in CAMPAIGN_HISTORY:
        for c in rnd.sample(eligible, 28):
            opened = rnd.random() < 0.58
            clicked = opened and rnd.random() < 0.35
            booked = clicked and rnd.random() < 0.5
            rows.append({"campaign_id": cid, "campaign": cname, "sent": sent.strftime("%Y-%m-%d"), "code": c["code"],
                         "opened": "Yes" if opened else "No", "clicked": "Yes" if clicked else "No", "outcome": "Booked" if booked else ""})
    return rows


# ---- billing desk: quarterly / yearly subscription billing ---------------
BILLING_PLANS = {  # name: (quarterly price inc GST or None, yearly price inc GST). All invented.
    "Alarm monitoring": (84.70, 308.00),
    "Mobile alerts Basic": (13.20, 48.40),
    "Mobile alerts Plus": (22.00, 79.20),
    "Mobile alerts Premium": (33.00, 118.80),
    "Mobile alerts Enterprise": (57.20, 209.00),
    "CCTV data plan": (44.00, 160.60),
    "Cloud network access": (None, 66.00),
    "Annual service agreement": (None, 297.00),
    "Remote access (dynamic DNS)": (None, 38.50),
    "Door access app": (None, 121.00),
}
BILLING_QUARTERLY = ["Alarm monitoring", "Mobile alerts Basic", "Mobile alerts Plus", "Mobile alerts Premium", "Mobile alerts Enterprise", "CCTV data plan"]
BILLING_QWEIGHT = [30, 20, 15, 10, 5, 20]
BILLING_REASONS = ["Card expired", "Insufficient funds", "Card declined by bank", "Card details out of date"]


def make_billing_clients():
    rnd = random.Random(SEED + 8)
    ref = datetime(2026, 11, 26)
    names = list(CLIENT_NAMES)
    seen = set(names)
    while len(names) < 70:
        n = f"{rnd.choice(['Alder', 'Briar', 'Cedar', 'Dune', 'Elm', 'Fjord', 'Grove', 'Heath', 'Isle', 'Jetty'])} {rnd.choice(['Dental', 'Cafe', 'Storage', 'Clinic', 'Offices', 'Motors', 'Hardware', 'Studio', 'Pharmacy', 'Gym'])}"
        if n not in seen:
            seen.add(n)
            names.append(n)
    rnd.shuffle(names)
    statuses = ["Active"] * 51 + ["Awaiting card"] * 4 + ["Payment failed"] * 6 + ["Needs attention"] * 4 + ["Overdue"] * 3 + ["Paused"] * 2
    rnd.shuffle(statuses)
    rows = []
    for i, (name, status) in enumerate(zip(names, statuses), 1):
        first = rnd.choice(FIRST_NAMES)
        freq = "Quarterly" if rnd.random() < 0.66 else "Yearly"
        if freq == "Quarterly":
            plan = rnd.choices(BILLING_QUARTERLY, BILLING_QWEIGHT)[0]
            amount = BILLING_PLANS[plan][0]
        else:
            plan = rnd.choice(list(BILLING_PLANS))
            amount = BILLING_PLANS[plan][1]
        cycle = 91 if freq == "Quarterly" else 365
        attempts = 0
        reason = None
        link_sent = None
        if status == "Active":
            due = ref + timedelta(days=rnd.randint(1, cycle))
        elif status == "Payment failed":
            due = ref - timedelta(days=rnd.randint(1, 4)); attempts = rnd.randint(1, 2); reason = rnd.choice(BILLING_REASONS)
        elif status == "Needs attention":
            due = ref - timedelta(days=rnd.randint(5, 12)); attempts = 3; reason = rnd.choice(BILLING_REASONS)
        elif status == "Overdue":
            due = ref - timedelta(days=rnd.randint(15, 40)); attempts = 4; reason = rnd.choice(BILLING_REASONS)
        elif status == "Paused":
            due = ref + timedelta(days=rnd.randint(10, cycle))
        else:  # Awaiting card: link sent, first charge not yet taken
            due = ref + timedelta(days=rnd.randint(3, 30)); link_sent = ref - timedelta(days=rnd.randint(1, 12))
        last = None if status == "Awaiting card" else (ref - timedelta(days=rnd.randint(100, 300)) if status == "Paused" else due - timedelta(days=cycle))
        if status == "Active" and rnd.random() < 0.1:
            expiry = due - timedelta(days=rnd.randint(5, 40))
        elif reason == "Card expired":
            expiry = due - timedelta(days=rnd.randint(10, 60))
        else:
            expiry = ref + timedelta(days=rnd.randint(150, 900))
        if status == "Awaiting card":
            stage = "Link sent"
        elif status == "Active" and last and (ref - last).days <= 5:
            stage = rnd.choice(["Subscription active", "Payment recorded"])
        else:
            stage = "Confirmation sent"
        rows.append({
            "code": f"BL{i:03d}", "client": name, "first_name": first, "email": f"{first.lower()}{i}@example.test",
            "plan": plan, "frequency": freq, "amount_inc_gst": amount, "status": status, "setup_stage": stage,
            "due_date": due.strftime("%Y-%m-%d"), "last_payment": last.strftime("%Y-%m-%d") if last else None,
            "stripe_attempts": attempts, "failure_reason": reason, "card_expiry": expiry.strftime("%Y-%m-%d"),
            "link_sent": link_sent.strftime("%Y-%m-%d") if link_sent else None})
    return rows


def write_billing_xlsx():
    from openpyxl import Workbook
    rows = make_billing_clients()
    results = [
        {"key": "migrated", "label": "Clients migrated", "value": "70", "note": "Counted from the sample data"},
        {"key": "hours", "label": "Hours saved per month", "value": "[HOURS SAVED PER MONTH]", "note": "Fill in your own figure"},
        {"key": "errors", "label": "Errors reduced", "value": "[ERRORS REDUCED]", "note": "Fill in your own figure"},
        {"key": "days_before", "label": "Days to get paid, before", "value": "[DAYS BEFORE]", "note": "Fill in your own figure"},
        {"key": "days_after", "label": "Days to get paid, after", "value": "[DAYS AFTER]", "note": "Fill in your own figure"},
        {"key": "recovered", "label": "Failed payments Stripe recovered on its own", "value": "[% RECOVERED BY STRIPE]", "note": "Optional. Fill in or leave as is"},
    ]
    wb = Workbook()
    _write_sheet(wb, "Clients", rows, ["code", "client", "first_name", "email", "plan", "frequency", "amount_inc_gst", "status", "setup_stage", "due_date", "last_payment", "stripe_attempts", "failure_reason", "card_expiry", "link_sent"], first=True)
    _write_sheet(wb, "Results", results, ["key", "label", "value", "note"])
    (OUT / "demo_billing.xlsx").unlink(missing_ok=True)
    wb.save(OUT / "demo_billing.xlsx")
    print("wrote demo_billing.xlsx")


_SITES = None


def make_sites_cached():
    return json.loads((OUT / "sites.json").read_text())


def main():
    sites = make_sites()
    tasks = make_tasks(sites)
    events = make_events(sites)
    for name, data in (("sites", sites), ("tasks", tasks), ("events", events)):
        (OUT / f"{name}.json").write_text(json.dumps(data, indent=1))
    print(f"sites={len(sites)} tasks={len(tasks)} events={len(events)}")
    write_xlsx()
    write_more_xlsx()
    write_billing_xlsx()


if __name__ == "__main__":
    main()
