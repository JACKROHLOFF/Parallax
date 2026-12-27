#!/usr/bin/env python3
"""mill.py: experiments that never stop, and a report that can't hide harm.

mill.py pool FILE...            the apps that nobody here has run or studied, shuffled once and for good, into mill/pool.tsv. Commit it before anything runs
mill.py state NAME PARTS WHAT   a Darling worth measuring: PARTS is copied (hard links) and never changes again. The newest one is what fresh apps meet
mill.py turn                    works until LAB/mill/STOP exists, in turns: look (who fails, once more with everything at the border recorded: suspects.py), prove (onward.py changes one answer at a time);
                                both write ../cases/APP.json; verify (what came out differently, until it was seen three times on both), cases (what failed before, on the
                                newest state), fresh (never seen, newest state and then the base), guard (what worked before, on the newest state: harm shows there)
mill.py report [STATE]          what is known, see below
mill.py causes [STATE]          what stops apps, by cause; how much of it would meet an app that nobody knows yet
mill.py selftest                plants harm into real results; the report has to name every piece of it

How it judges, and why so (the owner's review of 26 December: a judge can hide regressions, and questions within one program say nothing about other programs):
- The unit is the app, not a question or a function. An app is new once: only its first run on the state that was newest then counts for "an app that nobody has seen". Afterwards it is a case
  or a guard, and whatever is gained there is said apart, because repairs were made with it.
- Gains and losses are never added up. Every loss is named. One run is a rumour; three on each side make it "holds" or "luck".
- An app that worked and then didn't even run is a loss until somebody has shown that the lab was at fault. What wasn't judged is counted beside what was.
- Below "works" lies what the app does: a function that did something in every run before and in none after is a loss, also when the app as a whole still counts as working.
- "Works" means here: a window with something in it or a menu bar item, and no crash. It is far less than a person's judgement, and there is no macOS beside it. It can say that Darling is bad, never that it is good."""
import collections, hashlib, json, math, os, re, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent; DEV = HERE.parents[1]; LAB = Path(os.environ.get("LAB", "/srv/lab")); MILL, RESULTS = LAB / "mill", LAB / "farm/results"
sys.path[:0] = [str(HERE), str(DEV / "farm")]; sys.dont_write_bytecode = True
import strangers, triage

BATCH, TIMES, BASE = 6, 3, os.environ.get("MILL_BASE", "v4")
POOL = Path(os.environ.get("MILL_POOL", HERE / "mill/pool.tsv"))


def states(): return json.loads((MILL / "states.json").read_text()) if (MILL / "states.json").exists() else []
def sealed():
    """Apps that reconstruction keeps shut (loop/unseen.json): numbers only, for both of us, or they aren't unknown any more"""
    f = HERE.parent / "reconstruction/loop/unseen.json"; return set(json.loads(f.read_text())["sealed"]) if f.exists() else set()
def pool(): shut = sealed(); return [p for l in POOL.read_text().splitlines() if l and not l.startswith("#") and (p := l.split("\t"))[0] not in shut]


# ---- what a run says ----

def content(d, picture):
    """How many colours there are inside the largest window, below its title bar. None: can't be said"""
    windows = [w[1] for w in d.get("windows") or [] if len(w) > 1 and len(w[1]) == 4 and w[1][2] > 60 and w[1][3] > 120]
    if not windows or not picture.exists(): return None
    try:
        from PIL import Image
        im = Image.open(picture).convert("RGB")
    except Exception: return None
    x, y, w, h = max(windows, key=lambda a: a[2] * a[3]); k = max(1, round(im.width / 1728)) if im.width > 1728 else 1
    part = im.crop((max(0, int((x + 8) * k)), max(0, int((y + 60) * k)), min(im.width, int((x + w - 8) * k)), min(im.height, int((y + h - 8) * k))))
    if part.width < 20 or part.height < 20: return None
    return len({(r >> 4, g >> 4, b >> 4) for _, (r, g, b) in part.getcolors(part.width * part.height) or []})


