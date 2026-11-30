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

    wb = Workbook()
    ws = wb.active
    ws.title = "Tasks"
    sheet(ws, tasks, ["id", "title", "category", "client_code", "client", "status", "tech", "created", "updated"])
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


def write_more_xlsx():
    from openpyxl import Workbook
    sites = make_sites_cached()
    jobs = make_jobs(sites)
    sched = make_schedule(sites)
    wb = Workbook()
    _write_sheet(wb, "Jobs", jobs, ["id", "client_code", "client", "category", "stage", "value_ex_gst", "cost_ex_gst", "created", "closed"], first=True)
    wb.save(OUT / "demo_jobs.xlsx")

    wb = Workbook()
    _write_sheet(wb, "Schedule", sched, ["id", "client", "suburb", "title", "skill", "tech", "day", "start", "hours", "priority"], first=True)
    _write_sheet(wb, "Skills", make_skills(), ["tech", "skill", "level"])
    _write_sheet(wb, "Clients", [{"client": x["name"], "suburb": x["address"].split(", ")[-1]} for x in sites], ["client", "suburb"])
    wb.save(OUT / "demo_schedule.xlsx")

    wb = Workbook()
    _write_sheet(wb, "Deliveries", make_deliveries(sites), ["id", "supplier", "item", "job_ref", "client", "ordered", "expected", "status", "tracking"], first=True)
    _write_sheet(wb, "Returns", make_returns(sites), ["id", "item", "client", "supplier", "reason", "status", "opened", "updated", "value"])
    wb.save(OUT / "demo_parcels.xlsx")
    clients = make_campaign_clients(sites)
    wb = Workbook()
    _write_sheet(wb, "Clients", clients, ["code", "business", "first_name", "type", "product", "price_inc_gst", "billing", "renewal", "last_service", "email", "opted_out"], first=True)
    _write_sheet(wb, "Templates", CAMPAIGN_TEMPLATES, ["id", "name", "subject", "body"])
    _write_sheet(wb, "Outreach", make_campaign_outreach(clients), ["campaign_id", "campaign", "template", "sent", "code", "opened", "clicked", "outcome"])
    wb.save(OUT / "demo_campaigns.xlsx")
    print("wrote demo_jobs.xlsx, demo_schedule.xlsx (+Skills, Clients), demo_parcels.xlsx, demo_campaigns.xlsx")


# ---- campaign desk -------------------------------------------------------
CAMPAIGN_PRODUCTS = [("Security Monitoring Subscription", 396.0), ("Push Notifications Subscription", 118.8),
                     ("Cloud Access Subscription", 79.2), ("Annual Service Agreement", 330.0), ("Dynamic DNS Subscription", 39.6)]
FIRST_NAMES = ["Alex", "Jordan", "Sam", "Casey", "Morgan", "Riley", "Taylor", "Jamie", "Robin", "Drew", "Kai", "Quinn"]
CAMPAIGN_TEMPLATES = [
    {"id": "T1", "name": "Switch to quarterly card payments", "subject": "Your {product} is moving to easy quarterly payments",
     "body": "Hi {first_name},\n\nWe are making {product} simpler for {business}. Instead of one invoice each year, you can now pay "
             "{quarterly} per quarter by card, with nothing to chase.\n\nSet it up in two minutes here: {link}\n\n"
             "Your next renewal date is {renewal}. If you would rather keep things as they are, just reply and we will leave it alone.\n\n"
             "Kind regards,\nThe Kestrel Bay Systems service team"},
    {"id": "T2", "name": "Renewal reminder", "subject": "{product} for {business} renews on {renewal}",
     "body": "Hi {first_name},\n\nA quick heads-up that {product} for {business} renews on {renewal} ({amount} including GST).\n\n"
             "You can confirm and pay online here: {link}\n\nIf anything has changed at your site, reply to this email and we will update the plan.\n\n"
             "Kind regards,\nThe Kestrel Bay Systems service team"},
    {"id": "T3", "name": "Service check offer", "subject": "Time for a system check at {business}?",
     "body": "Hi {first_name},\n\nIt has been a while since we last visited {business}. A short check now can catch small problems "
             "(failing batteries, drifting cameras, weak WiFi) before they cause an outage.\n\nReply to this email or book a visit here: {link}\n\n"
             "Kind regards,\nThe Kestrel Bay Systems service team"},
]
CAMPAIGN_HISTORY = [("C1", "Quarterly switch: wave 1", "T1", datetime(2026, 9, 14)), ("C2", "Renewal reminders: October", "T2", datetime(2026, 10, 5)),
                    ("C3", "Autumn service checks", "T3", datetime(2026, 10, 26))]


def make_campaign_clients(sites):
    rnd = random.Random(SEED + 6)
    rows = []
    for i in range(60):
        base = sites[i % len(sites)]
        name = base["name"] if i < len(sites) else f"{rnd.choice(['North', 'South', 'Bay', 'Hill', 'River', 'Park'])}side {rnd.choice(['Dental', 'Cafe', 'Storage', 'Clinic', 'Offices', 'Motors'])}"
        prod, price = rnd.choice(CAMPAIGN_PRODUCTS)
        first = rnd.choice(FIRST_NAMES)
        rows.append({
            "code": f"CL{i + 1:03d}", "business": name, "first_name": first,
            "type": rnd.choices(["Commercial", "Residential"], [65, 35])[0], "product": prod,
            "price_inc_gst": price, "billing": rnd.choices(["Yearly", "Quarterly"], [70, 30])[0],
            "renewal": (NOW + timedelta(days=rnd.randint(-10, 200))).strftime("%Y-%m-%d"),
            "last_service": (NOW - timedelta(days=rnd.randint(20, 700))).strftime("%Y-%m-%d"),
            "email": None if rnd.random() < 0.07 else f"{first.lower()}{i + 1}@example.test",
            "opted_out": "Yes" if rnd.random() < 0.06 else "No"})
    return rows


def make_campaign_outreach(clients):
    rnd = random.Random(SEED + 7)
    rows = []
    for cid, cname, tid, sent in CAMPAIGN_HISTORY:
        for c in rnd.sample(clients, rnd.randint(18, 26)):
            if c["opted_out"] == "Yes" or not c["email"]:
                continue
            opened = rnd.random() < 0.62
            clicked = opened and rnd.random() < 0.45
            paid = clicked and rnd.random() < (0.55 if tid != "T3" else 0.3)
            rows.append({"campaign_id": cid, "campaign": cname, "template": tid, "sent": sent.strftime("%Y-%m-%d"), "code": c["code"],
                         "opened": "Yes" if opened else "No", "clicked": "Yes" if clicked else "No",
                         "outcome": ("Paid" if paid and tid != "T3" else "Booked" if paid else "") })
    return rows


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


if __name__ == "__main__":
    main()
