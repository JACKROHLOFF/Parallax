#!/usr/bin/env python3
"""replays.py RUN [count|more]: how far does the player (../../player, light test) agree with a real Darling that ran the same apps? RUN is a folder of farm/results unpacked, with functions.tsv (farm/functions.py's verdict for each function of each app).
The recording marks which function the explorer was trying ("P" lines); so each function has, on one side, what the real run said (same as macOS, or not), on the other what the player found among the messages and callbacks between its marks: all as on macOS, or something wrong or missing.
Left out: what macOS itself did nothing at ("quiet"), and what the real run never came to ("behind another", "not reached"). Says nothing of single functions of the far part; sealed apps and the lists of farm/reference/BLIND aren't opened. DEV: the lab folder whose player is judged."""
import collections, json, lzma, os, random, re, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
DEV = Path(os.environ.get("DEV", Path(__file__).resolve().parents[3])); sys.path.insert(0, str(DEV / "parallel/player")); run = Path(sys.argv[1]); import play
SKIP = {"quiet on macOS", "behind another", "not reached"}; tidy = lambda s: re.sub(r"\s+", " ", s).strip(); real = collections.defaultdict(dict)
for l in open(run / "functions.tsv", errors="replace"):
    a = l.rstrip("\n").split("\t")
    if len(a) > 2: real[a[0]][tidy(a[1])] = a[2]
files = {a: f for a, f in play.recordings().items() if a in real and play.part(a) != "sealed" and play.numbered(f)}
if "count" not in sys.argv[2:]:
    play.build()
    def go(j):
        if "more" in sys.argv[2:] and (play.HOME / f"{j[0]}.json").exists(): return
        try: play.one(*j)
        except Exception as e: print(f"{j[0]}: the player itself failed: {type(e).__name__} {e}"[:200], flush=True)
    with ThreadPoolExecutor(int(os.environ.get("JOBS", 4))) as pool: list(pool.map(go, files.items()))


def spans(path):
    """number of an event as the player counts them -> the function that was being tried"""
    out, now, runs, n = {}, "", 0, 0
    for line in lzma.open(path).read().decode("utf-8", "replace").split("\n"):
        p = line.split("\t"); k = p[0]
        if k == "R":
            runs += 1
            if runs > 1: break
        elif k == "P": now = tidy(p[2]) if len(p) > 2 else ""
        elif k and k in "mc" and len(p) > 5 and p[2] == "M":
            if (p[4] if k == "m" else p[4] + p[3][1:]).partition("\2")[0] == "nil": continue
            out[n] = now; n += 1
    return out


rows = []; lone = collections.Counter()
for app, f in files.items():
    at = play.HOME / f"{app}.json"
    if not at.exists(): continue
    o = json.loads(at.read_text()); where = spans(f); wrong, missing, had = collections.Counter(), collections.Counter(), collections.Counter(where.values())
    for w in o["wrong"]: wrong[where.get(w[0], "")] += 1
    for m in o["missing"]: missing[where.get(m[0], "")] += 1
    for name, verdict in real[app].items():
        if verdict in SKIP: lone["left out: " + verdict] += 1; continue
        if not had[name]: lone["no messages of it in the recording: " + ("same" if verdict == "same" else "not same") + " in the real run"] += 1; continue
        rows.append((app, name, verdict, had[name], wrong[name], missing[name]))
c = collections.Counter((r[2] == "same", not (r[4] or r[5])) for r in rows); apps = {r[0] for r in rows}; print(f"{len(files)} apps played, {len(rows)} functions of {len(apps)} apps can be compared; {dict(lone)}")


def table(name, clean, rows=rows):
    c = collections.Counter((clean(r), r[2] == "same") for r in rows); tt, tf, ft, ff = c[1, 1], c[1, 0], c[0, 1], c[0, 0]; a, b = tt + tf, ft + ff
    by = collections.defaultdict(list); [by[r[0]].append(r) for r in rows]; rng = random.Random(1); diffs = []   # apps are drawn, not functions: those of one app stand and fall together
    for _ in range(2000):
        s = [r for x in rng.choices(list(by), k=len(by)) for r in by[x]]; d = collections.Counter((clean(r), r[2] == "same") for r in s); x, y = d[1, 1] + d[1, 0], d[0, 1] + d[0, 0]
        if x and y: diffs.append(d[1, 1] / x - d[0, 1] / y)
    diffs.sort(); lo, hi = (100 * diffs[int(len(diffs) * q)] for q in (0.025, 0.975)) if diffs else (0, 0)
    print(f"{name:44} player clean: {a:4}, same in the real run {tt:4} ({100 * tt / max(a, 1):5.1f} %) | player not clean: {b:4}, same {ft:4} ({100 * ft / max(b, 1):5.1f} %) | difference 95 %: {lo:.0f} to {hi:.0f} points")


table("nothing wrong and nothing missing", lambda r: not (r[4] or r[5])); table("no wrong answer", lambda r: not r[4]); table("no missing callback", lambda r: not r[5]); some = [r for r in rows if r[3] >= 5]
table("the same, five messages or more", lambda r: not (r[4] or r[5]), some)
table("only what the real run could try", lambda r: not (r[4] or r[5]), [r for r in rows if r[2] not in ("missing", "off")])   # a command that isn't there stops a person before any message that the player plays
print("what the real run said where the player was clean:", dict(collections.Counter(r[2] for r in rows if not (r[4] or r[5])))); print("and where it wasn't:", dict(collections.Counter(r[2] for r in rows if r[4] or r[5])))