def seen(folder, app):
    """One run: works (True, False, None: not judged), why, and what its functions did"""
    f = RESULTS / folder / f"{app}.json"
    try: d = json.loads(f.read_text())
    except (OSError, ValueError): return None
    if not strangers.ran_at_all(d): return {"works": None, "why": "didn't take place: " + str(d.get("trouble"))[:90], "did": {}, "d": d}
    facts = strangers.facts(d); inside = content(d, f.with_suffix(".png")); did = {}
    for x in strangers.explored(d): did[x["name"]] = did.get(x["name"], False) or bool([y for y in x.get("did", []) if y[0] != "outside"])
    items = bool(((d.get("use") or {}).get("status") or {}).get("items")); empty = bool(d.get("windows")) and not items and (d.get("colours", 99) < 12 or inside is not None and inside < 3)
    why = "" if facts["comes through"] and not empty else ("crashes when it quits" if str((d.get("steps") or {}).get("quit")).startswith("ended with") else "crashes") if not facts["no fault"] else "an empty window" if empty else "no window"
    if (says := strangers.message(d)) and facts["no fault"]: return {"works": False if says[0] == "no" else None, "why": ("says: " if says[0] == "no" else "only asks: ") + says[1][:110], "did": did, "d": d}
    return {"works": not why, "why": why, "did": did, "d": d}


def runs(state, app): return [r for f in folders(state) if (r := seen(f, app))]


def folders(state):
    s = next(s for s in states() if s["name"] == state); return s.get("folders", []) + [f"m-{state}-{k}" for k in range(1, TIMES + 1)]


def verdict(rs):
    """Of all runs of an app on one state: True, False, "luck" (both came), None (never judged)"""
    w = {r["works"] for r in rs if r["works"] is not None}; return None if not w else w.pop() if len(w) == 1 else "luck"


def compare(old, new, apps):
    """Everything that changed between two states, app by app. Nothing is added up"""
    out = collections.defaultdict(list)
    for a in apps:
        o, n = runs(old, a), runs(new, a); vo, vn = verdict(o), verdict(n); k = f"{sum(r['works'] is not None for r in o)}:{sum(r['works'] is not None for r in n)}"; why = next((r["why"] for r in n if r["works"] is False), "") or next((r["why"] for r in n if r["works"] is None), "")
        if not o or not n: continue
        if vo is None and vn is None: out["not judged"].append((a, k, o[0]["why"])); continue
        if vn is None: out["lost" if vo is True else "not judged"].append((a, k, why)); continue
        if vo is None: out["not judged"].append((a, k, o[0]["why"])); continue
        both = vo is vn if isinstance(vo, bool) else vo == vn; out["same: works" if both and vn is True else "same: doesn't" if both and vn is False else "won" if vn is True and vo is False else "lost" if vn is False and vo is True else "comes and goes"].append((a, k, why))
        if vo is True and vn is not False:  # below "works": what did it do?
            on, nn = [r["did"] for r in o if r["works"] is not None], [r["did"] for r in n if r["works"] is not None]
            for f in set.intersection(*(set(x) for x in on)) if on else ():
                was = [x[f] for x in on]; now = [x.get(f) for x in nn]
                if all(was) and not any(now): out["functions lost"].append((a, k, f + ("" if any(v is False for v in now) else "  (not reached)")))
        if isinstance(vn, bool) and vn and vo is not False:
            on, nn = [r["did"] for r in o if r["works"] is not None], [r["did"] for r in n if r["works"] is not None]
            for f in set.intersection(*(set(x) for x in nn)) if nn else ():
                if all(x[f] for x in nn) and not any(x.get(f) for x in on): out["functions won"].append((a, k, f))
    return out


