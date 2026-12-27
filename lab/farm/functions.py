#!/usr/bin/env python3
"""functions.py: does every function of an app do in Darling what it does on a genuine macOS?

    functions.py TAG [APP...]     all apps of a run: how many of their functions do the same, and the causes that the others share, by how many functions and apps they stand in the way of.
                                  With APP: every function of these apps, side by side
    functions.py again TAG        what farm.py needs to look at the failing functions only: APP and their names, as JSON (EXPLORE_ONLY)

The explorer (mac-suite/suite/explore.h) tried each function on both systems in the same way and wrote down what it changed. A function here is one button, menu item, choice, tab, field or row, or one label that was clicked by eye.
What counts is what a user has from it: the window that comes, the words that change, what is copied, opened, saved in the settings or taken back. REFERENCE=FOLDER: recordings of macOS that aren't packed yet."""
import collections, difflib, json, os, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
sys.dont_write_bytecode = True
import against
import farm

LAB = Path(os.environ.get("LAB", "/srv/lab"))
SHOW = int(os.environ.get("SHOW", "40"))
tidy = lambda s: re.sub(r"\s+", " ", str(s or "")).strip()
STRIP = {22, 44}  # the height of the menu strip that Darling's front window carries: it comes and goes with the front window


def name_of(function):
    """The way to it without what the two systems call differently: an alert's buttons answer to another method, and so do SwiftUI's switches, fields and menu items"""
    return re.sub(r" \[(?:_alertButton:|buttonPressed:|_toolbarItemAction:|_chooseToolbarItem:|canelButtonClicked:|cancelButtonClicked:|_forwardingAction:|pdfButtonClicked:|toggleStateChanged:|isOnChanged:|controlActionWithSender:|submit:|performHandler|menuAction:)\]", "", function["name"])


LEAF = re.compile(r"^(?:window '(?P<window>.*?)' > )?(?P<kind>menu|right click on \w+|[a-z]+(?: row \d+| \d+)?)(?: '(?P<label>.*?)'| (?P<path>.+?))?(?: \[(?P<action>[^\[\]]*)\])?$", re.S)


def leaf(step):
    """What the last step of a way is, in parts: window, kind, label or menu path, action, which of several"""
    step, _, nth = step.partition(" #") if re.search(r" #\d+$", step) and not step.startswith("menu") else (step, "", "")
    m = LEAF.match(step)
    return {**{k: re.sub(r"\s+", " ", v or "").strip() for k, v in m.groupdict().items()}, "nth": nth} if m else {"window": "", "kind": step, "label": "", "path": "", "action": "", "nth": ""}


plain_title = lambda t: re.sub(r"\s*\d+$", "", t.lower()).strip()
alike = lambda a, b: 1.0 if a == b else difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()


def close(a, b):
    """How surely two steps are the same thing on both systems, 0 to 1"""
    if a["kind"] != b["kind"]: return 0
    if a["window"] != b["window"] and plain_title(a["window"]) != plain_title(b["window"]) and (a["window"] and b["window"] or a["kind"] == "menu"): return 0
    label = alike(a["label"] or a["path"].split(" > ")[-1], b["label"] or b["path"].split(" > ")[-1])
    if a["action"] == b["action"] and a["action"] and label > 0.3: return 0.5 + label / 2 - 0.05 * (a["nth"] != b["nth"])
    return 0.4 + label / 2 - 0.05 * (a["nth"] != b["nth"]) if label > 0.8 and (a["label"] or a["path"] or a["action"] == b["action"]) else 0


# ---- what a function did, as facts that can be held against each other ----

def panel(kind):
    k = against.plain(kind)
    if re.search(r"AlertPanel", k): return "an alert"
    if re.search(r"SavePanel|OpenPanel", k): return "a file panel"
    if re.search(r"Popover", k): return "a popover"
    return ""


