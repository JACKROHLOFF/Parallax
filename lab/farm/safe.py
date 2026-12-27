#!/usr/bin/env python3
"""safe.py: the second number beside functions.py: the same, AND SAVED AND UNDOABLE as on macOS.

    safe.py TAG [APP...]            a run in LAB/farm/results/TAG, or packed by keep.py. Both numbers, never mixed. With APP: every function of these apps that has something to save or undo
    safe.py TAG --json OUT          the same for programs
    safe.py planted [APP...]        proves the ruler: macOS's own recordings as if they were Darling's, with one fault planted at a time. No run needed
    safe.py again [APP...]          what a run has to do again when its recorder couldn't see settings: {app: [functions that stored something or offered Undo on macOS]}, for farm.py's ONLY=FILE
    safe.py again TAG               only what was "not measured" in that run
    safe.py ruler                   macOS against itself: how often it fails its own second number
    safe.py toy FOLDER              the same with faults in a running program: what safe_toy.sh made (parallel/bare, 20 s)
    safe.py reach                   how much there is to save and undo in the recordings at all
    BLIND lists stay shut (against.py).

First number: functions.py's, untouched. Second: of the functions after which macOS had stored something of the person's or offered to undo it, how many are the same here and did that as well.
"Nothing to save or undo" is told apart and never counts for the second. So does what functions.py leaves out as "quiet on macOS" but which stored something: it is IN the second number, since a switch that stores and shows nothing else is what a person loses.

What a function owes, from macOS's recording:
  saved     each key of the app's settings that changed, and to which value (setting, setting gone). Not counted: what the system keeps for itself (its colour, font and file panels, Sparkle's dates).
  layout    window places, splitters, columns: noted apart, since values depend on the screen
  undo      Undo is offered under a new name, or for the first time
Verdicts: safe; not saved; wrong value; no undo; undo by another name; undo doesn't bring it back; not measured (a recorder that can't see settings: no failure, no success); unclear (the value was there already, or can't be compared, e.g. a date); or what functions.py says when the function itself fails.

What it can't see, because the recorder on BOTH sides doesn't write it (mac-suite/suite/explore.h):
  1. whether Undo works, unless both sides were recorded with EXPLORE_UNDO=1. Else it sees only that Undo is offered
  2. whether the setting is still there after a new start. It asks the running app. Needed: end the app, read its settings from the disk, start it, look at the same control
  3. whether a document is saved, and what stands in the file. Needed: the files in the app's folder before and after, by a sum, and the text of the small ones
  4. settings kept elsewhere: another domain, an app group, a database, a file, the keychain
  5. how steady macOS is with itself: no app has been recorded twice with its functions"""
import collections, copy, json, os, re, sys, tarfile, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]; sys.dont_write_bytecode = True
import against, farm
import functions as fn

SYSTEM = re.compile(r"^(?:NSColor|NSFontPanel|NSNavPanel|NSNavLast|NSOSPLast|NSToolbar Configuration com\.apple\.|NSSpell|NSSplitView Subview Frames NSColorPanel|NSWindow Frame (?:NSColorPanel|NSFontPanel|NSSpell|NSNav|com\.apple\.|PM|Print)|SULast|SUHasLaunched|SUUpdateGroup|Apple[A-Z]|NSLinguistic|NSPrint|PMPrinting|WebKit|NSTreatUnknown|NSStatusItem (?:Preferred|Visible))")
LAYOUT = re.compile(r"^(?:NSWindow Frame|NSSplitView|NSTableView|NSOutlineView|NSToolbar Configuration|NSStatusItem|NSBrowser)|AutosaveName$|(?:window|Window)(?:Frame|Size|Origin|Rect)")
CHANGING = re.compile(r"\d{4}-\d\d-\d\d[ T]\d\d:\d\d:\d\d(?: ?[+-]\d{4}| UTC|Z)?|[0-9A-Fa-f]{8}-(?:[0-9A-Fa-f]{4}-){3}[0-9A-Fa-f]{12}|0x[0-9a-f]+|/(?:Users|private|var|tmp|home)/\S*|\b1[67]\d{8}(?:\.\d+)?\b|\b8[0-3]\d{7}(?:\.\d+)?\b")
OPAQUE = re.compile(r"\{length = \d+|^<[0-9a-f ]+>?|bplist|^\{\(?$")
PASSED = {"same", "quiet on macOS"}