def interval(k, n):
    if not n: return "no app yet"
    p, z = k / n, 1.96; m = (p + z * z / 2 / n) / (1 + z * z / n); h = z * math.sqrt(p * (1 - p) / n + z * z / 4 / n / n) / (1 + z * z / n); return f"{k} of {n} = {p:.0%}, so between {max(0, m - h):.0%} and {min(1, m + h):.0%} of such apps"


# ---- the work ----

def job(names, turn):
    """The next batch: (why, [(state, repeat)], apps)"""
    new = names[-1]; fresh = [a for a, kind, *_ in pool() if kind == "fresh"]; known = [a for a, *_ in pool()] + sorted({p.stem for s in names for f in folders(s) for p in (RESULTS / f).glob("*.json")})
    known = list(dict.fromkeys(known)); has = lambda s, a: any((RESULTS / f / f"{a}.json").exists() for f in folders(s)); count = lambda s, a: sum(r["works"] is not None for r in runs(s, a))
    refused = {a for a in known if (m := MILL / "refused" / a).exists()}
    order = ["fresh", "look", "verify", "cases", "prove", "guard"]; order = order[turn % 6:] + order[:turn % 6]
    for why in order:
        if why in ("look", "prove"):  # the ladder of ONE-FACTORY.md: who fails is looked at more closely, then the machine changes one answer at a time. Neither counts as a run
            sick = [a for a in known if a not in refused and has(new, a) and verdict(runs(new, a)) is False]
            if why == "look" and (a := [a for a in sick if not (RESULTS / f"m-{new}-look" / f"{a}.json").exists()][:BATCH]): return why, [(new, "look")], a
            if why == "prove" and (a := [a for a in sick if (MILL / "looked" / new / f"{a}.json").exists() and not (LAB / "onward" / f"x-m-{new}" / f"{a}.json").exists() and count(new, a) >= 1][:3]): return why, [(new, "prove")], a
            continue
        if why == "fresh":
            if a := [a for a in fresh if not any(has(s, a) for s in names) and a not in refused][:BATCH]: return why, [(new, 1), (BASE, 1)], a
        elif why == "verify":
            both = [a for a in known if has(new, a) and has(BASE, a) and a not in refused]; c = compare(BASE, new, both); odd = list(dict.fromkeys(a for k in ("lost", "won", "comes and goes", "functions lost") for a, *_ in c[k]))
            for k in range(1, TIMES + 1):
                if a := [a for a in odd if not (RESULTS / f"m-{new}-{k}" / f"{a}.json").exists() and count(new, a) < TIMES][:BATCH]: return why, [(new, k)], a
                if a := [a for a in odd if not (RESULTS / f"m-{BASE}-{k}" / f"{a}.json").exists() and count(BASE, a) < TIMES][:BATCH]: return why, [(BASE, k)], a
        else:
            want = False if why == "cases" else True; last = {}
            for a in known:
                if has(new, a) or a in refused: continue
                for s in reversed(names[:-1]):
                    if has(s, a): last[a] = verdict(runs(s, a)); break
            mine = sorted((a for a, v in last.items() if v is want), key=lambda a: hashlib.sha256(f"{new} {a}".encode()).hexdigest())[:BATCH]
            if mine: return why, [(new, 1)], mine
    return None


def eyes(): return hashlib.sha256((LAB / "probes/witness.dylib").read_bytes() + (LAB / "probes/seam.dylib").read_bytes()).hexdigest()[:8]


def ends_at(folder, app):
    """The first places of the system or the app on the stack of the end, without our own recorders, or None if it didn't crash"""
    try: lines = (json.loads((RESULTS / folder / f"{app}.json").read_text()).get("log") or "").split("\n")
    except (OSError, ValueError): return None
    k = next((k for k, l in enumerate(lines) if "WITNESS fault signal" in l), None)
    if k is None: return None
    return [re.sub(r"\+0x[0-9a-f]+$", "", l.split("at ", 1)[-1].strip()) for l in lines[k + 1:k + 24] if l.startswith(("at ", "   ")) and not re.search(r"seam\.dylib|witness|objc_msgSend|^   type", l)][:6]