def of_the_system(come):
    """The panel that the system itself brings, the same one for every app, or "": what an app does ends with bringing it. ["window comes", title, class, size, contents]"""
    kind, contents = against.plain(come[2]), come[4]
    if m := re.search(r"NS(Color|Font|Spelling|Typography|Substitutions)Panel$", kind): return {"Color": "the colour panel", "Font": "the font panel", "Spelling": "the spelling panel"}.get(m[1], f"the {m[1].lower()} panel")
    if re.search(r"PrintDialog|PrintPanel", kind) or "stepper 'copies'" in contents: return "the print panel"
    if re.search(r"PageLayout", kind): return "the page setup"
    if kind == "NSPanel" and come[1] == "Substitutions": return "the substitutions panel"
    if kind == "NSPanel" and come[1] == "Spelling and Grammar": return "the spelling panel"
    return panel(come[2]) if re.search(r"SavePanel|OpenPanel", kind) else ""


def panels(seen):
    """The titles of the system's panels that came up in an app"""
    return {tidy(d[1]) for f in functions(seen) for d in f.get("did") or [] if d[0] == "window comes" and of_the_system(d)}


def inside(function, titles):
    """Is this something in one of the system's own panels, which says how alike the panels are and nothing about the app? What closes one is the app's: it gets the answer."""
    steps = [leaf(s)["window"] for s in name_of(function).split(" / ")]
    if not any(tidy(w) in titles for w in steps if w): return False
    return tidy(steps[-1]) not in titles or not any(d[0] in ("window goes", "copied") for d in function.get("did") or [])


def alerts(fact):
    """Darling's alerts are plain panels: known by their buttons and texts, no title"""
    return not fact[1] and fact[2] == "NSPanel" and any(t.startswith("button '") for t in fact[4])


def words(contents):
    """What can be read in a window: the texts, without the kinds of the things that show them"""
    out = set()
    for c in contents:
        if m := re.match(r"(\w[\w ]*?) '(.*)'( off)?$", c, re.S):
            if m[1] != "picture" and tidy(m[2]): out.add(tidy(m[2])[:80])
    return out


def facts(function):
    """(what counts, what is noted besides): each a set of facts"""
    main, more = set(), set()
    for d in function.get("did") or []:
        kind, rest = d[0], d[1:]
        if kind == "window comes":
            if re.search(r"Transition|TextFinderOverlay|AccessoryViewWindow|GlassEffect|ToolTip", rest[1]): continue
            theirs = of_the_system(d)
            what = theirs or panel(rest[1]) or ("an alert" if alerts(d) else "")
            main.add(("window", what or tidy(rest[0]) or "without a name"))
            if not theirs: main |= {("shows", w) for w in words(rest[3]) if w != tidy(rest[0])}
        elif kind == "window goes":
            if not re.search(r"Transition|TextFinderOverlay|AccessoryViewWindow", rest[1]): main.add(("window goes", ""))
        elif kind == "text":
            main.add(("says", tidy(rest[1])[:80]))
        elif kind == "value":
            v = rest[1]
            if not re.match(r"table|outline", rest[0]) or v not in (-1, None): main.add(("value", re.sub(r" '.*", "", rest[0], flags=re.S) + f" {round(v) if isinstance(v, (int, float)) else tidy(v)[:40]}"))
        elif kind in ("+", "-"):
            if m := re.match(r"(\w[\w ]*?) '(.*)'( off)?$", rest[0], re.S):
                if tidy(m[2]) and m[1] != "picture": (main if kind == "+" else more).add((kind, tidy(m[2])[:80]))
                else: more.add((kind, m[1]))
        elif kind == "rows": main.add(("rows", str(rest[-1])))
        elif kind == "full": main.add(("fills the screen" if rest[-1] else "leaves the full screen", ""))
        elif kind == "copied": main.add(("copied", tidy(rest[0])[:120]))
        elif kind == "outside":
            if rest[0] in ("no menu", "is off now", "is gone now") or rest[0].startswith("under it lies"): more.add((rest[0], ""))
            else: main.add(("outside", re.sub(r"0x[0-9a-f]+", "", tidy(rest[0]))[:140]))
        elif kind == "size": more.add(("size", ""))
        elif kind == "mark": main.add(("mark", f"{tidy(rest[0]).split(' > ')[-1]} {rest[1]}"))
        elif kind == "setting": more.add(("setting", tidy(rest[0])))
        elif kind in ("menu on", "menu off", "menu says", "undo", "title", "small"): more.add((kind, tidy(rest[0]).split(" > ")[-1]))
    if function.get("how") == "resize" and ("size", "") in more: main.add(("size", ""))
    if function.get("exception"): main.add(("exception", ""))
    return main, more