def value(text):
    """(the value as it can be compared, whether something was taken out of it)"""
    t = re.sub(r"\s+", " ", str(text)).strip(); u = CHANGING.sub("<changes>", t)
    try: u = f"{float(u):g}"
    except ValueError: pass
    return u, "<changes>" in u or bool(OPAQUE.search(t))


def stored(f):
    """{key: value, None when it is taken away} of what is the app's, and the same for the layout"""
    own, layout = {}, {}
    for d in f.get("did") or []:
        if d[0] not in ("setting", "setting gone") or SYSTEM.search(str(d[1])): continue
        (layout if LAYOUT.search(str(d[1])) else own)[str(d[1])] = None if d[0] == "setting gone" else str(d[2]) if len(d) > 2 else ""
    return own, layout


def undo(f):
    """The name under which Undo is offered now, if this function changed that; "" is Undo without a name"""
    return next((str(d[1]) for d in f.get("did") or [] if d[0] == "undo" and d[1] != "-"), None)


def comes_back(there, here):
    """What is still different after Undo (and after Redo) here and wasn't on macOS; None: one of the recorders didn't try (EXPLORE_UNDO=1)"""
    if "undone" not in there or "undone" not in here: return None
    left = lambda f, k: {x for x in fn.facts({"did": f.get(k) or []})[0] if x[0] in ("says", "value", "+", "rows", "mark", "shows")}
    out = [f"after {'Undo' if k == 'undone' else 'Redo'}: {' '.join(x)}" for k in ("undone", "redone") for x in sorted(left(here, k) - left(there, k))]
    return out + [f"{k}: {here[k]}" for k in ("undo raises", "redo raises") if k in here and k not in there]


def judge(there, here, line, before, sees=True):
    """sees: this run's recorder has shown that it sees settings ("settings seen"). before: what the settings of this run were told to be until now, key: value"""
    want, layout = stored(there); name = undo(there); out = {"name": line["name"], "first": line["verdict"], "owes": sorted(want), "undo": name, "layout": len(layout), "lost": []}
    if not want and name is None: return {**out, "safe": "nothing to save or undo"}
    if line["verdict"] not in PASSED: return {**out, "safe": "fails itself"}
    got, _ = stored(here); marks = []
    if want and not sees: marks.append("not measured"); out["lost"].append("the recorder didn't show that it can see settings"); want = {}
    for k, v in want.items():
        if k not in got:
            there_already = k in before and (before[k] is None) == (v is None) and (v is None or value(before[k])[0] == value(v)[0])
            marks.append("unclear" if there_already else "not saved"); out["lost"].append(f"{k}: {'was there already' if there_already else 'not stored'}"); continue
        if (v is None) != (got[k] is None): marks.append("wrong value"); out["lost"].append(f"{k}: {got[k]} instead of {v}"); continue
        if v is None: continue
        (a, loose), (b, _) = value(v), value(got[k])
        if a != b: marks.append("unclear" if loose else "wrong value"); out["lost"].append(f"{k}: {got[k][:60]} instead of {v[:60]}")
    nameless = name is not None and name != "" and undo(here) == ""  # it can be undone, and the menu says only "Undo": told apart, no loss of work
    if name is not None and not nameless and (mine := undo(here)) != name: marks.append("no undo" if mine is None else "undo by another name"); out["lost"].append(f"Undo {name!r}: " + ("not offered" if mine is None else repr(mine)))
    elif name is not None and (left := comes_back(there, here)): marks.append("undo doesn't bring it back"); out["lost"] += left[:6]
    return {**out, "undo has no name": nameless, "undo tried": "undone" in there and "undone" in here, "safe": next((m for m in ("not saved", "wrong value", "no undo", "undo doesn't bring it back", "undo by another name", "not measured", "unclear") if m in marks), "safe")}