def case(state, app):
    """What the machine says about a failure before anybody has looked at it: cases/APP.json, to be committed as it is. Whoever finds the cause later finds here what was claimed"""
    import suspects
    f = RESULTS / f"m-{state}-look" / f"{app}.json"; out = {"app": app, "state": state, "at": time.strftime("%F %T", time.gmtime()), "runs": [r["why"] or "works" for r in runs(state, app)], "suspects": []}
    try: d = json.loads(f.read_text()); out |= {"cause": cause(d), "suspects": [{"bits": b, "what": w, "answered": x, "when": n, "places": at} for b, w, x, n, at in suspects.Suspects().find(d, f.with_name(f"{app}.seam.txt.xz"))[:8]]}
    except Exception as e: out["trouble"] = f"{type(e).__name__}: {e}"[:200]
    if m := memory(state, app): out["memory"] = m
    plain = next((e for g in folders(state) if (e := ends_at(g, app))), None); looked = ends_at(f"m-{state}-look", app)
    if plain and looked and not set(plain[:3]) & set(looked): out["the recorder changed the end"] = {"without it": plain[:3], "with it": looked[:3]}; out["suspects"] = [s for s in out["suspects"] if "still being answered" not in s["answered"]]  # DeSmuME died of our recorder, and the case named that
    try: o = json.loads((LAB / "onward" / f"x-m-{state}" / f"{app}.json").read_text()); out["proved"] = o.get("causes") or []; out["tried and not it"] = o.get("not it") or []; out["holds again"] = o.get("holds again"); out["then works"] = o.get("through")
    except (OSError, ValueError): pass
    for folder in (MILL / "looked" / state, HERE.parent / "cases"): folder.mkdir(parents=True, exist_ok=True); (folder / f"{app}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")


STRICT = ("1:1:32", "1:2:48", "1:3:64", "1:4:80,96", "1:5:112,128,144,160")


def sizes(state, app, step):
    """How strict memory is to be set for this try: None if there is nothing to try"""
    if step == 0: return "8"
    if step > 1: return STRICT[step - 2]
    near = set()
    for folder in (*folders(state), f"m-{state}-look", f"m-{state}-strict"):
        try: near |= {int(n) for m in re.finditer(r"^WITNESS blocks(.*)$", json.loads((RESULTS / folder / f"{app}.json").read_text()).get("log") or "", re.M) for n in re.findall(r" (\d+)", m[1])}
        except (OSError, ValueError): pass
    near = sorted(n for n in near if n < 1024)[:6]; return "1:0:" + ",".join(map(str, near)) if near else None


def memory(state, app):
    """What strict memory (mac-suite/suite/strict.h) found in a run that crashed: the first reading of something that wasn't the reader's, who read, who made it, who gave it back"""
    import strictly
    try: lines = (json.loads((RESULTS / f"m-{state}-strict" / f"{app}.json").read_text()).get("log") or "").split("\n")
    except (OSError, ValueError): return None
    if not any("WITNESS strict: one block" in l for l in lines): return {"found": "nothing: it wasn't on"}
    k = next((k for k, l in enumerate(lines) if l.startswith("WITNESS strict:") and "one block" not in l), None)
    if k is None: return {"found": "nothing in the runs with strict memory"}
    f = max(i for i in range(k) if "WITNESS fault signal" in lines[i]); read = [re.sub(r"\+0x[0-9a-f]+$", "", l.split("at ", 1)[-1].strip()) for l in lines[f + 1:k] if l.startswith(("at ", "   ")) and not l.startswith("   type")]
    pick = lambda w: [re.sub(r"\+0x[0-9a-f]+$", "", l.split(w, 1)[1].strip()) for l in lines[k:k + 20] if l.startswith("   " + w)]
    out = {"found": lines[k][16:].strip(), "read by": strictly.who(read), "made by": strictly.who(pick("made by")), "given back by": strictly.who(pick("given back by")) if pick("given back by") else None}
    if was := next((l.split("it was a ", 1)[1].strip() for l in lines[k:k + 3] if "it was a " in l), None):
        out["it was"] = was; made = " ".join(pick("made by")[:7]); own = next((x for x in pick("made by") if not SYSTEM.search(x)), None)
        if own and "AutoreleasePool" in " ".join(pick("given back by")): out["whose mistake"] = f"the application's own, in {own}: it kept this without holding on to it. It works on macOS, so macOS forgives it: " + forgiven(was)
    return out


