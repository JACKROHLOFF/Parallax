#!/usr/bin/env python3
"""against.py: the same apps on a genuine macOS and in Darling, held against each other. What it answers: what does an app show or do on a Mac that it doesn't in Darling, although nothing ended and nothing complained?

    against.py TAG [APP...]     every difference that more than one app has, by how many apps have it (APPS=1: also those of one app). With APP: everything about these apps

The genuine side is farm/reference/*.tar.xz (reference.py): the same tester pressed the same things there. Compared are the windows and their sizes; every text, control, picture and table row in them; where each control is
and how large; which menu commands are there, are on, and do something; what an item in the menu bar answers. Only the first look at the windows is compared element by element (`tree`), before anything was pressed."""
import collections, json, os, re, statistics, sys, tarfile
from pathlib import Path

LAB, HERE = Path(os.environ.get("LAB", "/srv/lab")), Path(__file__).resolve().parent
CONTROLS = {"button", "field", "popup", "table", "segments", "slider", "switch", "check", "outline", "combo", "search", "text", "label", "control"}


def tried(r):
    """How many functions the explorer tried in a recording"""
    return len(((r.get("use") or {}).get("explored") or {}).get("functions") or [])


def genuine(blind=bool(os.environ.get("BLIND"))):
    """token -> what was seen on macOS; the recording that knows most counts (a file name says nothing about its age: macos-27.3.1 hid the functions of explore-1), of two alike the last. REFERENCE=FOLDER: with the results that lie there, not packed yet, before all others.
    The lists named in reference/BLIND are left out: nobody looks at them before their number is taken, so that it says how unfamiliar apps fare. BLIND=1 takes that number."""
    seen, shut = {}, {f"unseen-{n}" for n in (HERE / "reference/BLIND").read_text().split("#")[0].split()} if not blind else set()
    for pack in sorted((HERE / "reference").glob("*.tar.xz")):
        if pack.name.removesuffix(".tar.xz") in shut: continue
        with tarfile.open(pack) as t:
            for m in t.getmembers():
                if m.name.endswith(".json"):
                    # Taking the home folder out of some recordings left a lone backslash.
                    r = json.loads(re.sub(r'\\(?:(["\\/bfnrt]|u[0-9a-fA-F]{4})|)', lambda e: e[0] if e[1] else r"\\", t.extractfile(m).read().decode()))
                    if not r.get("trouble") and (Path(m.name).stem not in seen or tried(r) >= tried(seen[Path(m.name).stem])):
                        seen[Path(m.name).stem] = r
    for f in sorted(Path(os.environ["REFERENCE"]).glob("*.json")) if os.environ.get("REFERENCE") else []:
        r = json.loads(f.read_text())
        if not r.get("trouble"):
            seen[f.stem] = r
    return seen


def plain(name):
    """A class's own name, without what key-value observing puts before it."""
    return re.sub(r"^\.*(NSKVONotifying_)?", "", name or "?")


def tidy(text):
    return re.sub(r"\s+", " ", text or "").strip()


def shown(tree):
    """The windows with something of the app in them: not the menu bar's copies of its item, nor the ones that macOS lays behind an alert or above a full screen."""
    return [w for w in (tree or {}).get("windows", []) if not re.search(r"StatusBar|_NSGlassEffectWindow|NSToolbarFullScreenWindow", w["class"]) and w["at"][2] > 20 and w["at"][3] > 20]


def bar(e, w):
    """Is it part of the window's title bar? macOS makes that of views, Darling draws it."""
    return bool(re.search(r"_NSTheme\w*Widget|NSTitlebar", e.get("class") or "")) or (tidy(e.get("text")) == tidy(w["title"]) != "" and e.get("kind") == "text" and e["at"][1] - w["at"][1] < 40)


RANK = ["no answer", "nothing happened", "refused", "something changed", "a window with its name", "shown"]


def worse(there, here):
    """Does a document, or typing, come out worse than on macOS? [what]"""
    rank = lambda r: next((k for k, x in enumerate(RANK) if str(r.get("result", "")).startswith(x)), 0)
    out = [f"{there['result'][:60]}, in Darling {here['result'][:60]}"] if "result" in there and "result" in here and rank(here) < rank(there) else []
    return out + [f"{k}: {there[k]}, in Darling {here.get(k)}" for k in ("takes a word", "saves it", "arrives", "copied", "taken back") if there.get(k) is True and here.get(k) is not True and not out]


def pairs(there, here):
    """Windows that are the same one: the same title, else the same place in the order."""
    left, out = list(here), []
    for w in there:
        same = next((o for o in left if tidy(o["title"]) == tidy(w["title"])), None) or (left[0] if len(there) == len(here) == 1 else None)
        if same:
            left.remove(same)
        out.append((w, same))
    return out, left


def key(e):
    """What makes an element the same one on both sides."""
    kind = e.get("kind") or "?"
    if e.get("action"):
        return ("does", e["action"], tidy(e.get("text"))[:40])
    if tidy(e.get("text")):
        return ("says", tidy(e["text"])[:80])
    return (kind, plain(e.get("class"))) if kind in CONTROLS else None


