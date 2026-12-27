#!/usr/bin/env python3
"""circle.py: from a list of apps that nobody has looked at to verdicts, with nobody in between.

    circle.py apart VERSION NAME APP...    each app on VERSION for itself: what can the factory do? No repair stands on another one, none is kept (STOP=first), one attempt each unless CHAIN says otherwise
    circle.py on NAME APP...               each app on the newest version; what is kept is what the next app meets. All of them are looked at first, which costs no attempt, and the one with the strongest evidence is given to the writer first
    circle.py tell NAME                    what came out
    circle.py see APP...                   the same look for a person who repairs: a page for each app (LAB/loop/circle/see/APP/page.md) with all that the machine finds out, strongest evidence first. No attempt is used up
    circle.py hand APP=FILE.patch...       repairs that a person wrote, one after the other: screen, second reader, build, both sides, measurement in all apps, kept or not, as if the factory had written them. No attempt is used up

For each app, in the order given: three runs; it works in one of them, or can't be run: next. Else the case is made (cases.stopped), examined by experiments (onward.py), handed to the writer, screened, read by a second one, built, and tried on both sides (turn.py).
ATTEMPTS=N: no more than N attempts in this round. The owner's limit in turn.py stands above it. Everything it decides is written down as it goes: LAB/loop/circle/NAME.jsonl. Killed and started again, it goes on where it was."""
import json, os, re, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent; DEV = HERE.parents[2]; sys.path[:0] = [str(HERE), str(DEV / "farm"), str(HERE.parents[1] / "intelligence")]; sys.dont_write_bytecode = True
LAB = Path(os.environ.setdefault("LAB", "/srv/lab")); BOOK = LAB / "loop/circle"; LEAST = float(os.environ.get("LEAST", "4"))  # weaker evidence than this isn't given to the writer: guesses are dear, and an app that isn't understood is said to be so


def told(name):
    f = BOOK / f"{name}.jsonl"; return [json.loads(l) for l in f.read_text().splitlines()] if f.exists() else []


def last(d):
    """The program's own last words, without numbers and without what our tools say"""
    said = []; ours = False  # a fault that the witness tells goes on over several lines: registers, stack, arguments
    for x in (d.get("log") or "").split("\n"):
        if re.match(r"\s*(WITNESS|dyld:|DEAD|Darling doesn't have)", x): ours = x.startswith("WITNESS fault"); continue
        if ours and re.match(r"(at |registers |top of the stack|   )", x): continue
        ours = False
        if x.strip(): said.append(x)
    return re.sub(r"0x[0-9a-f]+|\d+", "N", said[-1].strip()) if said else ""


def ours(version, app, good):
    """Is it Darling at all? AGI, xbar and Ollama ended at once because the witness had left a gap where Go looks for its own path; three rounds of diagnosis held it against Darling. So an app that ends is started twice without the witness,
    before anybody looks for a cause. The windows are seen from the screen, not from inside, so both kinds of runs can be compared. Said only if all runs without it get where none of the watched ones does"""
    import foreman
    foreman.need(version, [app], 2, first=1, swap=foreman.UNWATCHED); there = []
    for i in (1, 2):
        try: d = json.loads((LAB / "farm/results" / f"{version}+{foreman.UNWATCHED}-{i}" / f"{app}.json").read_text())
        except (OSError, ValueError): return None
        if d.get("trouble") or "alive" not in d and "code" not in d: return None
        there.append(d)
    lives = lambda d: d.get("code") is None and bool(d.get("windows") or d.get("menu bar only")); watched = [r["d"] for r in good]
    if all(map(lives, there)) and not any(map(lives, watched)): return "without the witness it stays and shows something, with it it never does"
    if any(d.get("code") is None for d in watched + there): return None
    long = lambda d: d.get("seconds") or 0; a, b = {last(d) for d in watched}, {last(d) for d in there}
    if min(map(long, there)) > 3 * max(map(long, watched)) + 3: return f"without the witness it runs for {min(map(long, there))} s, with it {max(map(long, watched))} s at most"
    codes = lambda ds: {d.get("code") for d in ds}  # last words alone change from run to run (AutoPkgr): the end has to be another one too
    if len(a) == len(b) == 1 and a != b and "" not in a and not codes(watched) & codes(there): return f"it ends with other words: {a.pop()[:120]!r} with the witness, {b.pop()[:120]!r} without"


def strength(case):
    """How well is it known what a repair has to bring? Proved by an experiment, a contradiction or a missing thing named by the system itself, a place in this source; a crash in the app's own code with nothing refused before is worth little"""
    e = case.get("experiments") or {}; out = 0
    if e.get("through"): out += 6
    if e.get("holds again"): out += 6
    if s := case.get("suspects"): bits, what, answer, _, at = s[0]; out += min(bits, 14) / 2 * (1 if at and at[0].startswith("src/") else .5) + (3 if "it is in" in answer else 0)
    if re.search(r"doesn't have this function yet|unrecognized selector", case["more"]): out += 5
    if case.get("runs", 0) >= 3: out += 1
    return round(out, 1)


def looked(name, app, version):
    """(case, None) or (None, what became of it): three runs, the case, the experiments"""
    import cases, foreman, mill
    foreman.need(version, [app], 3, first=1); tags = foreman.tags(version, 3)
    seen = [r for t in tags if (r := mill.seen(LAB / "farm/results" / t, app))]; good = [r for r in seen if r["works"] is not None]
    if len(good) < 2: return None, {"what": "can't be run here", "why": f"{len(good)} of 3 runs took place; " + str(next((r["why"] for r in seen if r["works"] is None), "no trouble was told"))[:200], "attempts": 0}
    if any(r["works"] for r in good): return None, {"what": "works" if all(r["works"] for r in good) else "works at times", "runs": [r["works"] for r in good], "attempts": 0}
    if own := ours(version, app, good): return None, {"what": "our own tool stops it", "why": own, "attempts": 0}
    beside = [d.name for d in (LAB / "farm/results").iterdir() if d.name.rsplit("-", 1)[0] == version]; made = cases.stopped(LAB / "loop/circle" / name / app, tags, [app], version, 2, beside)
    if not made: return None, {"what": "no case could be made", "attempts": 0}
    case = cases.examine(made[0], version); (LAB / "loop/circle" / name / app / "case.json").write_text(json.dumps(case, indent=1, ensure_ascii=False)); return case, None