SYSTEM = re.compile(r"^(CoreFoundation|Foundation|AppKit|UIFoundation|CoreText|CoreGraphics|QuartzCore|HIToolbox|libobjc|libsystem|libdispatch|libdyld|libc\+\+|libswift|libicu|CFNetwork|Security|WebKit|JavaScriptCore|Metal|witness|strictly|seam|\?)")


def forgiven(was):
    """What macOS does with such a thing, as far as forgiven.tsv (read from its recordings) knows"""
    if m := re.match(r'\S*String\S* "(.*)"$', was):
        if len(m[1]) <= 11: return f"a string of {len(m[1])} characters is no object there but a value inside its pointer, and can't go away (forgiven.tsv, patch 41)"
        return "not because of what it is (a string of more than 11 characters is an object there too), so because of WHEN: there it still lives when it is asked for. Ask which pool ends too early here, or what is asked for too late (patch 40)"
    rows = [l.split("\t") for l in (HERE / "forgiven.tsv").read_text().splitlines()]; kind = re.sub(r"^_+|_CGColor$|NSKVONotifying_", "", was.split()[0])
    if hit := next((r for r in rows if r[0] == kind or r[5] == was.split()[0]), None): return f"some {kind} never go away there, as +[{hit[0]} {hit[1]}] ({hit[6]}; forgiven.tsv)"
    return "how isn't known: either such a thing never goes away there, or it lives longer. Ask the recordings for its class"


FARM = ["nice", str(LAB / "tools/bin/python3"), "-B", str(LAB / "src/work/lab/farm/farm.py"), "run"]


def deeper(s, apps, env):
    """What crashes runs again in strict memory: reading what isn't one's own any longer looks like any other crash. One block in eight first, then all blocks of one size after the other: there is room for 20,000
    at once, and the crash says how big the blocks around it were"""
    state = s["name"]; fell = [a for a in apps if (r := seen(f"m-{state}-look", a)) and r["why"].startswith("crashes")]
    with (MILL / "farm.log").open("a") as log:
        for step in range(len(STRICT) + 2):
            if not fell: break
            for setting in sorted({sizes(state, a, step) for a in fell} - {None}):
                group = [a for a in fell if sizes(state, a, step) == setting]; subprocess.run([*FARM, f"m-{state}-strict", s["parts"], *group], env={**env, "SEAM": "", "EXPLORE_SECONDS": "20", "LOOK_ENV": f"WITNESS_STRICT={setting}"}, stdout=log, stderr=log, cwd=LAB)
            fell = [a for a in fell if (memory(state, a) or {}).get("found", "").startswith("nothing in")]


def look(s, apps, listed):
    """An engineer's question (hand.py why): the deep look and the case for these applications, now"""
    env = {**os.environ, "FARM_LIST": str(listed), "LIMIT_MB": "900", "FETCH_SECONDS": "400", "KEEP_MB": "6000", "JOBS": "3", "GROUP": "1", "EXPLORE": "1", "SHUT": "1", "SEAM": "20", "EXPLORE_SECONDS": "15"}
    with (MILL / "farm.log").open("a") as log: subprocess.run([*FARM, f"m-{s['name']}-look", s["parts"], *apps], env=env, stdout=log, stderr=log, cwd=LAB)
    deeper(s, apps, env); [case(s["name"], a) for a in apps]