def app(there, here, sees=None):
    if sees is None: sees = here is there or ((here.get("use") or {}).get("explored") or {}).get("settings seen") in ("yes", "nothing is kept")
    every = fn.compare(there, here); lines = {l["name"]: l for l in every if l.get("how") != "eye"}; ours = {}; known, told = {}, {}
    for g in fn.functions(here):
        ours.setdefault(g["name"], g); told[g["name"]] = dict(known); known.update({k: v for part in stored(g) for k, v in part.items()})
    out = []
    for f in fn.functions(there):
        l = lines.pop(fn.name_of(f), None)
        if l is None:  # functions.py drops a function that is missing here and showed nothing on macOS: what it stored is lost all the same
            if f.get("held") or f.get("ended") is not None or not (stored(f)[0] or undo(f) is not None) or f.get("behind") and not f.get("did"): continue
            l = {"name": fn.name_of(f), "verdict": "not found", "panel": fn.inside(f, fn.panels(there))}
        if l.get("panel"): continue
        out.append(judge(f, ours.get(l.get("ours"), {}), l, told.get(l.get("ours"), {}), sees))
    # what is left is in the first number as functions.py has it: labels clicked by eye, and ways that macOS walked twice
    return out + [{"name": l["name"], "first": l["verdict"], "owes": [], "undo": None, "layout": 0, "lost": [], "safe": "nothing to save or undo"} for l in every if not l.get("panel") and (l.get("how") == "eye" or l["name"] in lines)]


def count(rows):
    """Both numbers from the rows of some apps"""
    whole = [r for some in rows.values() for r in some]; every = [r for r in whole if r["safe"] != "not measured"]; does = [r for r in whole if r["first"] not in ("quiet on macOS", "not found")]; owes = [r for r in every if r["safe"] != "nothing to save or undo"]
    c = collections.Counter(r["safe"] for r in owes); reached = [r for r in owes if r["safe"] != "fails itself"]
    return {"first": [sum(r["first"] == "same" for r in does), len(does)], "second": [c["safe"], len(owes)], "second, of those that work themselves": [c["safe"], len(reached)], "not measured": len(whole) - len(every), "nothing to save or undo": len(every) - len(owes), "of them the same": sum(r["first"] == "same" and r["safe"] == "nothing to save or undo" for r in every),
            "verdicts": dict(c.most_common()), "has to save": sum(bool(r["owes"]) for r in owes), "has to be undoable": sum(r["undo"] is not None for r in owes), "undo has no name": sum(bool(r.get("undo has no name")) for r in owes), "undo really tried": sum(bool(r.get("undo tried")) for r in owes), "layout noted": sum(bool(r["layout"]) for r in every)}


share = lambda p: f"{p[0]} of {p[1]}" + (f" ({100 * p[0] / p[1]:.1f} %)" if p[1] else "")


def run(tag, apps=()):
    folder = Path(os.environ.get("LAB", "/srv/lab")) / "farm/results" / tag; pack = HERE / "results" / f"{tag}.tar.xz"; box = None
    if not folder.is_dir():
        if not pack.exists(): sys.exit(f"no run {tag}: neither {folder} nor {pack}")
        box = tempfile.TemporaryDirectory()
        with tarfile.open(pack) as t: t.extractall(box.name, filter="data")
        folder = Path(box.name) / tag
    mac, looked = against.genuine(), {}
    for p in sorted(folder.glob("*.json")):
        if p.stem == "run" or p.stem not in mac or apps and p.stem not in apps or not fn.functions(mac[p.stem]) and not ((mac[p.stem].get("use") or {}).get("eye") or {}).get("clicks"): continue
        here = json.loads(p.read_text())
        if farm.grade(here)[0] == "none": continue
        looked[p.stem] = here
    if not any(fn.functions(r) for r in looked.values()): return {}, sorted(looked)  # a run without the explorer: no number, not a zero. In a run with it, an app that never got to its functions counts as functions.py has it
    return {k: app(mac[k], r) for k, r in looked.items()}, []


