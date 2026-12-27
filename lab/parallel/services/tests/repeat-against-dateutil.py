#!/usr/bin/env python3
"""repeat-against-dateutil.py CHECK_STORE [N]: N random repeating rules (2,000), counted out by svc_repeat and by python-dateutil. Needs python-dateutil.
Not asked: BYSETPOS in a weekly rule, where dateutil takes the first week from its first day on instead of whole (RFC 5545: the set is the one of the whole interval)."""
import random, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timedelta
from dateutil.rrule import rrulestr


def by_dateutil(case):
    r, s, a, b = case
    try: return [x.strftime("%Y%m%d") for x in rrulestr(r, dtstart=s).between(a - timedelta(seconds=1), b - timedelta(seconds=1))]
    except IndexError: return None   # a mistake of dateutil's: the 53rd Monday of a year without one


random.seed(5); n = int(sys.argv[2]) if len(sys.argv) > 2 else 2000; D = "MO TU WE TH FR SA SU".split(); cases = []; pick = lambda pool, k: ",".join(map(str, random.sample(list(pool), random.randint(1, k))))
for _ in range(n):
    f = random.choice(["DAILY", "WEEKLY", "MONTHLY", "YEARLY"]); r = [f"FREQ={f}"]; start = datetime(2020, 1, 1) + timedelta(days=random.randrange(2500))
    if random.random() < .5: r.append(f"INTERVAL={random.randint(1, 5)}")
    if random.random() < .3: r.append("BYMONTH=" + pick(range(1, 13), 4))
    if random.random() < .45:
        numbered = f in ("MONTHLY", "YEARLY") and random.random() < .6; r.append("BYDAY=" + ",".join((str(random.choice([1, 2, 3, 4, 5, -1, -2, -5] + ([20, -30] if f == "YEARLY" else []))) if numbered else "") + d for d in random.sample(D, random.randint(1, 3))))
    if f != "WEEKLY" and random.random() < .25: r.append("BYMONTHDAY=" + pick([*range(1, 32), -1, -2, -15, -31], 4))
    if f == "YEARLY" and random.random() < .15: r.append("BYYEARDAY=" + pick([1, 60, 100, 200, 366, -1, -306, -366], 3))
    if f == "YEARLY" and random.random() < .15: r.append("BYWEEKNO=" + pick([*range(1, 54)], 4))
    if f != "WEEKLY" and any(x.startswith("BYDAY") for x in r) and random.random() < .25: r.append("BYSETPOS=" + pick([1, 2, 3, -1, -2], 2))
    if random.random() < .3: r.append("WKST=" + random.choice(D))
    x = random.random()
    if x < .3: r.append(f"COUNT={random.randint(1, 30)}")
    elif x < .5: r.append("UNTIL=" + (start + timedelta(days=random.randrange(2000))).strftime("%Y%m%d"))
    a = start + timedelta(days=random.randrange(-300, 3000)); b = a + timedelta(days=random.randrange(1, 1500)); cases.append((";".join(r), start, a, b))
got = subprocess.run([sys.argv[1], "repeat"], input="".join(f"{r}|{s:%Y%m%d}|{a:%Y%m%d}|{b:%Y%m%d}\n" for r, s, a, b in cases), text=True, stdout=subprocess.PIPE, check=True).stdout.split("\n"); bad = days = skipped = 0
with ProcessPoolExecutor() as pool: right = list(pool.map(by_dateutil, cases, chunksize=20))
for (r, s, a, b), line, want in zip(cases, got, right):
    if want is None: skipped += 1; continue
    days += len(want)
    if want != line.split():
        bad += 1
        if bad <= 5: print(r, f"{s:%Y%m%d} {a:%Y%m%d} {b:%Y%m%d}", "\n  want", want[:8], "\n  got ", line.split()[:8])
print(f"{n} rules, {days} days, {bad} rules differ, {skipped} that dateutil fails at"); sys.exit(bad > 0)