def turn():
    MILL.mkdir(exist_ok=True); (MILL / "refused").mkdir(exist_ok=True); n = 0
    while not (MILL / "STOP").exists():
        names = [s["name"] for s in states()]; j = job(names, n); n += 1
        if not j: time.sleep(60); continue
        why, where, apps = j; specs = json.loads((MILL / "specs.json").read_text()); (MILL / "list.json").write_text(json.dumps({a: specs[a] for a in apps if a in specs}))
        for a in apps:
            if a not in specs: (MILL / "refused" / a).write_text("no address")
        for state, k in where:
            s = next(s for s in states() if s["name"] == state); tag = f"m-{state}-{k}"; begin = time.time()
            env = {**os.environ, "FARM_LIST": str(MILL / "list.json"), "LIMIT_MB": "600", "FETCH_SECONDS": "400", "KEEP_MB": "3000", "JOBS": "3", "GROUP": "2", "EXPLORE": "1", "SHUT": "1"}
            before = eyes()
            if why == "look": env.update(SEAM="20", EXPLORE_SECONDS="15")
            if why == "prove":
                (LAB / "onward" / f"x-m-{state}").mkdir(parents=True, exist_ok=True)
                with (MILL / "prove.log").open("a") as log: subprocess.run(["nice", str(LAB / "tools/bin/python3"), "-B", str(HERE / "onward.py"), f"x-m-{state}", s["parts"], *apps], env={**env, "STEPS": "4", "JOBS": "3", "GROUP": "1", "EXPLORE_SECONDS": "10"}, stdout=log, stderr=log)
                for a in apps: case(state, a)
                print(time.strftime("%T", time.gmtime()), why, state, " ".join(apps), f"{time.time() - begin:.0f} s", flush=True); continue
            with (MILL / "farm.log").open("a") as log: subprocess.run(["nice", str(LAB / "tools/bin/python3"), "-B", str(LAB / "src/work/lab/farm/farm.py"), "run", tag, s["parts"], *[a for a in apps if a in specs]], env=env, stdout=log, stderr=log, cwd=LAB)
            if eyes() != before:  # what looks at the apps was changed meanwhile: these runs say nothing
                for a in apps: [(RESULTS / tag / f"{a}{x}").unlink(missing_ok=True) for x in (".json", ".png")]
                print(time.strftime("%T", time.gmtime()), "void, the witness was changed:", tag, " ".join(apps), flush=True); continue
            if why == "look":
                deeper(s, apps, env); [case(state, a) for a in apps]
                print(time.strftime("%T", time.gmtime()), why, state, " ".join(apps), f"{time.time() - begin:.0f} s", flush=True); continue
            for a in apps:
                r = seen(tag, a)
                with (MILL / "runs.tsv").open("a") as f: f.write("\t".join([time.strftime("%F %T", time.gmtime()), why, state, str(k), a, "none" if r is None else {True: "works", False: "doesn't", None: "not judged"}[r["works"]], "" if r is None else r["why"], before]) + "\n")
                if r and r["works"] is None and "not fetched" in r["why"]: (MILL / "refused" / a).write_text(r["why"])
            print(time.strftime("%T", time.gmtime()), why, state, k, " ".join(apps), f"{time.time() - begin:.0f} s", flush=True)
        for a in apps:
            for f in (LAB / "farm/downloads").glob(f"{a}.*"): f.unlink()
        if (free := os.statvfs(LAB)).f_bavail * free.f_frsize < 9 << 30: print("less than 9 GB left: stopped", flush=True); return


# ---- what is known ----

