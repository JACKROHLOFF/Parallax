#!/usr/bin/env python3
"""onward.py NAME PARTS APP...: why doesn't this app come through? Without a human who chooses anything.

The app runs and ends. From what it left behind come trials, best first, by rules that know no class and no app; each changes one thing in the running app, nothing is built:
  nothing, add    a method that raised does nothing instead; a method that the class doesn't have is there and does nothing (mac-suite/suite/swap.m)
  bury            an app that ends at a bad address runs with nothing freed; whoever is spoken to after its end is named, with the place that freed it and the place that spoke to it
  give            one question to the system gets the answer that macOS gave (seam/teach.h), also an object. Only for apps that macOS recorded
If the app gets further, the change stays and the search goes on from there. Until the app comes through, or nothing is left to try. Then the whole chain is checked: the app runs again with it and without its last link.

What comes out (LAB/onward/NAME/APP.json): the chain of causes, each shown by a trial, and "through", or the suspects that no trial can reach. A chain is what a repair has to bring, in this order.
PARTS is a folder of Darling's libraries. JOBS apps side by side (3). STEPS trials at most (10).

"Further": the first life of the app asks the system a fifth more and at least 20 questions more, or doesn't end by a fault any more.
"Through": no fault in its first life, and a window or an item in the menu bar.
Not claimed: that the app then does the right thing. A method that does nothing instead of raising lets the app live, no more. farm/functions.py against macOS says what that is worth."""
import collections, concurrent.futures, json, os, re, shutil, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent; DEV = HERE.parent.parent; sys.path[:0] = [str(HERE), str(DEV / "seam"), str(DEV / "farm")]; sys.dont_write_bytecode = True
import experiment, fatal, seam

LAB = Path(os.environ.get("LAB", "/srv/lab")); TOOLS = Path(os.environ.get("TOOLS", LAB / "src/work/lab")); OUT = LAB / "onward"
RAISED = re.compile(r"WITNESS exception (\w+): ([-+])\[(\S+) ([^\]\s]+)\](?!: unrecognized)")
NO_SUCH = re.compile(r"([-+])\[(\S+) ([^\]\s]+)\]: unrecognized selector")
DEAD = re.compile(r"DEAD (\S+) got (\S+) \| freed: (.*?) \| used: (.*)")
SYSTEM = set((HERE / "system-classes.txt").read_text().split("\n"))


def trial(name, app, n, steps, parts, lessons):
    """One run with these changes [(what, method or number of the question)]"""
    tag = f"on-{name}-{app}-{n}"; folder = LAB / "farm/results" / tag; mine = OUT / name / f"{app}-{n}"; shutil.rmtree(mine, ignore_errors=True); mine.mkdir(parents=True); shutil.rmtree(folder, ignore_errors=True)
    env = {**os.environ, "SEAM": "20", "JOBS": "1", "GROUP": "1", "EXPLORE_SECONDS": os.environ.get("EXPLORE_SECONDS", "20"), "LIMIT_MB": "700", "KEEP_MB": "60000", "EXPLORE": "1"}
    env.setdefault("FARM_LIST", str(LAB / "farm/pinned.json")); swaps = [s for s in steps if s[0] != "give"]
    if swaps: (mine / "swap").write_text("".join(f"{w}\t{m}\n" for w, m in swaps)); env["SWAP"] = str(mine / "swap")
    if lessons:
        ids = " ".join(str(m) for w, m in steps if w == "give"); (mine / f"{app}.txt").write_text(lessons[0]); (mine / f"{app}.plan").write_text(f"\1-\1{ids}\n*\1-\1{ids}\n"); env.update(TEACH="1", TEACH_FROM=str(mine))
    said = subprocess.run([str(LAB / "tools/bin/python3"), "-B", str(TOOLS / "farm/farm.py"), "run", tag, parts, app], env=env, capture_output=True, text=True)
    (TOOLS / "farm/results" / f"{tag}.tar.xz").unlink(missing_ok=True); shutil.rmtree(LAB / "farm/parts" / tag, ignore_errors=True); (mine / f"{app}.txt").unlink(missing_ok=True)
    try: r = json.loads((folder / f"{app}.json").read_text())
    except OSError: return {"tag": tag, "end": "?", "calls": 0, "windows": 0, "in the menu bar": 0, "functions tried": 0, "log": "", "rec": None, "trouble": "no result: " + said.stdout[-200:] + said.stderr[-200:]}
    log = r.get("log", ""); rec = folder / f"{app}.seam.txt.xz"; first = log.split("[started again]")[0]; fault = re.search(r"WITNESS fault signal (\d+)", first)
    end = f"signal {fault[1]}" if fault else "" if r.get("alive") or r.get("windows") or r.get("code") in (0, None) else f"code {r.get('code')}"
    use = r.get("use") or {}; did = [f for f in (use.get("explored") or {}).get("functions", []) if f.get("name")]
    return {"tag": tag, "end": end, "calls": len(fatal.last_run(seam.Record(rec), rec)) if rec.exists() else 0, "windows": len(r.get("windows", [])), "in the menu bar": (use.get("status") or {}).get("items") or 0, "functions tried": len(did), "log": first, "rec": rec if rec.exists() else None, "trouble": r.get("trouble")}


