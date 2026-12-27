#!/usr/bin/env python3
"""families.py: the functions that people use in many apps, sorted by what they need from the system, so that work can be chosen and checked by that, not by app.

    families.py demand [OUT.json]            what 200 recorded apps do on a genuine macOS: for each family the apps, the functions, and what lies behind them (a window that never opens takes everything in it along)
    families.py unlock [OUT.json]            on how many functions' ways each family stands, and in which order working families open the most functions
    families.py only FAMILY [APPS]           the functions of one family as farm.py takes them (ONLY=FILE farm.py run ...): {app: [names]}. After a repair, only these are run, in the apps where the family is richest (APPS, default 8)
    families.py score TAG [OLD] [--json]     a run of farm.py held against macOS (farm/functions.py), by family; with OLD: what an earlier run did the same and this one doesn't. Ends with 1 if something was lost
    families.py list                         the families and what puts a function into one

Why: farm/functions.py names causes by the words of one selector, so one system part (the colour panel, a settings window) falls into dozens of causes with one app each. A family joins them.
Lists that must stay blind (farm/reference/BLIND) are never opened, also not by the tools used from here."""
import collections, json, os, re, sys, tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
FARM = HERE.parent.parent / "farm"
sys.dont_write_bytecode = True
sys.path[:0] = [str(FARM)]
import against, functions as fn  # noqa: E402

BLIND = {f"unseen-{n}" for n in {"4", "8", "12", *(FARM / "reference/BLIND").read_text().split("#")[0].split()}}  # the list that farm/against.py heeds, and never fewer than the first three

# name: (what it is, what a step of its way must look like: window that came, action, label or path, how)
PANELS = [("colour panel", r"NSColorPanel"), ("font panel", r"NSFontPanel|TypographyPanel"), ("print panel", r"PrintPanel|PrintDialog|PageLayout"), ("spelling panel", r"SpellingPanel|SubstitutionsPanel"),
          ("file panel", r"SavePanel|OpenPanel"), ("alert", r"AlertPanel"), ("popover", r"Popover")]
ACTIONS = [
    ("quit", "quit the app", r"^(?:terminate:|quit:?|quitApp\w*:?)$", None),
    ("about", "the About window", r"^(?:orderFrontStandardAboutPanel\w*:|\w*[aA]bout\w*:?)$", r"^About\b"),
    ("settings", "the app's settings window", r"^(?:show\w*(?:Pref|Setting)\w*:?|open(?:Pref|Setting)\w*:?|orderFrontPreferences\w*:|preferences:?)$", r"^(?:Settings|Preferences)"),
    ("updates", "look for updates", r"^checkForUpdates\w*:?", r"^Check for [Uu]pdates"),
    ("full screen", "full screen", r"^toggleFullScreen:$", None),
    ("window commands", "close, zoom, tabs and arranging of windows", r"^(?:closeAll:|performClose:|performZoom:|performMiniaturize:|toggleTabBar:|_?newWindowForTab:|toggleTabOverview:|_newTabWithinWindow:|arrangeInFront:|selectNextTab:|mergeAllWindows:|toggleToolbarShown:|runToolbarCustomizationPalette:|toggleSidebar:)$", None),
    ("documents", "new, open, save", r"^(?:newDocument:|openDocument:|saveDocument\w*:|duplicateDocument:|clearRecentDocuments:|revert\w*:|export\w*:)$", r"^(?:New|Open|Save|Export|Import)\b"),
    ("printing", "print and page setup", r"^(?:print:|printDocument:|runPageLayout:)$", r"^(?:Print|Page Setup)"),
    ("text commands", "find, spelling, fonts, speech, substitutions", r"^(?:perform\w*Finder\w*:|showGuessPanel:|checkSpelling:|startSpeaking:|toggle\w*(?:Substitution|Spelling|Correction|Detection|Replacement|InsertDelete)\w*:|orderFront(?:Font|Color|Substitutions)Panel:|modifyFont:|uppercaseWord:|lowercaseWord:|capitalizeWord:|undo:|redo:|cut:|copy:|paste\w*:|selectAll:)$", None),
    ("help", "the app's help", r"^showHelp:$", r" Help$"),
]
KINDS = [("status item", "an item in the menu bar and its menu", lambda s: s["path"].startswith("status item") or s["window"] == "status item"),
         ("menu", "the app's other menu commands", lambda s: s["kind"] == "menu"), ("right click", "a menu under the right button", lambda s: s["kind"].startswith("right click"))]