def report(state=None):
    names = [s["name"] for s in states()]; new = state or names[-1]; log = [l.split("\t") for l in (MILL / "runs.tsv").read_text().splitlines()] if (MILL / "runs.tsv").exists() else []
    print("An app that nobody here had seen, on the state that was the newest then (first run only):")
    for s in names:
        first = [l for l in log if l[1] == "fresh" and l[2] == s and l[3] == "1" and s != BASE]
        if first:
            j = [l for l in first if l[5] in ("works", "doesn't")]; print(f"  {s}: works {interval(sum(l[5] == 'works' for l in j), len(j))}; {len(first) - len(j)} not judged")
    mine = {l[4] for l in log if l[1] == "fresh"}; every = sorted({p.stem for f in folders(new) for p in (RESULTS / f).glob("*.json")}); base = {p.stem for f in folders(BASE) for p in (RESULTS / f).glob("*.json")}
    for title, apps in (("Fresh apps", [a for a in every if a in mine and a in base]), ("Apps that repairs were made with, or that ran here before", [a for a in every if a not in mine and a in base])):
        c = compare(BASE, new, apps); print(f"\n{title}, {BASE} against {new}: {len(apps)} apps")
        for k in ("lost", "won", "comes and goes", "functions lost", "not judged"):
            print(f"  {k}: {len(c[k])}" + (f" in {len({a for a, *_ in c[k]})} apps" if "functions" in k else "")); [print(f"      {a} ({n}) {w}") for a, n, w in c[k][:40]]
        print(f"  functions won: {len(c['functions won'])} in {len({a for a, *_ in c['functions won']})} apps; same: {len(c[f'same: works'])} work, {len(c[chr(115) + 'ame: doesn' + chr(39) + 't'])} don't")
    print("\n(a:b) = judged runs on the old and on the new state. Below 3:3 a line is a rumour.")


def cause(d):
    """The most telling thing about the end of an app, the same for the same cause as far as text can say"""
    lines = d.get("log", "").split("\n"); text = "\n".join(lines); say = lambda *p: next((triage.plain(m[1]) for q in p if (m := re.search(q, text))), None)
    if m := say(r"(Darling doesn't have this function yet: \S+)"): return m
    if m := say(r"reason: '(.{8,160})", r"(Fatal error: .{8,160})"): return re.sub(r"-\[\S+ (\S+)\]: unrecognized selector.*", r"nobody answers \1", m)
    if m := say(r"(FATAL:\S+ .{0,80})", r"(NOTREACHED .{0,80})"): return m
    if place := triage.fault(lines): return "dies at " + " < ".join(place.split(" < ")[:2])
    return f"ends by itself, code {d['code']}" if d.get("code") else "lives and shows nothing" if not d.get("windows") else "an empty window"


def ledger(state):
    """cause -> apps, over the newest judged run of every app on the state"""
    out = collections.defaultdict(list)
    for a in sorted({p.stem for f in folders(state) for p in (RESULTS / f).glob("*.json")}):
        rs = [r for r in runs(state, a) if r["works"] is not None]
        if rs and verdict(rs) is False: out[cause(rs[-1]["d"])].append(a)
    return out


def causes(state=None):
    state = state or states()[-1]["name"]; c = ledger(state); n = sum(len(a) for a in c.values()); once = sum(len(a) == 1 for a in c.values())
    print(f"{state}: {n} apps don't work, {len(c)} causes. {once} causes were seen once, so about {once / max(1, n):.0%} of the next failures will have a cause that nobody has seen (Good and Turing), and {1 - once / max(1, n):.0%} one of these:")
    for k, apps in sorted(c.items(), key=lambda x: (-len(x[1]), x[0])): print(f"  {len(apps):3}  {k[:150]}  | {' '.join(apps[:8])}")