def through(t): return not t["end"] and bool(t["windows"] or t["in the menu bar"] or t["functions tried"])


def differing(rec):
    """The numbers of the questions that were answered otherwise than on macOS, in the app's first life, the last one first"""
    out = []
    for i, l in enumerate(seam.text_of(rec).split("\n")):
        if l.startswith("R\t") and i > 20: break
        p = l.split("\t")
        if p[0] == "n" and len(p) > 2: out.append(int(p[2]))
    return list(dict.fromkeys(reversed(out)))


def system_class(name, kinds):
    """The app's own class may not exist yet when the change is laid, so the change goes to the nearest ancestor of the system's"""
    return next((k for k in kinds.get(name, [name]) if k in SYSTEM), name)


def proposals(t, lessons, known):
    out, log = [], t["log"]; kinds = seam.Record(t["rec"]).kinds if t["rec"] else {}
    for sign, cls, sel in reversed(NO_SUCH.findall(log)): out.append(("add", f"{sign}[{system_class(cls, kinds)} {sel}]", "sent, and the class has no such method"))
    for error, sign, cls, sel in reversed(RAISED.findall(log)): out.append(("nothing", f"{sign}[{cls} {sel}]", f"raised {error}"))
    if t["end"] in ("signal 11", "signal 10", "signal 4") and not out: out.append(("bury", "-[NSObject dealloc]", "ended at a bad address"))
    if t["rec"]:
        for score, before, what, mine, theirs in fatal.suspects(t["rec"], None)[0][:3]:
            m = re.match(r"\[(\+?)(?:super )?(\S+) ([^\]\s]+)\]", what)
            if m and "no such method" in what: out.insert(0, ("add", f"{m[1] or '-'}[{system_class(m[2], kinds)} {m[3]}]", f"no such method, {before} questions before the end"))
        if lessons:
            asks = {n: (what, values, answers) for n, part, what, values, answers in lessons[1]}
            for n in differing(t["rec"])[:int(os.environ.get("GIVE", "5"))]: out.append(("give", n, "{} ({}): macOS answers {}".format(*(x[:110] for x in asks[n]))))
    seen, some = set(), []
    for p in out:
        if p[:2] not in seen and p[:2] not in known: seen.add(p[:2]); some.append(p)
    return some


def further(new, old): return through(new) or new["calls"] > old["calls"] * 1.2 + 20 or bool(old["end"] and not new["end"])


