#!/usr/bin/env python3
"""blind_spots.py: which faults would farm/functions.py, the project's one number, not notice?

    blind_spots.py [--json OUT]     every fault below is put into macOS's own recordings, one kind at a time, and the real comparison (functions.compare) is asked how much still does "the same". Nothing of Darling is needed
    blind_spots.py --gate OLD.json  the same, and ends with 1 if a fault that was noticed before is noticed less now: run it after each change to functions.py

The comparison should answer 100 % for a recording held against itself and notice each planted fault. "Touched" are the functions that the fault changed at all and that the number counts or could count; "noticed" those of them that are no
longer "same". A fault of the first group (CONTROL) has to be noticed, else this tool is broken. What it can't say: how often Darling really has such a fault."""
import argparse, collections, copy, json, os, sys

os.environ.setdefault("LAB", "/nonexistent")
from common import DEV, HERE, recordings
sys.path[:0] = [str(DEV / "farm")]
import functions as fn


def each(change):
    """A fault that changes the list of what a function did"""
    def do(f):
        new = change(copy.deepcopy(f.get("did") or []))
        if new == (f.get("did") or []): return False
        f["did"] = new
        return True
    return do


without = lambda *kinds: each(lambda did: [d for d in did if d[0] not in kinds])


def windows(change):
    """A fault in the windows that come: change(size, contents) -> (size, contents)"""
    def do(did):
        for d in did:
            if d[0] == "window comes": d[3], d[4] = change(d[3], d[4])
        return did
    return each(do)


text_of = lambda c: c.split("'")[1].strip() if c.count("'") > 1 else ""


def slower(f):
    if (f.get("ms") or 0) < 1: return False
    f["ms"] = f["ms"] * 20
    return True


def ends(f): f["ended"] = 11; return True


def raises(f):
    if f.get("exception"): return False
    f["exception"] = "NSInvalidArgumentException"; return True


FAULTS = {  # name: (is it a control that must be noticed?, what a person would see, the change)
    "window never comes": (True, "nothing opens", without("window comes")),
    "app ends": (True, "the app is gone", ends),
    "raises": (True, "an exception on the way", raises),
    "nothing goes out": (True, "no page or file is opened", each(lambda did: [d for d in did if d[0] != "outside" or d[1] in ("no menu", "is off now", "is gone now") or d[1].startswith("under it lies")])),
    "settings not kept": (False, "a preference is lost with the next start", without("setting")),
    "undo not offered": (False, "Edit > Undo stays grey after a change", without("undo")),
    "menus don't follow": (False, "commands stay grey or keep their old words", without("menu on", "menu off", "menu says")),
    "old things stay": (False, "what should disappear stays on the screen", without("-")),
    "title stays": (False, "the window keeps the old document's name", without("title")),
    "window half as large": (False, "contents are cut off", windows(lambda size, c: ([size[0] // 2, size[1] // 2], c))),
    "controls without words gone": (False, "icons, sliders, tables and empty fields are missing from new windows", windows(lambda size, c: (size, [x for x in c if text_of(x) and not x.startswith("picture")]))),
    "pictures gone": (False, "empty places where pictures belong", windows(lambda size, c: (size, [x for x in c if not x.startswith("picture")]))),
    "fifth of a window's things gone": (False, "one in five things of a new window is missing", windows(lambda size, c: (size, [x for k, x in enumerate(c) if k % 5 != 4]))),
    "controls become plain texts": (False, "buttons, fields and choices are only words, nothing to press", windows(lambda size, c: (size, ["text '" + x.split("'", 1)[1] if "'" in x else x for x in c]))),
    "focus goes elsewhere": (False, "typing lands in the wrong place", without("focus")),
    "20 times slower": (False, "seconds instead of an instant", slower),
}


def explored(packs=None):
    """{app: recording} with functions, the richest recording of each"""
    out = {}
    for pack in (packs or recordings()).values():
        for app, seen in pack.items():
            if not seen.get("trouble") and len(fn.functions(seen)) > len(fn.functions(out.get(app, {}))): out[app] = seen
    return out


def measure(apps):
    out, base = {}, {}
    for app, seen in apps.items(): base[app] = {l["name"]: l["verdict"] for l in fn.compare(seen, seen) if l["how"] != "eye"}
    itself = collections.Counter(v for some in base.values() for v in some.values())
    for name, (control, seen_as, change) in FAULTS.items():
        touched = noticed = ignored = same = counted = 0
        for app, seen in apps.items():
            other = copy.copy(seen); other["use"] = {**seen["use"], "explored": {**seen["use"]["explored"], "functions": copy.deepcopy(fn.functions(seen))}}
            hit = set()
            for f in fn.functions(other):
                if f.get("held") or f.get("ended") is not None: continue
                if change(f): hit.add(fn.name_of(f))
            for l in fn.compare(seen, other):
                if l["how"] == "eye": continue
                counted += l["verdict"] != "quiet on macOS"; same += l["verdict"] == "same"
                if l["name"] not in hit or base[app].get(l["name"]) not in fn.GOOD: continue
                touched += 1; noticed += l["verdict"] not in fn.GOOD; ignored += l["verdict"] == "quiet on macOS"
        out[name] = {"control": control, "a person sees": seen_as, "touched": touched, "noticed": noticed, "share noticed": round(noticed / touched, 3) if touched else None, "not counted at all": ignored, "the number would read": round(100 * same / max(counted, 1), 1)}
    return {"apps": len(apps), "functions": sum(itself.values()), "held against itself": dict(itself), "faults": out}


def quiet(apps):
    """What the number leaves out as "quiet on macOS", although macOS wrote something down that a user can tell"""
    n, real = 0, collections.Counter()
    for seen in apps.values():
        for f in fn.functions(seen):
            if f.get("held") or f.get("ended") is not None: continue
            main, more = fn.facts(f)
            if main: continue
            n += 1
            for k in {k for k, _ in more} & {"setting", "undo", "menu on", "menu off", "menu says", "title", "size", "-"}: real[k] += 1
            if {k for k, _ in more} & {"setting", "undo", "menu on", "menu off", "menu says", "title", "size", "-"}: real["any of these"] += 1
    return {"left out": n, "of these with an effect written down": dict(real.most_common())}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--json"); p.add_argument("--gate"); a = p.parse_args()
    apps = explored(); got = measure(apps); got["quiet"] = quiet(apps)
    print(f"{got['apps']} apps, {got['functions']} functions; macOS held against itself: {got['held against itself']}")
    print(f"{'planted fault':34}{'touched':>8}{'noticed':>9}{'share':>7}   the number reads")
    for name, r in got["faults"].items(): print(f"{name + (' *' if r['control'] else ''):34}{r['touched']:8}{r['noticed']:9}{100 * (r['share noticed'] or 0):6.0f}%   {r['the number would read']:5.1f} %   {r['a person sees']}")
    print("* control: has to be noticed\nleft out as quiet:", got["quiet"])
    if a.json: open(a.json, "w").write(json.dumps(got, indent=1, ensure_ascii=False) + "\n")
    if a.gate:
        old = json.load(open(a.gate))["faults"]
        worse = [n for n, r in got["faults"].items() if n in old and (r["share noticed"] or 0) < (old[n]["share noticed"] or 0) - 0.01]
        print("noticed less than before:", ", ".join(worse) or "none"); return int(bool(worse))
    return 0


if __name__ == "__main__": sys.exit(main())