# ---- faults planted into macOS's own recordings ----

def fault(kind):
    def change(f):
        did = f.get("did") or []
        if kind == "saves nothing": f["did"] = [d for d in did if d[0] not in ("setting", "setting gone")]
        elif kind == "forgets undo": f["did"] = [d for d in did if d[0] != "undo"]
        elif kind == "saves a wrong value": f["did"] = [[d[0], d[1], "1" if str(d[2]) == "0" else "0" if str(d[2]) == "1" else "wrong " + str(d[2])] if d[0] == "setting" and len(d) > 2 else d for d in did]
        elif kind == "saves under another key": f["did"] = [[d[0], "x" + str(d[1]), *d[2:]] if d[0] in ("setting", "setting gone") else d for d in did]
        elif kind == "saves the value before": f["did"] = [[d[0], d[1], change.last.get(d[1], "")] if d[0] == "setting" and (change.now.__setitem__(d[1], d[2]) or True) else d for d in did]; change.last.update(change.now)
        elif kind == "every undo has one name": f["did"] = [[d[0], "Undo"] if d[0] == "undo" and d[1] != "-" else d for d in did]
        elif kind == "does nothing at all": f["did"] = []
        elif kind == "forgets one setting in five": f["did"] = [d for d in did if d[0] != "setting" or sum(map(ord, str(d[1]))) % 5]
    change.last, change.now = {}, {}; return change


PLANTS = ("saves nothing", "forgets one setting in five", "saves a wrong value", "saves the value before", "saves under another key", "forgets undo", "every undo has one name", "does nothing at all")


def planted(apps):
    mac = {k: v for k, v in against.genuine().items() if fn.functions(v) and (not apps or k in apps)}; out = {"as recorded": count({k: app(v, v) for k, v in mac.items()})}
    for kind in PLANTS:
        rows = {}
        for k, v in mac.items():
            here = {**v, "use": {**v["use"], "explored": {**v["use"]["explored"], "functions": copy.deepcopy(fn.functions(v))}}}; change = fault(kind)
            for f in fn.functions(here): change(f)
            rows[k] = app(v, here, True)
        out[kind] = count(rows)
    empty = {}  # nothing happened on both sides
    for k, v in mac.items():
        quiet = {**v, "use": {**v["use"], "explored": {**v["use"]["explored"], "functions": [{**f, "did": []} for f in fn.functions(v)]}}}; empty[k] = app(quiet, quiet, True)
    out["both do nothing"] = count(empty); return out


