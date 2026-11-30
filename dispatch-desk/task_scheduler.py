"""Task Scheduler (demo build): the slot-finding script behind Dispatch Desk.

Reads the schedule workbook and answers the question a coordinator has on the
phone: "I have a new job in <suburb>, which technician and slot should I use?"

For every technician and open day it looks at the gaps between existing jobs,
takes off the travel time (never less than a 30 minute buffer) from the previous job and to the next one (suburb
travel matrix), and labels what is left Likely / Tight / No fit. Slots are
ranked by fit, same-suburb neighbours, skill level and travel. It also prints a
utilisation, risk-alert and suburb-coverage report.

    python task_scheduler.py --suburb Northfield --hours 2 --skill CCTV
    python task_scheduler.py --report

Read-only: nothing is written back anywhere. The web page runs the same logic in the browser.
"""
import argparse
import math
from collections import defaultdict
from datetime import date

from app import build


def hm(t):
    h, m = map(int, t.split(":"))
    return h + m / 60


def fmt(x):
    return f"{int(x):02d}:{int(round((x % 1) * 60)):02d}"


def travel(S, a, b):
    return S["travel"][a][b]


def tech_hours(S, tech, day):
    """(earliest start, usable?) for a technician on a day, from the rota rules."""
    rule = S["rules"].get(tech)
    wd = date.fromisoformat(day).weekday()
    if rule and wd not in rule["days"]:
        return None
    return max(S["cfg"]["day_start"], rule["earliest"] if rule else 0)


def day_jobs(S, tech, day):
    return sorted((j for j in S["jobs"] if j["tech"] == tech and j["day"] == day), key=lambda j: hm(j["start"]))


def find_slots(S, suburb, hours, skill="General", day=None, tech=None, limit=8):
    out = []
    days = [day] if day else [d for d in S["days"] if d >= S["today"]]
    for t in S["techs"]:
        if tech and t != tech:
            continue
        level = 2 if skill == "General" else S["skills"][t].get(skill, 0)
        if level == 0:
            continue
        for di, d in enumerate(days):
            earliest = tech_hours(S, t, d)
            if earliest is None:
                continue
            best, prev_end, prev = None, earliest, None
            gaps = []
            for j in day_jobs(S, t, d):
                gaps.append((prev, j, prev_end, hm(j["start"])))
                prev_end, prev = max(prev_end, hm(j["start"]) + j["hours"]), j
            gaps.append((prev, None, prev_end, S["cfg"]["day_end"]))
            nearby = sum(1 for j in day_jobs(S, t, d) if j["suburb"] == suburb)
            for before, after, g0, g1 in gaps:
                t_in = max(travel(S, before["suburb"], suburb), S["cfg"]["buffer_min"]) / 60 if before else S["cfg"]["depot_min"] / 60
                t_out = max(travel(S, suburb, after["suburb"]), S["cfg"]["buffer_min"]) / 60 if after else 0
                start = math.ceil((g0 + t_in) * 4) / 4          # round up to the next quarter hour
                usable = (g1 - t_out) - start
                if usable < hours:
                    continue
                fit = "Likely" if usable >= hours + 0.5 else "Tight"
                score = (200 if fit == "Likely" else 100) + (50 if before and before["suburb"] == suburb else 0) \
                    + (50 if after and after["suburb"] == suburb else 0) + nearby * 5 + level * 10 - t_in * 60 - di * 2
                cand = {"tech": t, "day": d, "start": start, "end": start + hours, "fit": fit, "score": round(score, 1),
                        "from": before["suburb"] if before else "depot", "mins": round(t_in * 60), "level": level}
                if not best or cand["score"] > best["score"]:
                    best = cand
            if best:
                out.append(best)
    return sorted(out, key=lambda c: -c["score"])[:limit]


def report(S):
    """Utilisation per technician, risk alerts and suburb coverage for the week."""
    limit = S["cfg"]["day_limit"]
    util, alerts = [], []
    for t in S["techs"]:
        booked = capacity = 0
        for d in S["days"]:
            if tech_hours(S, t, d) is None:
                continue
            capacity += limit
            js = day_jobs(S, t, d)
            hrs = sum(j["hours"] for j in js)
            booked += hrs
            if hrs > limit:
                alerts.append(f"{t} {d}: over capacity ({hrs}h booked)")
            if len({j["suburb"] for j in js}) >= 4:
                alerts.append(f"{t} {d}: too many suburbs ({len({j['suburb'] for j in js})})")
            for a, b in zip(js, js[1:]):
                gap = hm(b["start"]) - hm(a["start"]) - a["hours"]
                if gap >= 2.5:
                    alerts.append(f"{t} {d}: {gap:.1f}h idle gap")
        pct = round(100 * booked / capacity) if capacity else 0
        if pct < 50:
            alerts.append(f"{t}: low utilisation ({pct}%)")
        util.append((t, booked, max(0, capacity - booked), pct))
    cover = defaultdict(lambda: [0, set()])
    for j in S["jobs"]:
        if j["tech"]:
            cover[j["suburb"]][0] += 1
            cover[j["suburb"]][1].add(j["tech"])
    return util, alerts, {k: (v[0], len(v[1]), "Thin" if len(v[1]) <= 1 else "OK" if len(v[1]) == 2 else "Strong") for k, v in cover.items()}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--suburb", default="Northfield")
    ap.add_argument("--hours", type=float, default=1.0)
    ap.add_argument("--skill", default="General")
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args()
    S = build()
    if a.report:
        u, alerts, cov = report(S)
        print("Utilisation (booked h / idle h / %)")
        for t, b, i, p in u:
            print(f"  {t:18} {b:5.1f}  {i:5.1f}  {p:3d}%")
        print("Risk alerts"); [print("  ", x) for x in alerts or ["none"]]
        print("Suburb coverage (jobs / techs / rating)")
        for k, (n, t, r) in sorted(cov.items()):
            print(f"  {k:12} {n:3} {t:2}  {r}")
    else:
        print(f"Best slots for {a.hours}h {a.skill} in {a.suburb}:")
        for c in find_slots(S, a.suburb, a.hours, a.skill):
            print(f"  {c['tech']:18} {c['day']} {fmt(c['start'])}-{fmt(c['end'])}  {c['fit']:6}  {c['mins']:2} min from {c['from']:10}  score {c['score']}")
