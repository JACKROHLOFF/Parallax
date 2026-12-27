#!/usr/bin/env python3
"""panel_facts.py: what genuine macOS showed and did in its own panels (spelling, substitutions, colours, About), joined over every recorded app into one table.

    panel_facts.py [FOLDER]            writes panel-facts.json beside this file from FOLDER/unseen-N.tar.xz, explore-1 and macos-*.tar.xz (default: farm/reference). Blind lists (farm/reference/BLIND) stay shut
    panel_facts.py show PANEL [WORD]   what the table says of one panel, short: PANEL is spelling, substitutions, colours or about

The table: {panel: {"apps", "opens": [{"size", "holds", "apps"}], "acts": [{"way", "does", "apps", "of"}]}}. A way is the steps inside the panel; its last step is what was pressed. "does" holds a change
that at least half of the recorded apps saw (with how many), and "sometimes" the rest. "places" are the real positions of every
control: the recorder wrote them down where it had made a panel larger ([x, y from the window's top edge, width, height], and the new size of the content). What only the app around it says (its menus, its undo, its settings, its focus) is left out."""
import collections, io, json, re, sys, tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
FARM = HERE.parents[1] / "farm/reference"
TITLES = {"Spelling and Grammar": "spelling", "Substitutions": "substitutions", "Colors": "colours", "Fonts": "fonts", "Typography": "typography", "Open": "open", "Save": "save"}
APPS = re.compile(r"^(menu (?:on|off|says)|mark|undo|title|setting)$")
squash = lambda s: re.sub(r"\s+", " ", str(s)).strip()


def read(text):
    try: return json.loads(text, strict=False)
    except json.JSONDecodeError: return json.loads(re.sub(r'\\(.)', lambda m: m[0] if m[1] in '"\\/bfnrtu' else "\\\\" + m[1], text), strict=False)  # three recordings hold a lone backslash


def recordings(folder):
    blind = set(re.findall(r"^[\d ]+", (FARM / "BLIND").read_text(), re.M)[0].split())
    for path in sorted(folder.glob("*.tar.xz")):
        if (m := re.fullmatch(r"unseen-(\d+)\.tar\.xz", path.name)) and m[1] in blind: continue
        with tarfile.open(path) as tar:
            for member in tar:
                if member.isfile() and member.name.endswith(".json"): yield path.name.split(".")[0], Path(member.name).stem, read(tar.extractfile(member).read().decode("utf-8", "replace"))


def panel_of(come):
    """["window comes", title, class, size, contents] -> which panel, or None"""
    if come[1] in TITLES and re.search(r"NSColorPanel|NSSpellingPanel|NSFontPanel|NSTypographyPanel|NSOpenPanel|NSSavePanel|^NSPanel$", come[2]): return TITLES[come[1]]
    return None


def step(text):
    """'window 'Colors' > tool 'Pencils' [x:]' -> ('Colors', 'tool 'Pencils' [x:]')"""
    m = re.match(r"window '(.*?)' > (.*)$", text, re.S)
    return (squash(m[1]), squash(m[2])) if m else ("", squash(text))


def change(d):
    """A change as one line, without what differs from run to run"""
    kind = d[0]
    if kind in ("window comes", "window goes"): return f"{kind}: {squash(d[1])} ({re.sub(r'.*?_?(NS[A-Z]\w+)$', r'\1', d[2])})" + (f" {d[3][0]}x{d[3][1]}: " + ", ".join(map(squash, d[4])) if kind == "window comes" and len(d) > 4 else "")
    return f"{kind}: " + " = ".join(re.sub(r"0x[0-9a-f]+", "", squash(x if isinstance(x, str) else json.dumps(x))) for x in d[1:])


def stories(folder):
    """(app, panel, title, size and contents at its opening, [(way, how, changes)]) in the order in which the recorder did it"""
    for name, app, seen in recordings(folder):
        now = {}
        for f in ((seen.get("use") or {}).get("explored") or {}).get("functions") or []:
            did = f.get("did") or []
            for d in did:
                if d[0] == "window comes" and (p := panel_of(d)): now.setdefault(p, [d[3], [squash(x) for x in d[4]], []])
            steps = [step(s) for s in f["name"].split(" / ")]; first = next((i for i, (w, _) in enumerate(steps) if w in TITLES), None)
            if first is None or TITLES[steps[first][0]] not in now: continue
            now[TITLES[steps[first][0]]][2].append((" / ".join((f"window '{w}' > " if w and w not in TITLES else "") + s for w, s in steps[first:]), f.get("how"), [change(d) for d in did if not APPS.match(d[0])]))
        for p, (size, holds, ways) in now.items(): yield app, p, size, holds, ways