def one(name, app, version, n, case=None):
    """What became of one app"""
    import turn
    case, gone = (case, None) if case and case.get("examined") == version else looked(name, app, version)
    if gone: return gone
    before = len(asked()); r = turn.turn(f"{name}-{n}", case, version)
    return {"what": r["verdict"], "why": r["why"][:3], "cause": case["key"], "strength": strength(case), "turn": r["name"], "version": r.get("version"), "links": r["links"], "attempts": len(asked()) - before, "seconds": r["seconds"]}


def asked(): f = LAB / "loop/asked"; return f.read_text().split("\n")[:-1] if f.exists() else []


def go(name, apps, version=None, order=False):
    import turn
    BOOK.mkdir(parents=True, exist_ok=True); most = int(os.environ.get("ATTEMPTS", "99")); spent = sum(r["attempts"] for r in told(name)); newest = lambda: version or (LAB / "loop/newest").read_text().strip(); known = {}
    def write(app, on, r):
        with (BOOK / f"{name}.jsonl").open("a") as f: f.write(json.dumps(r := {"app": app, "on": on, "at": time.strftime("%F %T"), **r}, ensure_ascii=False) + "\n")
        print(json.dumps(r, ensure_ascii=False)[:600], flush=True)
    todo = [a for a in apps if a not in {r["app"] for r in told(name)}]; number = {a: n for n, a in enumerate(apps, 1)}
    if order:
        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor(3) as pool: seen = dict(zip(todo, pool.map(lambda a: looked(name, a, newest()), todo)))
        for a, (case, gone) in seen.items():
            if gone: write(a, newest(), gone)
            else: known[a] = case
        todo = sorted(known, key=lambda a: -strength(known[a]))
        for a in todo: print(f"  {strength(known[a]):5}  {a:24} {known[a]['key'][:100]}", flush=True)
    for app in todo:
        if spent >= most: print(f"{spent} attempts: that was the round"); break
        if app in known and strength(known[app]) < LEAST: write(app, newest(), {"what": "not understood", "why": f"evidence {strength(known[app])}: too little to spend an attempt on", "cause": known[app]["key"], "attempts": 0}); continue
        if turn.WRITER == "claude" and (why := turn.refused(name)): print(why); break
        on = newest(); r = one(name, app, on, number[app], known.get(app)); spent += r["attempts"]; write(app, on, r)
    tell(name)


def see(apps):
    """What the writer would be told, for a person"""
    import concurrent.futures, turn
    version = (LAB / "loop/newest").read_text().strip(); name = f"see-{version}"
    with concurrent.futures.ThreadPoolExecutor(3) as pool: seen = dict(zip(apps, pool.map(lambda a: looked(name, a, version), apps)))
    for a, (case, gone) in sorted(seen.items(), key=lambda x: -strength(x[1][0]) if x[1][0] else 99):
        if gone: print(f"        {a:24} {gone['what']}  {gone.get('why', '')}"[:200]); continue
        page = LAB / "loop/circle" / name / a / "page.md"; page.write_text(turn.evidence(case)); print(f"  {strength(case):5} {a:24} {case['key'][:110]}\n        {page}")
        for bits, what, answer, _, at in (case.get("suspects") or [])[:3]: print(f"          {bits:5.1f} {what[:90]} | {answer[:60]} | {at[0] if at else ''}")


def hand(pairs):
    import turn
    for app, f in pairs:
        version = (LAB / "loop/newest").read_text().strip(); case, gone = looked(f"see-{version}", app, version)
        if gone: print(app, gone); continue
        turn.WRITER = f"patch:{Path(f).resolve()}"; name = f"h-{Path(f).stem}"; print(json.dumps(turn.turn(name if not (LAB / "loop" / name).exists() else f"{name}-{version}", case, version), ensure_ascii=False)[:900], flush=True)


def tell(name):
    for r in told(name): print(f"{r['app']:22} on {r['on']:8} {r['what']:18} {r['attempts']} attempts  {(r.get('cause') or '')[:90]}  {' '.join(map(str, r.get('why') or []))[:160] if isinstance(r.get('why'), list) else r.get('why', '')}")
    tried = [r for r in told(name) if r["attempts"]]; print(f"{len(told(name))} apps met, {len(tried)} given to the writer with {sum(r['attempts'] for r in tried)} attempts: {sum(r['what'] in ('won', 'kept: won') for r in tried)} of them work now, {sum(r['what'] in ('step', 'kept: step') for r in tried)} got further")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["apart"] and len(a) > 3: os.environ.setdefault("STOP", "first"); os.environ.setdefault("CHAIN", "1"); go(a[2], a[3:], a[1])
    elif a[:1] == ["on"] and len(a) > 2: go(a[1], a[2:], order=True)
    elif a[:1] == ["tell"] and len(a) == 2: tell(a[1])
    elif a[:1] == ["see"] and len(a) > 1: see(a[1:])
    elif a[:1] == ["hand"] and len(a) > 1 and all("=" in x for x in a[1:]): hand([x.split("=", 1) for x in a[1:]])
    else: sys.exit(__doc__)