def one(there, here):
    """[(cause, detail)] of one app."""
    out, say = [], lambda cause, detail="": out.append((cause, str(detail)[:150]))
    a, b = there.get("use") or {}, here.get("use") or {}
    tree = b.get("tree") or here.get("tree")
    if tree:
        both, more = pairs(shown(there.get("tree")), shown(tree))
        for w in more:
            say("a window that macOS doesn't show", f"{w['title']!r} {w['class']}")
        for w, o in both:
            if not o:
                say("a window is missing", f"{w['title']!r} {plain(w['class'])} {w['at'][2]}x{w['at'][3]}")
                continue
            dw, dh = o["at"][2] - w["at"][2], o["at"][3] - w["at"][3]
            # The frame around the content is the Linux desktop's: 22 points of title bar here, 28 or 32 on macOS, and 2 at each side of some windows.
            if abs(dw) > 4 or not -12 <= dh <= 4:
                say("a window has another size", f"{w['title']!r} {w['at'][2]}x{w['at'][3]}, in Darling {o['at'][2]}x{o['at'][3]}")
            ours = collections.defaultdict(list)
            for e in o["in"]:
                if k := key(e):
                    ours[k].append(e)
            said = {tidy(e.get("text")) for e in o["in"]}
            for e in w["in"]:
                k = key(e)
                if not k or bar(e, w):
                    continue
                text = tidy(e.get("text"))
                if not ours[k]:
                    if text and text not in said:
                        say(f"a text is missing: {e.get('kind')}", text)
                    elif e.get("action"):
                        say(f"a control is missing: {plain(e['class'])}", f"{e['action']} {text}")
                    elif not text:
                        say(f"an element is missing: {plain(e['class'])}")
                    continue
                f = ours[k].pop(0)
                for what in ("on", "rows", "state"):
                    if what in e and e.get(what) != f.get(what):
                        say(f"{what} differs: {e.get('kind')}", f"{text or e.get('action') or plain(e['class'])}: {e.get(what)}, in Darling {f.get(what)}")
                if e.get("picture") and not f.get("picture"):
                    say(f"a picture is missing: {e.get('kind')}", text or e.get("action"))
                size = [f["at"][i] - e["at"][i] for i in (2, 3)]
                place = [(f["at"][i] - o["at"][i]) - (e["at"][i] - w["at"][i]) for i in (0, 1)]
                name = plain(e.get("class")) if not e.get("class", "").startswith("_T") else e.get("kind")
                if abs(size[1]) > 1:
                    say(f"another height: {name}", f"{size[1]:+d} ({e['at'][3]}, in Darling {f['at'][3]}) {text[:40]}")
                if abs(size[0]) > max(3, e["at"][2] * 0.05):
                    say(f"another width: {name}", f"{size[0]:+d} ({e['at'][2]}, in Darling {f['at'][2]}) {text[:40]}")
                if max(map(abs, place)) > 8 and max(map(abs, size)) <= 3:
                    say(f"another place: {name}", f"{place[0]:+d} {place[1]:+d} {text[:40]}")
    ma, mb = a.get("menus") or {}, b.get("menus") or {}
    if ma and mb:
        if mb["items"] < ma["items"]:
            say("menu items are missing", f"{ma['items']}, in Darling {mb['items']}")
        if ma["items"] and mb["items"] and mb["on"] / mb["items"] < ma["on"] / ma["items"] - 0.1:
            say("menu items are off", f"{ma['on']} of {ma['items']} are on, in Darling {mb['on']} of {mb['items']}")
    ca, cb = a.get("commands") or {}, b.get("commands") or {}
    does = {c.split(" > ")[-1]: c for c in ca.get("did", {})}
    for c in cb.get("silent", []):
        if (last := c.split(" > ")[-1]) in does:
            say("a command does nothing: " + (re.search(r"\[(.*)\]", last) or [0, last])[1], f"{does[last]}: on macOS {', '.join(ca['did'][does[last]])}")
    if cb.get("ended by") and not ca.get("ended by"):
        say("a command ends the app", cb["ended by"])
    sa, sb = a.get("status") or {}, b.get("status") or {}
    if sa.get("items") and not sb.get("items"):
        say("no item in the menu bar")
    if sb.get("shows nothing", 0) > sa.get("shows nothing", 0):
        say("the item in the menu bar shows nothing")
    if sb.get("answers", 0) < sa.get("answers", 0):
        say("the item in the menu bar doesn't answer", "; ".join(map(str, sb.get("silent", []))))
    if (there.get("windows") or a.get("windows")) and not (here.get("windows") or b.get("windows")):
        say("no window at all", here.get("cause") or here.get("trouble") or "")
    for what in ("typing", "document"):
        if a.get(what) and b.get(what):
            for less in worse(a[what], b[what]):
                say(f"{what} comes out worse", less)
    return out


def main():
    tag, apps = sys.argv[1], sys.argv[2:]
    mac, causes, looked, trees = genuine(), collections.defaultdict(dict), 0, 0
    for path in sorted((LAB / "farm/results" / tag).glob("*.json")):
        if path.stem not in mac or (apps and path.stem not in apps):
            continue
        here = json.loads(path.read_text()); looked += 1; trees += bool((here.get("use") or {}).get("tree"))
        for cause, detail in one(mac[path.stem], here):
            causes[cause].setdefault(path.stem, []).append(detail)
    print(f"{tag}: {looked} apps on both sides, {trees} of them element by element")
    least = 1 if apps else int(os.environ.get("APPS", "2"))
    for cause, where in sorted(causes.items(), key=lambda x: (-len(x[1]), -sum(map(len, x[1].values())), x[0])):
        if len(where) < least:
            continue
        times = sum(map(len, where.values()))
        example = [d for ds in where.values() for d in ds if d]
        numbers = [int(m[1]) for d in example if (m := re.match(r"([+-]\d+) \(", d))]
        middle = f", usually {statistics.median(numbers):+g}" if numbers else ""
        print(f"{len(where):4} apps {times:4} times  {cause}{middle}")
        for app, details in list(where.items())[:99 if apps else 3]:
            print(f"                      {app}: " + "; ".join(details[:12 if apps else 2]))


if __name__ == "__main__":
    main()