def main(argv):
    to = None
    if "--json" in argv: i = argv.index("--json"); to = argv[i + 1]; del argv[i:i + 2]
    what, apps = argv[0], argv[1:]
    if what == "planted":
        out = planted(apps); print(f"{'planted':30} {'first number':24} second number")
        for k, c in out.items(): print(f"{k:30} {share(c['first']):24} {share(c['second'])}   " + ", ".join(f"{n} {v}" for v, n in c["verdicts"].items() if v != "safe"))
    elif what == "ruler":  # macOS against itself, from second recordings (farm/results/mac-again-*.tar.xz)
        mac, rows = against.genuine(), {}
        for pack in sorted((HERE / "results").glob("mac-again-*.tar.xz")):
            with tarfile.open(pack) as t:
                for m in t:
                    if m.name.endswith(".json") and Path(m.name).stem in mac: rows[Path(m.name).stem] = app(mac[Path(m.name).stem], json.loads(re.sub(r'\\(?:(["\\/bfnrt]|u[0-9a-fA-F]{4})|)', lambda e: e[0] if e[1] else r"\\", t.extractfile(m).read().decode())), True)  # a lone backslash, as in against.genuine
        out = {k: count({k: r}) for k, r in rows.items()}
        for k, c in out.items(): print(f"{k:20} first {share(c['first']):22} second {share(c['second']):22} {c['verdicts']}")
        for k, some in rows.items():
            for r in some:
                if r["lost"]: print(f"  {k}: {r['safe']}: {r['name'][-90:]}: {r['lost'][0][:120]}")
    elif what == "again" and len(apps) == 1 and ((HERE / "results" / f"{apps[0]}.tar.xz").exists()):
        rows, _ = run(apps[0]); out = {k: sorted({r["name"] for r in some if r["safe"] == "not measured"}) for k, some in rows.items()}; print(json.dumps({k: v for k, v in out.items() if v}))
    elif what == "again":
        out = {k: sorted({r["name"] for r in app(v, v) if r["safe"] != "nothing to save or undo"}) for k, v in against.genuine().items() if fn.functions(v) and (not apps or k in apps)}; print(json.dumps({k: v for k, v in out.items() if v}))
    elif what == "toy":  # apps[0]: a folder with a folder for each run of safe_toy.m, each with explored.jsonl; "good" is held against the others
        def read(d):
            e = {"functions": []}
            for l in (json.loads(x) for x in (d / "explored.jsonl").read_text().splitlines()): e["functions"].append(l) if "name" in l else e.update({k: v for k, v in l.items() if k in ("settings seen", "menus", "end")})
            return {"use": {"explored": e}}
        good, out = read(Path(apps[0]) / "good"), {}
        for d in sorted(Path(apps[0]).iterdir()):
            if (d / "explored.jsonl").exists(): r = {d.name: app(good, read(d))}; out[d.name] = count(r); print(f"{d.name:12} first {share(out[d.name]['first']):20} second {share(out[d.name]['second']):20} {out[d.name]['verdicts']}")
    elif what == "reach":
        mac = {k: v for k, v in against.genuine().items() if fn.functions(v)}; rows = {k: app(v, v) for k, v in mac.items()}; out = count(rows); out["apps"] = len(rows); out["apps with something to save"] = sum(any(r["owes"] for r in x) for x in rows.values()); out["apps with something to undo"] = sum(any(r["undo"] is not None for r in x) for x in rows.values()); print(json.dumps(out, indent=1))
    else:
        rows, without = run(what, apps); c = count(rows); out = {"tag": what, "apps": len(rows), "without functions": without, **c, "by app": {k: {**count({k: r}), "rows": r} for k, r in rows.items()}}
        if apps:
            for k, some in rows.items():
                for r in some:
                    if r["safe"] != "nothing to save or undo": print(f"{k}  {r['safe']:>20}  {r['first']:>14}  {r['name'][:110]}" + "".join(f"\n{'':24}{x}" for x in r["lost"]))
        print(f"{what}: {len(rows)} apps" + (f"; {len(without)} more were run without trying their functions and have no number" if without else ""))
        print(f"  first number, the same as on macOS:                      {share(c['first'])}\n  second number, the same, and saved and undoable:         {share(c['second'])}\n    of those whose function itself works:                  {share(c['second, of those that work themselves'])}\n  nothing to save or undo, in neither share of the second: {c['nothing to save or undo']}\n  not measured (the recorder can't see settings there): {c['not measured']}\n  Undo was really tried, not only offered, in:             {c['undo really tried']} of {c['has to be undoable']}; offered without its name in {c['undo has no name']}")
        if c["not measured"]: print(f"  THE SECOND NUMBER IS A RANGE HERE: only functions that work themselves can be \"not measured\", so it is between {share([c['second'][0], c['second'][1] + c['not measured']])} and {share([c['second'][0] + c['not measured'], c['second'][1] + c['not measured']])}. `safe.py again {what}` names what to run again")
        for k, v in c["verdicts"].items(): print(f"    {v:5} {k}")
        for k, some in sorted(rows.items()): d = count({k: some}); print(f"  {k:28} first {share(d['first']):20} second {share(d['second'])}")
    if to: Path(to).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__": main(sys.argv[1:] or sys.exit(__doc__))