HOWS = {"type": ("typing", "typing into a field"), "choose": ("choices", "choosing in a pop-up button"), "tool": ("toolbar", "a button in the toolbar"), "segment": ("segments", "segmented controls"), "row": ("rows", "choosing a row of a table"),
        "tab": ("tabs", "tabs"), "resize": ("resizing", "making a window larger"), "close": ("closing", "closing a window"), "slide": ("sliders", "sliders and steppers"), "step": ("sliders", "sliders and steppers"), "right": ("right click", "a menu under the right button"), "click": ("buttons", "buttons, switches and links")}
TRIVIAL = {"quit", "about", "closing", "resizing", "full screen"}  # what nearly every app gets from the system without doing anything itself


def genuine():
    """token -> recording, as against.genuine() gives them, without the blind lists"""
    seen = {}
    for pack in sorted((FARM / "reference").glob("*.tar.xz")):
        if pack.name.removesuffix(".tar.xz") in BLIND: continue
        with tarfile.open(pack) as t:
            for m in t.getmembers():
                if not m.name.endswith(".json"): continue
                r = json.loads(re.sub(r'\\(?:(["\\/bfnrt]|u[0-9a-fA-F]{4})|)', lambda e: e[0] if e[1] else r"\\", t.extractfile(m).read().decode()))
                if r.get("trouble"): continue
                r["list"], token = pack.name.removesuffix(".tar.xz"), Path(m.name).stem
                # Two packs hold the same app: the one in which its functions were tried counts, not the one whose name comes later (against.genuine() takes that one: README.md, "A finding on the way")
                if token not in seen or fn.functions(r) or not fn.functions(seen[token]): seen[token] = r
    return seen


def came(f):
    """The families of the windows that a function brings"""
    out = []
    for d in f.get("did") or []:
        if d[0] != "window comes": continue
        kind = against.plain(d[2])
        out += [n for n, rule in PANELS if re.search(rule, kind)] or (["print panel"] if "stepper 'copies'" in d[4] else ["alert"] if fn.alerts(d) else [])
    return out


def family(name, how, titles):
    """Which family a function belongs to: the system's panel that it is in, else its action, else its kind. titles: {title of a system panel's window: family}"""
    steps = [fn.leaf(s) for s in name.split(" / ")]
    last = steps[-1]
    if last["window"] and fn.tidy(last["window"]) in titles: return "in the " + titles[fn.tidy(last["window"])]
    label = fn.tidy(last["label"] or last["path"].split(" > ")[-1])
    if how not in ("type", "choose", "row", "segment", "slide", "step"):
        for n, _, action, words in ACTIONS:
            if re.search(action, last["action"]) or words and how == "menu" and re.search(words, label): return n
    for n, _, rule in KINDS:
        if rule(last): return n
    return HOWS.get(how, ("other", ""))[0]


def sorted_functions(seen):
    """[(name, family, function)] of one app, only what does something"""
    some, titles = fn.functions(seen), {}
    for f in some:
        for d in f.get("did") or []:
            if d[0] == "window comes" and (of := fn.of_the_system(d)): titles[fn.tidy(d[1])] = of.replace("the ", "", 1)
    titles.pop("", None)
    return [(fn.name_of(f), family(fn.name_of(f), f.get("how"), titles), f) for f in some if f.get("did") and f.get("ended") is None and not f.get("held")]