def search(name, parts, app, most):
    began = time.monotonic(); there = experiment.recordings(); lessons = experiment.lessons(there[app]) if app in there else None; steps, tried, chain = [], set(), []; n = 0; go = lambda s: trial(name, app, n, s, parts, lessons)
    now = go([]); first = now; short = lambda t: {k: t[k] for k in ("end", "calls", "windows", "functions tried")}
    if through(now) or now["trouble"]: return {"app": app, "at first": short(now), "through": through(now), "nothing to do": True, "trouble": now["trouble"], "runs": 1}
    n += 1; again = go([]); steady = not through(again) and not again["trouble"]; left, void = [], []
    while steady and not through(now) and n < most + 1:
        left = proposals(now, lessons, tried)
        if not left: break
        what, which, why = left[0]; tried.add((what, which)); n += 1; new = go(steps + [(what, which)])
        if new["trouble"]: void.append(f"{what} {which}: {new['trouble'][:200]}"); continue  # it never ran: that says nothing about the change
        if what != "give" and "SWAP laid" not in new["log"].split("WITNESS fault")[0] or what != "give" and which not in " ".join(l for l in new["log"].split("\n") if l.startswith("SWAP laid")): void.append(f"{what} {which}: never laid"); continue
        better = further(new, now)
        if what == "bury": why += "; spoken to after its end: " + (" || ".join(f"{c} got {s}, freed by {f[:260]}, used by {u[:260]}" for c, s, f, u in DEAD.findall(new["log"])[:4]) or "nobody")
        chain.append({"tried": f"{what} {which}", "why": why, "further": better, "before": short(now), "after": short(new)})
        if better: steps.append((what, which)); now = new
    proven = None
    if steps:  # with the chain once more, and once more without its last link
        n += 1; with_ = go(steps); n += 1; without = go(steps[:-1]); proven = further(with_, without) and not further(without, now)
    out = {"app": app, "recorded on macOS": bool(lessons), "steady": steady, "at first": short(first), "through": through(now), "holds again": proven, "causes": [c for c in chain if c["further"]], "not it": [c["tried"] for c in chain if not c["further"]], "void": void, "not tried": [f"{p[0]} {p[1]}: {p[2]}" for p in left[1:6]] if not through(now) else [], "now": short(now), "steps": steps, "runs": n + 1, "seconds": round(time.monotonic() - began)}
    (OUT / name / f"{app}.json").write_text(json.dumps(out, indent=1)); return out


def say(o):
    f = o["at first"]; head = "NOTHING TO DO" if o.get("nothing to do") else "THROUGH" if o["through"] else "FURTHER" if o["causes"] else "NO CAUSE" if o["steady"] else "UNSTEADY"
    print(f"{head:13} {o['app']:24} first: {f['end'] or 'no fault'}, {f['calls']} questions, {f['windows']} windows, {f['functions tried']} functions tried" + (f"; now {o['now']['end'] or 'no fault'}, {o['now']['calls']}, {o['now']['windows']}, {o['now']['functions tried']}; holds again: {o['holds again']}; {o['runs']} runs, {o['seconds']} s" if "now" in o else f" {o.get('trouble') or ''}"))
    for c in o.get("causes", []): print(f"    cause    {c['tried']}   [{c['why'][:900]}] questions {c['before']['calls']} -> {c['after']['calls']}")
    for c in o.get("not it", [])[:8]: print(f"    not it   {c[:150]}")
    for c in o.get("void", []): print(f"    no trial {c[:220]}")
    for c in o.get("not tried", [])[:3]: print(f"    not tried {c[:220]}")
    sys.stdout.flush()


if __name__ == "__main__":
    if len(sys.argv) < 4: sys.exit(__doc__)
    name, parts, apps = sys.argv[1], str(Path(sys.argv[2]).resolve()), sys.argv[3:]; got = []
    with concurrent.futures.ThreadPoolExecutor(int(os.environ.get("JOBS", "3"))) as pool:
        for o in pool.map(lambda a: search(name, parts, a, int(os.environ.get("STEPS", "10"))), apps): say(o); got.append(o)
    sick = [o for o in got if not o.get("nothing to do")]; print(f"{len(got)} apps, {len(sick)} don't come through; causes found by the machine alone: {sum(bool(o['causes']) for o in sick)}, of these holding again: {sum(bool(o['holds again']) for o in sick)}; led through: {sum(o['through'] for o in sick)}; trials that never took place: {sum(len(o.get('void', [])) for o in sick)}; apps in trouble: {sum(bool(o.get('trouble')) for o in got)}")