def selftest():
    """Real results with planted harm: each has to be named under the right word, and nothing else"""
    import shutil, tempfile
    global RESULTS, MILL
    names = states(); old = next(s for s in names if s["name"] == BASE); real, folder = RESULTS, next(f for f in old["folders"] if (RESULTS / f).exists()); top = Path(tempfile.mkdtemp()); RESULTS, MILL = top / "r", top / "m"; MILL.mkdir()
    works = [p.stem for p in sorted((real / folder).glob("*.json")) if (r := (globals().__setitem__("RESULTS", real), seen(folder, p.stem), globals().__setitem__("RESULTS", top / "r"))[1]) and r["works"] and sum(r["did"].values()) >= 4][:8]
    for k in range(1, 4):
        for s in ("v4", "bad"):
            (RESULTS / f"m-{s}-{k}").mkdir(parents=True)
            for a in works: [shutil.copy(real / folder / f"{a}{x}", RESULTS / f"m-{s}-{k}") for x in (".json", ".png") if (real / folder / f"{a}{x}").exists()]
    (MILL / "states.json").write_text(json.dumps([{"name": "v4"}, {"name": "bad"}])); want = {}

    def plant(a, k, change):
        f = RESULTS / f"m-bad-{k}" / f"{a}.json"; d = json.loads(f.read_text()); change(d); f.write_text(json.dumps(d))
    crash, gone, blank, dead, once, back = works[:6]
    for k in (1, 2, 3):
        plant(crash, k, lambda d: d.update(log=d["log"] + "\nWITNESS fault signal 11 at 0\nat Foundation  x+0x1", code=139)); plant(gone, k, lambda d: (d.clear(), d.update(trouble="the sandbox gave nothing back")))
        plant(blank, k, lambda d: (d.update(colours=1), (d.get("use") or {}).pop("status", None)))
        def quiet(d): [f.update(did=[]) for f in d["use"]["explored"]["functions"][:]]
        plant(dead, k, quiet); plant(back, k, quiet)
    plant(once, 2, lambda d: d.update(log=d["log"] + "\nWITNESS fault signal 11 at 0", code=139))
    said = {"windows": [["", [600, 400, 420, 169]]], "log": "WITNESS message 0 | The file “x” couldn’t be opened. |  | OK"}; asked = {**said, "log": "WITNESS message 1 | Open at Login? | You can change this later. | Cancel / Open"}
    alerts = [(strangers.message(said) or [0])[0] == "no", (strangers.message(asked) or [0])[0] == "asks", strangers.message({**said, "windows": [["Library", [100, 100, 900, 600]], *said["windows"]]}) is None]
    c = compare("v4", "bad", works); lost = {a: w for a, _, w in c["lost"]}; bad = []
    for ok, what in ((all(alerts), "an app that only says that it can't, one that only asks, and one with a window of its own beside it"), (crash in lost and lost[crash].startswith("crashes"), "a crash"), (gone in lost, "an app that no longer runs at all"), (blank in lost and "empty" in lost[blank], "an empty window"), (dead in {a for a, *_ in c["functions lost"]}, "functions that do nothing any more, in an app that still works"),
                     (once in {a for a, *_ in c["comes and goes"]}, "a crash in one run of three isn't called harm, nor hidden"), (set(lost) == {crash, gone, blank}, "nothing else is lost"), (not c["won"] and not c["functions won"], "nothing is won"),
                     ({a for a, *_ in compare("bad", "v4", works)["won"]} == {crash, blank}, "the other way round it is a gain, except where nothing was judged")):
        print("ok   " if ok else "WRONG", what); bad += [] if ok else [what]
    shutil.rmtree(top); sys.exit(1 if bad else 0)


if __name__ == "__main__":
    what, rest = (sys.argv[1:2] or [""])[0], sys.argv[2:]
    if what == "state":
        name, parts, words = rest[0], Path(rest[1]).resolve(), " ".join(rest[2:]); MILL.mkdir(exist_ok=True); here = LAB / "exp/parts" / f"m-{name}"
        if not here.exists(): subprocess.run(["cp", "-al", str(parts), str(here)], check=True)
        (MILL / "states.json").write_text(json.dumps([s for s in states() if s["name"] != name] + [{"name": name, "parts": str(here), "what": words, "since": time.strftime("%F %T", time.gmtime())}], indent=1))
    elif what == "turn": turn()
    elif what == "report": report(*rest)
    elif what == "causes": causes(*rest)
    elif what == "selftest": selftest()
    else: sys.exit(__doc__)