def demand(out=None):
    mac, apps, count, behind, brings, examples = genuine(), collections.defaultdict(set), collections.Counter(), collections.Counter(), collections.defaultdict(collections.Counter), {}
    explored = 0
    for app, seen in mac.items():
        some = sorted_functions(seen)
        explored += bool(some)
        names = [n for n, _, _ in some]
        for name, fam, f in some:
            apps[fam].add(app); count[fam] += 1
            below = sum(n.startswith(name + " / ") for n in names)
            behind[fam] += below
            for c in set(came(f)): brings[fam][c] += 1
            if below >= examples.get(fam, (-1,))[0]: examples[fam] = (below, app, name)
    rows = [{"family": k, "apps": len(apps[k]), "functions": count[k], "behind": behind[k], "trivial": k in TRIVIAL, "brings": dict(brings[k]), "example": examples[k][1:], "in": sorted(apps[k])} for k in count]
    rows.sort(key=lambda r: (-r["apps"], -r["functions"]))
    total = sum(count.values())
    print(f"{len(mac)} recorded apps, {explored} of them with functions that do something: {total} functions; {sum(count[k] for k in TRIVIAL)} ({100 * sum(count[k] for k in TRIVIAL) / total:.0f} %) are what the system does for every app (*)")
    for r in rows: print(f"{r['apps']:4} apps {r['functions']:5} functions {r['behind']:5} behind them  {'*' if r['trivial'] else ' '}{r['family']:24} {', '.join(f'{n} {k}' for k, n in r['brings'].items())[:80]}")
    if out: Path(out).write_text(json.dumps({"apps": len(mac), "explored": explored, "functions": total, "families": rows}, indent=1))


def needs(some):
    """{function's name: families that all have to work before a user gets there and has it}: its own and those of every step above it"""
    fams = {n: k for n, k, _ in some}
    out = {}
    for n in fams:
        steps = n.split(" / ")
        ways = [" / ".join(steps[:i]) for i in range(1, len(steps) + 1)]
        out[n] = {fams.get(w) or family(w, {"menu": "menu"}.get(fn.leaf(w.split(" / ")[-1])["kind"], "click"), {}) for w in ways}
    return out


def unlock(out=None):
    """In which order would families that work open the most functions? A family alone opens little: what counts is that every step of a function's way works."""
    every = [(a, n, frozenset(w)) for a, s in genuine().items() for n, w in needs(sorted_functions(s)).items()]
    apps = collections.defaultdict(set)
    for a, _, w in every: apps[a] |= w
    todo, have, rows = {k for _, _, w in every for k in w}, set(), []
    print(f"{len(every)} functions of {len(apps)} apps. Functions and apps that are whole when these families work, one more in each line; 'stands in' = functions that have it on their way")
    while todo:
        opened = lambda k: sum(w <= have | {k} for _, _, w in every)
        best = max(sorted(todo), key=lambda k: (opened(k), sum(k in w for _, _, w in every)))
        todo.discard(best); have.add(best)
        rows.append({"family": best, "functions": sum(w <= have for _, _, w in every), "apps whole": sum(w <= have for w in apps.values()), "stands in": sum(best in w for _, _, w in every), "in apps": len({a for a, _, w in every if best in w})})
        r = rows[-1]; print(f"{r['functions']:5} functions {r['apps whole']:4} apps  + {best:24} stands in {r['stands in']:4} functions of {r['in apps']} apps")
    if out: Path(out).write_text(json.dumps(rows, indent=1))


def only(fam, most="8"):
    """The way to a function goes through the ones above it: these are named too"""
    found = {}
    for app, seen in genuine().items():
        some = sorted_functions(seen)
        names = {n for n, k, _ in some if k == fam}
        ways = {" / ".join(n.split(" / ")[:i]) for n in names for i in range(1, n.count(" / ") + 2)}
        raw = {fn.name_of(f): f["name"] for _, _, f in some}
        if names: found[app] = (len(names), sorted(raw.get(w, w) for w in ways))
    best = sorted(found.items(), key=lambda x: (-x[1][0], x[0]))[:int(most)]
    if not best: sys.exit(f"no function of the family {fam!r}; families.py list")
    print(json.dumps({a: names for a, (_, names) in best}, ensure_ascii=False))


