#!/usr/bin/env python3
"""ratchet.py: did a new Darling lose a function of a real app that an older one had? Function by function, with the luck of single runs told apart from losses.

    ratchet.py NEW[,NEW2...] OLD[,OLD2...] [--json OUT] [--strict]     tags of farm.py runs with the explorer (LAB/farm/results/TAG). Ends with 1 when something is lost for sure, 2 when the runs can't be held against each other
    ratchet.py --rate TAG [--json OUT]                                 the one number, with every app in it that could be used on macOS, also those that never started here, and how sure it is

regressions.py does this for the guest tests, `farm.py report TAG OLD` for whole apps; nothing did it for functions, which is what the project's one number counts. The verdicts are those of farm/functions.py, unchanged.
  lost       the same as on macOS in every old run, and in no new one         gained     the other way round
  shaky      not the same answer in all runs of one side (give two tags for a side: with one run each, a loss by chance is called lost)
  unlooked   no answer on the new side, the app or the function wasn't reached: coverage that went away, listed because it looks like nothing happened
Recordings: the richest one of each app, not the last by file name (against.genuine lets macos-27.3.1 hide the functions of explore-1), and never one of the blind lists 4, 8 and 12."""
import argparse, collections, json, math, os, random, sys
from pathlib import Path

os.environ.setdefault("LAB", "/srv/lab")
from common import DEV, recordings
sys.path[:0] = [str(DEV / "farm")]
import functions as fn, farm

LAB = Path(os.environ["LAB"])
SETTLED = {"not reached", "behind another"}  # says nothing about the function itself


def genuine():
    """{app: the recording of macOS that holds most functions}"""
    out = {}
    for pack in recordings().values():
        for app, seen in pack.items():
            if seen.get("trouble"): continue
            if app not in out or len(fn.functions(seen)) >= len(fn.functions(out[app])): out[app] = seen
    return {a: s for a, s in out.items() if fn.functions(s)}


def verdicts(tag, mac, apps=None):
    """{app: {function: verdict}} of one run; None for an app that never got to a run"""
    out, folder = {}, LAB / "farm/results" / tag
    if not folder.is_dir(): raise SystemExit(f"no run {folder}")
    for path in sorted(folder.glob("*.json")):
        app = path.stem
        if app not in mac or apps and app not in apps: continue
        here = json.loads(path.read_text())
        # a panel of the system itself is no function of the app: functions.py counts those apart
        out[app] = None if farm.grade(here)[0] == "none" else {l["name"]: l["verdict"] for l in fn.compare(mac[app], here) if l["verdict"] != "quiet on macOS" and not l.get("panel")}
    return out


def explored(tag):
    """How many apps of a run were used by the explorer at all"""
    return sum(bool(fn.functions(json.loads(p.read_text()))) for p in (LAB / "farm/results" / tag).glob("*.json"))


def compare(new, old):
    """new, old: lists of verdicts(). -> {kind: [(app, function, before, now)]}"""
    out = collections.defaultdict(list)
    for app in sorted(set().union(*old, *new)):
        names = set().union(*((r.get(app) or {}).keys() for r in [*old, *new]))
        for name in sorted(names):
            a, b = ([(r.get(app) or {}).get(name) for r in side] for side in (old, new))
            was, now = ([v == "same" for v in side if v and v not in SETTLED] for side in (a, b))
            line = (app, name, "/".join(str(v) for v in a), "/".join(str(v) for v in b))
            if not was and not now: continue
            if was and not now: kind = "unlooked" if any(was) else "still not"
            elif not was: kind = "new and good" if all(now) else "new and not"
            elif len(set(was)) > 1 or len(set(now)) > 1: kind = "shaky"
            else: kind = {(True, True): "held", (True, False): "lost", (False, True): "gained", (False, False): "still not"}[was[0], now[0]]
            out[kind].append(line)
    return out


def rate(run, mac, rounds=2000):
    """Share of functions that are the same, by functions and by apps, with a 95 % interval from drawing the APPS again: the functions of one app fail together, so there are far fewer independent answers than functions"""
    counts = {a: (sum(v == "same" for v in some.values()), len(some)) for a, some in run.items() if some}
    never = [a for a, some in run.items() if some is None]
    if not counts: return {"apps": 0}
    share = lambda pairs: 100 * sum(s for s, _ in pairs) / max(sum(n for _, n in pairs), 1)
    pairs, dice = list(counts.values()), random.Random(1)
    drawn = sorted(share(dice.choices(pairs, k=len(pairs))) for _ in range(rounds))
    lost = sum(1 for a in never for f in fn.functions(mac[a]) if fn.facts(f)[0] and not f.get("held") and f.get("ended") is None)
    good, total = sum(s for s, _ in pairs), sum(n for _, n in pairs)
    return {"apps": len(counts), "functions": total, "same": good, "percent": round(share(pairs), 1), "95 % (apps drawn again)": [round(drawn[int(0.025 * rounds)], 1), round(drawn[int(0.975 * rounds)], 1)],
            "percent, each app counting once": round(100 * sum(s / n for s, n in pairs) / len(pairs), 1), "never ran": never, "percent with those that never ran": round(100 * good / (total + lost), 1)}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("new"); p.add_argument("old", nargs="?"); p.add_argument("--rate", action="store_true"); p.add_argument("--json"); p.add_argument("--strict", action="store_true", help="lost coverage ends with 1 too")
    a = p.parse_args(); mac = genuine()
    news = a.new.split(","); new = [verdicts(t, mac) for t in news]
    for t in news + (a.old.split(",") if a.old else []):
        if not explored(t):
            print(f"{t}: the explorer didn't use a single app in this run (older than explore.h, or it no longer works): nothing to say about functions", file=sys.stderr); return 2
    if a.rate or not a.old:
        got = rate(new[0], mac); print(json.dumps(got, indent=1))
        if a.json: Path(a.json).write_text(json.dumps(got, indent=1) + "\n")
        return 0
    found = compare(new, [verdicts(t, mac) for t in a.old.split(",")])
    print(f"{a.new} against {a.old}: " + ", ".join(f"{len(found[k])} {k}" for k in ("held", "lost", "gained", "shaky", "unlooked", "still not", "new and good", "new and not") if found[k]))
    for kind in ("lost", "unlooked", "shaky", "gained"):
        for app, name, was, now in found[kind][:40]: print(f"{kind:>9}  {app}: {name[:110]}   {was} -> {now}")
    if a.json: Path(a.json).write_text(json.dumps({"new": a.new, "old": a.old, "counts": {k: len(v) for k, v in found.items()}, **{k: found[k] for k in ("lost", "unlooked", "shaky", "gained")}}, indent=1, ensure_ascii=False) + "\n")
    return int(bool(found["lost"] or a.strict and found["unlooked"]))


if __name__ == "__main__": sys.exit(main())