def collect(folder):
    opens = collections.defaultdict(lambda: collections.defaultdict(set)); acts = collections.defaultdict(lambda: collections.defaultdict(dict)); apps = collections.defaultdict(set); about = {}; places = collections.defaultdict(list)
    for name, app, seen in recordings(folder):
        for f in ((seen.get("use") or {}).get("explored") or {}).get("functions") or []:
            did = f.get("did") or []
            for d in did:
                if d[0] == "window comes" and (p := panel_of(d)):
                    apps[p].add(app); opens[p][json.dumps([d[3], d[4]], ensure_ascii=False)].add(app)
                if d[0] == "window comes" and "[orderFrontStandardAboutPanel:]" in f["name"].split(" / ")[-1] and re.search(r"^NSPanel$", d[2]) and "picture 'application icon'" in d[4]:
                    apps["about"].add(app); about.setdefault(app, {"size": d[3], "holds": [squash(x) for x in d[4]], "raw": d[4]})
            steps = [step(s) for s in f["name"].split(" / ")]
            first = next((i for i, (w, _) in enumerate(steps) if w in TITLES), None)
            if first is None: continue
            p = TITLES[steps[first][0]]
            if f.get("places") and steps[-1][1] == "resize": places[p].append({"app": app, "now": next((d[2] for d in did if d[0] == "size"), None), "of": f["places"]})
            way = " / ".join((f"window '{w}' > " if w and w not in TITLES else "") + s for w, s in steps[first:])
            acts[p][way].setdefault(app, {"how": f.get("how"), "did": [change(d) for d in did if not APPS.match(d[0])], "off": bool(f.get("exception"))})
    out = {}
    for p in sorted(apps):
        rec = {"apps": len(apps[p])}
        if p == "about": rec["opens"] = [{"app": a, "size": v["size"], "holds": v["raw"]} for a, v in sorted(about.items())]
        else: rec["opens"] = [{"size": (x := json.loads(k))[0], "holds": x[1], "apps": sorted(v)} for k, v in sorted(opens[p].items(), key=lambda kv: (-len(kv[1]), kv[0]))]
        rec["acts"] = []
        for way, by in sorted(acts[p].items(), key=lambda kv: (-len(kv[1]), kv[0])):
            count = collections.Counter(c for one in by.values() for c in dict.fromkeys(one["did"])); n = len(by)
            order = list(dict.fromkeys(c for one in by.values() for c in one["did"]))
            rec["acts"].append({"way": way, "how": next(iter(by.values()))["how"], "of": n, "does": {c: count[c] for c in order if 2 * count[c] >= n}, "sometimes": {c: count[c] for c in order if 2 * count[c] < n}})
        if places.get(p): rec["places"] = places[p]
        out[p] = rec
    return out


def show(panel, word=""):
    t = json.loads((HERE / "panel-facts.json").read_text())[panel]
    print(f"{panel}: {t['apps']} apps")
    for o in t["opens"][:12]: print(" ", o["size"], len(o.get("apps", "x")), " | ".join(map(squash, o["holds"]))[:900])
    for a in t["acts"]:
        if word in a["way"]:
            print(f"{a['of']:3} {a['way'][:200]}")
            for c, n in a["does"].items(): print(f"      {n:3} {c[:420]}")
            if a["sometimes"]: print("      sometimes: " + "; ".join(f"{n} {c[:110]}" for c, n in list(a["sometimes"].items())[:6]))


if __name__ == "__main__":
    if sys.argv[1:2] == ["show"]: show(*sys.argv[2:])
    else:
        table = collect(Path(sys.argv[1]) if sys.argv[1:] else FARM)
        (HERE / "panel-facts.json").write_text(json.dumps(table, ensure_ascii=False, indent=0, sort_keys=True) + "\n")
        for p, t in table.items(): print(f"{p}: {t['apps']} apps, {len(t['opens'])} ways it looked when it opened, {len(t['acts'])} ways used, {sum(a['of'] for a in t['acts'])} times")