def outcomes(tag, mac):
    """{(app, function): (family, verdict)} of a run"""
    out = {}
    for path in sorted((Path(os.environ.get("LAB", "/srv/lab")) / "farm/results" / tag).glob("*.json")):
        app = path.stem
        if app not in mac: continue
        here = json.loads(path.read_text())
        if here.get("trouble") or not fn.functions(mac[app]): continue
        fams, seen = {n: k for n, k, _ in sorted_functions(mac[app])}, collections.Counter()
        for line in fn.compare(mac[app], here):
            if line["verdict"] == "quiet on macOS": continue
            seen[line["name"]] += 1
            out[app, line["name"], seen[line["name"]]] = (fams.get(line["name"], "by eye" if line["how"] == "eye" else "other"), line["verdict"])
    return out


def score(tag, old=None, as_json=False):
    mac = genuine()
    now = outcomes(tag, mac)
    if not now: sys.exit(f"{tag}: no app of this run has functions to hold against macOS (was it run with EXPLORE=1? are the recordings packed?)")
    rows = collections.defaultdict(collections.Counter)
    for (app, _, _), (fam, verdict) in now.items(): rows[fam][verdict] += 1; rows[fam]["apps", app] = 1
    table = []
    for fam, c in rows.items():
        apps, n = sum(1 for k in c if isinstance(k, tuple)), sum(v for k, v in c.items() if isinstance(k, str))
        table.append({"family": fam, "apps": apps, "functions": n, "same": c["same"], "trivial": fam in TRIVIAL, "verdicts": {k: v for k, v in c.items() if isinstance(k, str)}})
    table.sort(key=lambda r: (r["same"] - r["functions"], r["family"]))
    own = [r for r in table if not r["trivial"]]
    share = lambda some: 100 * sum(r["same"] for r in some) / max(1, sum(r["functions"] for r in some))
    lost = gained = []
    if old:
        before = outcomes(old, mac)
        both = now.keys() & before.keys()
        lost = sorted((*k, *now[k]) for k in both if before[k][1] == "same" and now[k][1] != "same")
        gained = sorted((*k, *now[k]) for k in both if before[k][1] != "same" and now[k][1] == "same")
        gone = sorted({k[0] for k in before} - {k[0] for k in now})
    if as_json: print(json.dumps({"tag": tag, "old": old, "all": round(share(table), 1), "own": round(share(own), 1), "families": table, **({"lost": lost, "gained": gained, "apps only in the old run": gone} if old else {})}, ensure_ascii=False, indent=1))
    else:
        print(f"{tag}: {share(table):.1f} % of {sum(r['functions'] for r in table)} functions do the same; without what the system does for every app (*): {share(own):.1f} % of {sum(r['functions'] for r in own)}")
        for r in table: print(f"  {r['same']:4} of {r['functions']:4} in {r['apps']:3} apps  {'*' if r['trivial'] else ' '}{r['family']:24} " + ", ".join(f"{v} {k}" for k, v in sorted(r["verdicts"].items(), key=lambda x: -x[1]) if k != "same"))
        if old:
            print(f"\nagainst {old}: {len(gained)} more do the same, {len(lost)} no longer do" + (f"; not in this run: {' '.join(gone)}" if gone else ""))
            for a, n, _, fam, v in lost: print(f"  LOST {a}: {n[:110]} ({fam}): {v}")
    return bool(lost)


def main():
    args = [a for a in sys.argv[1:] if a != "--json"]
    what = args[0] if args else ""
    if what == "demand": demand(*args[1:])
    elif what == "unlock": unlock(*args[1:])
    elif what == "only" and len(args) > 1: only(*args[1:])
    elif what == "score" and len(args) > 1: sys.exit(score(*args[1:], as_json="--json" in sys.argv))
    elif what == "list":
        for n, d, action, _ in ACTIONS: print(f"{n:18} {d:55} {action[:120]}")
        for n, d in {**{n: d for n, d, _ in KINDS}, **dict(HOWS.values())}.items(): print(f"{n:18} {d}")
        print("in the ... panel   what is done inside a window that the system itself brings")
    else: sys.exit(__doc__)


if __name__ == "__main__": main()