def like(a, b):
    if a[0] == b[0] == "value" and (x := re.fullmatch(r"slider (-?\d+)", a[1])) and (y := re.fullmatch(r"slider (-?\d+)", b[1])): return abs(int(x[1]) - int(y[1])) <= max(1, abs(int(x[1])) // 100)  # a pixel more or less
    return a == b or a[0] == b[0] and (a[0] in ("says", "shows", "copied", "outside", "+") and difflib.SequenceMatcher(None, a[1], b[1], autojunk=False).ratio() > 0.85)


ESSENTIAL = {"window", "window goes", "outside", "copied", "fills the screen", "leaves the full screen", "size", "exception"}  # one of these missing, and the function isn't the same whatever else is


def share(want, got):
    """How much of what a function does on macOS it does here, and what is missing"""
    got = set(got)
    lost = [w for w in sorted(want) if w not in got and not any(like(w, g) for g in got)]
    # words that come in another way count too: a text that changed and a text that is new are one thing to the eye
    seen = {g[1] for g in got if g[0] in ("says", "shows", "+")}
    lost = [w for w in lost if not (w[0] in ("says", "shows", "+") and w[1] in seen)]
    return 1 - len(lost) / len(want) if want else 1.0, lost


# ---- why ----

MARK = re.compile(r"^WITNESS does (.*)$", re.M)


def cut(log):
    """{function: what the app and the witness said while it ran}"""
    out, marks = {}, list(MARK.finditer(log or ""))
    for m, after in zip(marks, [*marks[1:], None]):
        out.setdefault(m[1].strip(), log[m.end():after.start() if after else len(log)][:6000])
    return out


EVIDENCE = [
    (re.compile(r"Darling doesn't have this function yet: (\S+)"), "lacks the function {0}"),
    (re.compile(r"WITNESS exception ([^:\n]*): ([^\n]{0,160})"), "raises {0}: {1}"),
    (re.compile(r"unrecognized selector[^\n]*?([+-]\[[^\]]+\])"), "lacks {0}"),
    (re.compile(r"([+-]\[[\w ().:$]+\])[^\n]{0,40}(?:unimplemented|not implemented|is a stub)", re.I), "does nothing in {0}"),
    (re.compile(r"(?:unimplemented|not implemented|STUB)[^\n]{0,30}?([+-]\[[^\]\n]+\]|\w{6,})", re.I), "does nothing in {0}"),
    (re.compile(r"Fatal error: ([^\n]{0,160})"), "Swift stops: {0}"),
    (re.compile(r"WITNESS hollow ([+-]?\[?[^\n\]]+\]?)"), "calls {0}, which does nothing"),
    (re.compile(r"WITNESS error (\S+ -?\d+) by ([^\n<]{0,120})"), "gets the error {0} from {1}"),
]
CRASH = re.compile(r"WITNESS (?:fault|crash|signal)[^\n]*|(?:SIGSEGV|SIGBUS|SIGABRT|SIGTRAP|SIGILL)[^\n]*")
neat = lambda s: re.sub(r"0x[0-9a-f]+|\d{4,}", "N", s)[:170].strip()


def place(stack):
    """The first place of a stack that isn't the way things always end or wait"""
    for step in re.split(r"\s*<\s*", stack or ""):
        if step and not re.search(r"witness|libsystem_(?:kernel|platform|pthread)|dyld|_sigtramp|\bmach_msg|__CFRunLoop|abort|libc\+\+abi|__exceptionPreprocess|objc_exception_throw|^\s*WITNESS", step): return re.sub(r"\+0x[0-9a-f]+", "", step).strip()[:140]
    return re.sub(r"\+0x[0-9a-f]+", "", (stack or "").split("<")[0]).strip()[:140]


def why(verdict, there, here, said, lost):
    """The likeliest cause of a function that fails, in words that are the same for the same cause"""
    if verdict == "ends the app":
        crash = CRASH.search(said or "")
        for rule, text in EVIDENCE[:6]:
            if m := rule.search(said or ""): return "ends the app: " + neat(text.format(*m.groups()))
        return "ends the app" + (": " + neat(place(said[crash.start():crash.start() + 1500])) if crash else f": {here.get('ended')}")
    if verdict == "hangs": return "hangs in " + neat(place(here.get("held")))
    if verdict == "missing":
        how = there.get("how")
        if how == "menu": return f"no such menu item: {re.sub(r'.* > ', '', re.sub(r' \[[^]]*\]$', '', there['name']))[:40]} [{(re.findall(r'\[([^][]*)\]$', there['name']) or [''])[0]}]"
        return f"not there: {how} " + re.sub(r".*(?: > |/ )", "", there["name"])[:60]
    if verdict == "off": return "is off: " + (re.findall(r"\[([^][]*)\]$", there["name"]) or [there["name"][-40:]])[0]
    for rule, text in EVIDENCE:
        if m := rule.search(said or ""): return neat(text.format(*m.groups()))
    kinds = collections.Counter(k for k, _ in lost)
    first = next((x for x in lost if x[0] == "window"), None) or (lost or [("nothing", "")])[0]
    what = {"window": f"no window: {first[1] if first[1] in ('an alert', 'a popover') or re.match(r"(?:a file|the .*) panel$|the page setup$", first[1]) else 'one of its own'}", "says": "a text doesn't change", "shows": "a window shows less", "+": "nothing new appears", "value": "a control keeps its value",
            "outside": "nothing goes out", "copied": "nothing is copied", "mark": "no tick in the menu", "exception": "no exception as on macOS", "size": "keeps its size", "fills the screen": "doesn't fill the screen", "rows": "the rows stay"}.get(first[0], first[0])
    kind = re.sub(r"\d+|'.*", "", re.sub(r".*(?: > |/ )", "", there["name"])).strip().split(" ")[0]
    return f"{what} ({there.get('how')}" + (f" {kind}" if there.get("how") not in ("menu", "resize", "close") else "") + ")"


# ---- one app ----

def functions(seen): return ((seen.get("use") or {}).get("explored") or {}).get("functions") or []


def whole(seen): return ((seen.get("use") or {}).get("explored") or {}).get("end") == "all"


def compare(there, here):
    """[{"name", "verdict", "mac", "here", "lost", "cause", "by"}] for every function that does something on macOS"""
    ours, used = [], set()
    for f in functions(here):
        steps = name_of(f).split(" / ")
        ours.append((" / ".join(steps[:-1]), leaf(steps[-1]), f))
    titles = panels(there)
    menus = {m["name"]: m for m in ((here.get("use") or {}).get("explored") or {}).get("menus") or []}
    said, out, failed, way = cut(here.get("log")), [], [], {"": ""}  # way: a macOS way -> the same one here

    def partner(f, name):
        steps = name.split(" / ")
        over, last = " / ".join(steps[:-1]), leaf(steps[-1])
        best = (0, None, None)
        if over in way:
            for k, (up, l, g) in enumerate(ours):
                if k in used or up != way[over]: continue
                c = close(last, l)
                if not c and last["kind"] == l["kind"] == "menu" and f.get("at") == g.get("at") and last["action"] == l["action"]: c = 0.6  # at the same place, with another name
                if c > best[0]: best = (c, k, g)
        if best[0] < 0.55 and last["window"]:  # the same window, reached in another way
            for k, (up, l, g) in enumerate(ours):
                if k not in used and l["window"] and (c := close(last, l) - 0.1) > best[0]: best = (c, k, g)
        if best[0] < 0.55: return None
        used.add(best[1])
        way[name] = name_of(best[2])
        return best[2]

    for f in functions(there):
        name = name_of(f)
        if "_handleSegmentedControlClick" in name or f.get("behind") and not f.get("did"): continue
        if f.get("held") or f.get("ended") is not None: continue  # it hangs or ends on macOS too: nothing to hold against
        want, _ = facts(f)
        g = partner(f, name)
        line = {"name": name, "mac": sorted(want), "here": [], "lost": [], "how": f.get("how"), "panel": inside(f, titles)}
        parent = next((p for p in failed if name.startswith(p["name"] + " / ")), None)
        if g is None:
            if not want: continue  # nobody misses what does nothing
            item = menus.get(f["name"][5:].rsplit(" [", 1)[0]) if f.get("how") == "menu" else None
            if parent: line |= {"verdict": "behind another", "by": parent["name"], "cause": parent["cause"]}
            elif item and not item["on"]: line |= {"verdict": "off"}
            elif item or not whole(here) and f.get("how") != "menu": line |= {"verdict": "not reached"}
            else: line |= {"verdict": "missing"}
            if line["verdict"] in ("off", "missing"): line["cause"] = why(line["verdict"], f, {}, "", [])
        else:
            got, _ = facts(g)
            line |= {"here": sorted(got), "ours": g["name"]}
            text = said.get(g["name"], "")
            odd = [x for x in got if x[0] == "window" and x not in want and x[1] == "an alert"]
            if g.get("ended") is not None: line["verdict"] = "ends the app"
            elif g.get("held"): line["verdict"] = "hangs"
            elif g.get("exception") and not f.get("exception"): line["verdict"] = "raises"
            elif odd: line["verdict"] = "complains"
            else:
                part, lost = share(want, got)
                line["lost"] = lost
                line["verdict"] = "quiet on macOS" if not want else "same" if part >= 0.8 and not any(k in ESSENTIAL for k, _ in lost) else "nothing" if not got else "partly" if part > 0 else "other"
            if line["verdict"] not in ("same", "quiet on macOS"): line["cause"] = "shows an alert that macOS doesn't: " + neat("; ".join(sorted(v for k, v in got if k == "shows"))) if line["verdict"] == "complains" else why(line["verdict"], f, g, text, line["lost"])
        if line["verdict"] not in ("same", "quiet on macOS", "not reached"): failed.append(line)
        out.append(line)
    return out + eye(there, here)


def eye(there, here):
    """The labels that were clicked by eye"""
    a, b = ((s.get("use") or {}).get("eye") or {} for s in (there, here))
    out = []
    if not a.get("clicks") or not b: return out
    plain = lambda t: re.sub(r"[^a-z0-9\u00c0-\uffff]", "", t.lower())
    near = lambda x, some: any(x == y or difflib.SequenceMatcher(None, x, y, autojunk=False).ratio() > 0.75 for y in some)
    clicks, broken = list(b.get("clicks") or []), None
    for c in a["clicks"]:
        d = next((x for x in clicks if x["label"] == c["label"] or plain(x["label"]) == plain(c["label"])), None) or (clicks[0] if clicks and "not there" in clicks[0] else None)
        if d: clicks.remove(d)
        want = [plain(t) for t in c.get("+", []) if len(plain(t)) > 3]
        does = c["changed"] > 0.004 or c.get("outside") or c.get("windows") or c.get("gone")
        line = {"name": f"by eye: {c['label']}", "how": "eye", "mac": [("shows", t) for t in c.get("+", [])[:6]] + [("outside", t) for t in c.get("outside", [])], "here": [("shows", t) for t in (d or {}).get("+", [])[:6]] + [("outside", t) for t in (d or {}).get("outside", [])], "lost": []}
        if not does: continue
        if d is None: line["verdict"] = "ends the app" if b.get("ended") is not None and not clicks else "not reached"
        elif "not there" in d: line["verdict"] = "behind another" if broken else "missing"
        elif c.get("outside") and not d.get("outside"): line["verdict"] = "nothing"
        elif want:
            got = [plain(t) for t in d.get("+", [])]
            part = sum(near(w, got) for w in want) / len(want)
            line["verdict"] = "same" if part >= 0.5 else "nothing" if d["changed"] <= 0.004 and not d.get("windows") else "partly" if part > 0.2 else "other"
        else: line["verdict"] = "same" if d["changed"] > 0.004 or d.get("outside") or d.get("windows") else "nothing"
        if line["verdict"] not in ("same", "not reached"):
            line["cause"] = broken["cause"] if line["verdict"] == "behind another" else {"missing": "a label isn't there (eye)", "nothing": "a click on what the app draws does nothing (eye)", "ends the app": "ends the app by a click (eye)"}.get(line["verdict"], "a click shows something else (eye)")
            broken = broken or line
        out.append(line)
    return out


GOOD = {"same", "quiet on macOS"}


def table(tag, apps):
    mac, lines, looked = against.genuine(), {}, {}
    for path in sorted((LAB / "farm/results" / tag).glob("*.json")):
        if path.stem not in mac or (apps and path.stem not in apps) or not functions(mac[path.stem]) and not ((mac[path.stem].get("use") or {}).get("eye") or {}).get("clicks"): continue
        here = json.loads(path.read_text())
        if farm.grade(here)[0] == "none": continue  # it never got to a run: not for this processor, or not to be had
        looked[path.stem] = here
        lines[path.stem] = compare(mac[path.stem], here)
    return mac, lines, looked


def main(tag, *apps):
    if tag == "again":
        _, lines, _ = table(apps[0], ())
        print(json.dumps({a: sorted({l["name"] for l in some if l["verdict"] not in GOOD | {"not reached", "behind another"} and l["how"] != "eye"}) for a, some in lines.items()}))
        return
    mac, lines, looked = table(tag, apps)
    if apps:
        for a in apps:
            some = lines.get(a) or []
            print(f"== {a}: {sum(l['verdict'] in GOOD for l in some)} of {len(some)}; the explorer ended with {((looked[a].get('use') or {}).get('explored') or {}).get('end') if a in looked else None!r} here, {((mac[a].get('use') or {}).get('explored') or {}).get('end')!r} on macOS")
            for l in some:
                print(f"{l['verdict']:>16}  {l['name'][:150]}")
                if l["verdict"] not in GOOD:
                    print(f"{'':18}cause: {l.get('cause')}\n{'':18}macOS: {'; '.join(f'{k} {v}'.strip() for k, v in l['mac'])[:300]}\n{'':18}here:  {'; '.join(f'{k} {v}'.strip() for k, v in l['here'])[:300]}")
        return
    panel_lines = [l for some in lines.values() for l in some if l.get("panel") and l["verdict"] != "quiet on macOS"]
    lines = {a: [l for l in some if not l.get("panel")] for a, some in lines.items()}
    does = {a: [l for l in some if l["verdict"] != "quiet on macOS"] for a, some in lines.items()}
    total = sum(map(len, does.values()))
    count = collections.Counter(l["verdict"] for some in does.values() for l in some)
    print(f"{tag}: {len(lines)} apps, {total} functions that do something on macOS: {count['same']} do the same here ({100 * count['same'] / max(total, 1):.1f} %); " + ", ".join(f"{n} {v}" for v, n in count.most_common() if v != "same"))
    print(f"besides, inside the system's own panels (print, colours, fonts, spelling, files), which are the same for every app: {sum(l['verdict'] == 'same' for l in panel_lines)} of {len(panel_lines)}")
    full = [a for a, some in does.items() if some and all(l["verdict"] in GOOD for l in some)]
    print(f"every function the same in {len(full)} apps: {' '.join(full)}")
    causes = collections.defaultdict(lambda: collections.defaultdict(list))
    for a, some in lines.items():
        for l in some:
            if l.get("cause"): causes[l["cause"]][a].append(l)
    print("\ncauses, by how many apps and functions they stand in the way of:")
    for cause, where in sorted(causes.items(), key=lambda x: (-len(x[1]), -sum(map(len, x[1].values())), x[0]))[:SHOW]:
        first = next(iter(where.items()))
        print(f"{len(where):4} apps {sum(map(len, where.values())):5} functions  {cause}\n{'':22}{', '.join(where)[:120]}; {first[0]}: {first[1][0]['name'][:110]}")
    print("\napps:")
    for a, some in sorted(does.items(), key=lambda x: -sum(l["verdict"] == "same" for l in x[1]) / max(len(x[1]), 1)):
        print(f"  {a:28} {sum(l['verdict'] == 'same' for l in some):3} of {len(some):3}  " + ", ".join(f"{n} {v}" for v, n in collections.Counter(l["verdict"] for l in some if l["verdict"] != "same").most_common()))


if __name__ == "__main__": main(*(sys.argv[1:] or sys.exit(__doc__)))
