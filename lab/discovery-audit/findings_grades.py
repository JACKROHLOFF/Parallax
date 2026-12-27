#!/usr/bin/env python3
"""findings_grades.py: what is wrong with, or missing from, the grades of whole apps and the other headline numbers? Works every number out anew and writes findings/grades.json.

    LAB=... python3 -B findings_grades.py        LAB/farm/results holds the committed runs (farm/results/*.tar.xz unpacked). About 10 s

The comparators are tried with made-up input: a blank picture, an answer that never came, a library that is only hollow. What such an input gets for a grade is what a pass is worth."""
import collections, contextlib, importlib.util, io, json, lzma, os, re, sys, tarfile, tempfile
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "farm"), str(HERE.parent / "compat"), str(HERE.parent / "webtests")]
import common, farm, functions, grade_audit as ga, unused_facts

DEV, COMMAND = common.DEV, "LAB=$LAB python3 -B findings_grades.py"


def module(path):
    spec = importlib.util.spec_from_file_location("tried_" + path.stem, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def quiet(f, *a):
    with contextlib.redirect_stdout(io.StringIO()) as out: f(*a)
    return out.getvalue()


def added(patch, name):
    """The text of a file that a patch brings"""
    part = next(p for p in re.split(r"(?=^diff --git )", (DEV / "unfinished/rebase-c84a55145e/patches" / patch).read_text(errors="replace"), flags=re.M) if name in p.split("\n")[0])
    return "\n".join(l[1:] for l in part.split("\n") if l.startswith("+") and not l.startswith("+++"))


# ---- comparators with made-up input ----

def web():
    """webtests.py judge and report: a blank page that must equal a blank page; a script with three parts that macOS passes, of which one is heard of; a page that never ran"""
    w = module(DEV / "webtests/webtests.py")
    with tempfile.TemporaryDirectory() as t:
        w.LAYOUT, w.RESULTS, at = Path(t) / "layout", Path(t) / "results", f"{w.WPT}/css/made-up/"
        (folder := w.LAYOUT / at).mkdir(parents=True); (out := w.RESULTS / "x").mkdir(parents=True)
        for n in ("blank.html", "blank-expected.html", "never-ran.html", "never-ran-expected.html"): (folder / n).write_text("<p>")
        (folder / "parts.html").write_text("testharness.js"); (folder / "parts-expected.txt").write_text("PASS one\nPASS two\nPASS three\n")
        (out / "a.said").write_text(f"TEST {at}blank.html\nSAME 0 0 plain\nEND 1\nTEST {at}parts.html\nSUB 0 one\t\nEND 1\n")
        w.judge("x"); rows = w.results("x"); said = quiet(w.report, "x")
    return {"tests listed": 3, "parts that macOS passes and that never answered": 2, "gaps reported": int(re.search(r"(\d+) gaps of \d+ parts", said)[1]), "parts in the denominator": len(rows), "verdict of blank against blank": next(r[2] for r in rows if "blank" in r[0])}


def score():
    """scoreboard.py with one app that needs one name, and one library whose function only says STUB"""
    with tempfile.TemporaryDirectory() as t:
        os.environ["LAB"], old = t, os.environ.get("LAB")
        try: s = module(DEV / "compat/scoreboard.py")
        finally: os.environ.pop("LAB") if old is None else os.environ.__setitem__("LAB", old)
        nm = Path(t) / "nm"; nm.write_text("#!/bin/sh\necho _doSomething\n"); nm.chmod(0o755)
        lib = Path(t) / "parts/libexec/darling/usr/lib"; lib.mkdir(parents=True); (lib / "libx.dylib").write_bytes(b"\xcf\xfa\xed\xfe\0STUB: doSomething called\0")
        s.NM, s.NIGHTLY, s.KEEP, s.needs = nm, Path(t) / "none", Path(t) / "keep.json", lambda: {"app": {"hard": {"/usr/lib/libx.dylib": ["_doSomething"]}, "weak": {}}}
        line = quiet(s.main, str(Path(t) / "parts")).splitlines()[0]
    m = re.search(r"(\d+) of (\d+) apps with everything, +(\d+) that can start; .*?, (\d+) of them hollow", line)
    return dict(zip(("apps with everything", "apps", "apps that can start", "hollow names"), map(int, m.groups())))


def core_image():
    c = module(DEV / "compat/core_image.py"); answers = DEV / "compat/asked/core-image-values.macos.xz"; text = lzma.open(answers, "rt").read()
    def exact(change):
        out = []
        for line in text.splitlines():
            p = line.split("|")
            if line.startswith("CI") and len(p) > 3: p[3] = " " + " ".join(change(i, v) for i, v in enumerate(p[3].split())) + " "
            out.append("|".join(p))
        with tempfile.NamedTemporaryFile("w", suffix=".txt") as f:
            f.write("\n".join(out)); f.flush(); return tuple(map(int, re.search(r"^(\d+) of (\d+) filters", quiet(c.main, str(answers), f.name), re.M).groups()))
    same, n = exact(lambda i, v: v)
    return {"filters": n, "macOS against itself": same, "nothing drawn at all": exact(lambda i, v: v if v == "n" else "0")[0]}


def layouts():
    c = module(DEV / "compat/layouts/compare.py"); mac, here = c.read(c.FOLDER / "macos.tsv"), c.read(c.FOLDER / "here.tsv")
    known = {n for n, m in mac.items() if m[0] != "none"}; same = [n for n in here if n in known and mac[n] == here[n]]
    return {"names": len(here), "types that macOS makes": len(known), "same": len(same), "same, and the place of a field was compared": sum(len(mac[n]) > 3 and "@" in mac[n][3] for n in same), "same with size 0": sum(mac[n][0] == "0" for n in same),
            "not frozen, missing here, not told by compare.py": sum(n in known and here[n][0] == "none" and not n.startswith("=") for n in here)}


def colours():
    """farm_look.py's count of colours for an empty white window whose only content is a grey, smoothed title: 16 steps of grey, 4 pixels each"""
    pixels = [(255, 255, 255)] * 10000 + [(g, g, g) for g in range(0, 256, 17) for _ in range(4)]
    kinds = collections.Counter((r >> 4) << 8 | (g >> 4) << 4 | b >> 4 for r, g, b in pixels)
    return sum(n > 3 for n in kinds.values())


# ---- everything ----

def main():
    packs, F = common.recordings(), []
    def find(id, area, title, measures, misleads, numbers, repair, files, status="measured", reproduce=COMMAND, **more):
        F.append({"id": "grades-" + id, "area": area, "title": title, "status": status, "measures": measures, "misleads": misleads, "numbers": numbers, "reproduce": reproduce, "repair": repair, "files": files, **more})

    # 1: who is left out
    usual = {p: packs[p] for p in ("macos-27.3.1", "explore-1")}; run = farm.load("c84a-4")
    if not run: sys.exit("LAB/farm/results/c84a-4 isn't there: unpack farm/results/c84a-4.tar.xz")
    others = {t: {a: farm.grade(r)[0] for a, r in farm.load(t).items()} for t in ("c84a-1", "c84a-2", "c84a-3", "arm-1")}
    lines = ga.audit(run, ga.genuine(usual), others); s = ga.summary(lines)
    find("denominator", "farm", f"'69 % show a window' leaves out the apps that never ran: {s['of all drawn']['k']} of {s['of all drawn']['n']} drawn apps", "farm.py report", "too good", {"as reported": s["as farm.py counts"], "of all drawn": s["of all drawn"], "never ran": s["never ran"]},
         "Print both rates with their interval; raise LIMIT_MB (compat/demand/fetch.py already takes 450) and the 90 s of curl, so that big apps are in the sample; say 'unknown', not nothing, for the rest.", ["farm/farm.py:19", "farm/farm.py:90", "farm/farm.py:544"], reach={"apps": s["of all drawn"]["n"] - s["as farm.py counts"]["n"]}, reproduce="LAB=$LAB python3 -B grade_audit.py c84a-4 --packs macos-27.3.1,explore-1")
    lists = {p: collections.Counter(ga.mac_state(r) for r in packs[p].values()) for p in packs if p.startswith("unseen-")}
    find("lists", "farm", "In the lists of unfamiliar apps, too, a good part has no usable recording, so no number speaks for them", "farm/reference, STRATEGY.md", "too good", {p: {"recorded": sum(c.values()), **c} for p, c in lists.items()} | {"all": ga.rate(sum(c["unusable"] for c in lists.values()), sum(sum(c.values()) for c in lists.values()))},
         "Give the number of drawn apps beside each headline; record the big ones once with a higher limit.", ["farm/reference.py:33"])
    find("73", "farm", "'73 % of apps never tried' is 19 of 26: the interval is wide", "TO_THE_MAC.md", "too good", {"19 of 26": ga.rate(19, 26), "highest rate of a committed run": max((ga.summary(ga.audit(farm.load(t), {}))["as farm.py counts"] for t in ("c84a-1", "c84a-2", "c84a-3", "c84a-4", "arm-1")), key=lambda r: r["share"])},
         "Commit the run behind '80 % of the usual sample': no run in farm/results shows it. Never quote a rate without its count.", ["TO_THE_MAC.md:7"])

    # 2: is it the same window?
    find("same-window", "farm", f"Where macOS shows a window, Darling shows one in {ga.say(s['macOS shows a window, so does Darling'])}; without a plain sign that it is another or a poorer one in {ga.say(s['and nothing speaks against it'])}", "farm.py report", "too good",
         {"window on both": s["macOS shows a window, so does Darling"], "nothing speaks against it": s["and nothing speaks against it"], "looks fine but isn't": s["looks fine but isn't"], "reasons": s["reasons"], "the same test, macOS against macOS": (noise := ga.summary(ga.audit(packs["explore-1"], ga.genuine({"m": packs["macos-27.3.1"]}))))["reasons"], "apps in that": noise["and nothing speaks against it"]},
         "Let farm.py report call grade_audit.py: a window counts when macOS's own window is there. Committed runs have no tree, so texts and controls need a new run.", ["farm/farm.py:225", "farm/farm.py:544"], reach={"apps": len(s["looks fine but isn't"])}, reproduce="LAB=$LAB python3 -B grade_audit.py c84a-4 --packs macos-27.3.1,explore-1")
    find("not-on-macos", "farm", "Apps without a window are graded as failures, or with one as good, without asking what macOS does", "farm.py report", "too bad", {"shows here, not on macOS": s["shows here, not on macOS"], "fails here and on macOS": s["fails here and on macOS"], "table": s["table"]},
         "Take apps that end or show nothing on macOS out of the rate, or call 'as on macOS' a pass.", ["farm/farm.py:232", "farm/farm.py:544"], reach={"apps": len(s["fails here and on macOS"])})

    # 3: the grades on macOS itself
    marks, titlebar, checked = collections.Counter(), 0, 0
    for pack in packs.values():
        for r in pack.values():
            if r.get("trouble") or not r.get("use") or farm.judge(r)[0] not in ("works", "draws"): continue
            checked += 1; marks[farm.grade(r)[0]] += 1; bad = farm.problems(r)
            titlebar += any(a == "text can't be read" and re.search(r"NSTheme\w*Widget", b) for a, b in bad)
    find("ceiling", "farm", f"The grades do not fit macOS itself: of {checked} apps that show something there, {marks['partly']} are 'partly' and {marks['proven']} 'proven'", "farm.py grade", "too bad", {"apps": checked, **marks, "partly because the title bar's buttons hold no readable word 'Button'": titlebar},
         "Leave the title bar's buttons out in farm_use.py drawn() (against.py bar() has the rule). Then grade by difference: a check that fails on macOS too is no fault of Darling's.", ["farm/farm.py:296", "mac-suite/suite/farm_use.py:192"], reach={"apps": marks["partly"]})
    place = sum(bool((r.get("use") or {}).get("place")) for p in packs.values() for r in p.values()); empty = [r for p in packs.values() for r in p.values() if r.get("windows") and (t := (r.get("use") or {}).get("texts")) and not t["count"]]
    find("wrong-front", "farm", "On macOS the check of drawn texts looks at no text at all in many apps: it takes a menu bar item or a glass backing for the front window", "farm_use.py drawn()", "blind to", {"recordings where the place didn't fit": place, "recordings with a window and no text checked": len(empty)},
         "Choose the front window with front() (which by_eye uses) in place of windows[0] or key.", ["mac-suite/suite/farm_use.py:164"])

    # 4: which recording counts
    last = {}
    for name in sorted(packs):
        for app, r in packs[name].items():
            if not r.get("trouble"): last[app] = name
    lost = [a for a, r in packs["explore-1"].items() if not r.get("trouble") and last[a] != "explore-1"]; both = [(functions.functions(packs["explore-1"][a]), functions.functions(packs[last[a]][a])) for a in lost]
    clicks = sum(len(((packs["explore-1"][a].get("use") or {}).get("eye") or {}).get("clicks", [])) for a in lost)
    find("order", "farm", f"against.genuine() takes the last file NAME for the newest recording: macos-27.3.1 hides explore-1 and all {sum(len(a) for a, _ in both)} functions in it", "against.py, functions.py, unlock.py, farm.py run", "blind to",
         {"apps whose newer recording is hidden": len(lost), "functions in the hidden ones": sum(len(a) for a, _ in both), "of them do something": sum(bool(functions.facts(f)[0]) for a, _ in both for f in a), "functions in those that are used": sum(len(b) for _, b in both), "clicks by eye hidden": clicks},
         "In genuine(): keep the recording that knows most (explored functions first), as grade_audit.genuine() does. Also needed before unseen-10: it sorts before unseen-2.", ["farm/against.py:18", "farm/against.py:25"], reach={"apps": len(lost), "functions": sum(bool(functions.facts(f)[0]) for a, _ in both for f in a)})
    whole = {}
    for name, pack in packs.items():
        some = [(e["at"], w["at"]) for r in pack.values() if (t := ga.tree_of(r)) for w in t["windows"] for e in w["in"]]
        top = [(e["at"], w["at"]) for r in pack.values() for w in (r.get("tree") or {}).get("windows", []) for e in w["in"]]
        whole[name] = {"elements": len(some), "place = whole window": sum(a == b for a, b in some), "share": round(sum(a == b for a, b in some) / max(len(some), 1), 3)}
    find("places", "farm", "In macos-27.3.1 most elements have the window's place instead of their own, so every 'another height / width / place' for the usual sample is noise", "against.py", "too bad", whole,
         "Don't compare sizes and places with that recording (with grades-order repaired, 60 of its 90 apps are out of the way at once).", ["farm/against.py:127", "farm/against.py:129"], reach={"apps": sum(bool(r.get("tree")) for r in packs["macos-27.3.1"].values())})

    # 5: noise
    pairs = [(a, b) for old, new in (("c84a-1", "c84a-2"), ("c84a-2", "c84a-3"), ("c84a-3", None)) for app in others[old] for a, b in [(others[old][app], (others[new] if new else {l["app"]: l["grade"] for l in lines}).get(app, "none"))] if "none" not in (a, b)]
    here = [(farm.grade(packs["macos-27.3.1"][a])[0], farm.grade(r)[0]) for a, r in packs["explore-1"].items() if not packs["macos-27.3.1"][a].get("trouble")]
    find("flakes", "farm", "One run says little about one app: grades move on macOS too", "farm.py report TAG OLD", "too good", {"runs one after another: grade changed": ga.rate(sum(a != b for a, b in pairs), len(pairs)), "a window was lost": sum(a in farm.SHOWS and b not in farm.SHOWS for a, b in pairs), "macOS twice: grade changed": ga.rate(sum(a != b for a, b in here), len(here)), "macOS twice: window came or went": sum((a in farm.SHOWS) != (b in farm.SHOWS) for a, b in here)},
         "Run each tag's changed apps three times before calling them better or worse. The code changed between the Darling runs and the tester between the two of macOS, so these are upper limits of pure chance.", ["farm/farm.py:564"])

    # 6: looks
    late = [f"{p}/{a}" for p in packs for a, r in packs[p].items() if r.get("first window") and r.get("colours") == 0 and not r.get("trouble")]
    find("colours", "farm", "'Something in it' means 12 colours: a white window with a smoothed grey title has more; and a window that comes late is 'blank' unseen", "farm_look.py, farm.py judge", "too good", {"colours of an empty window with a title": colours(), "needed": 12, "graded blank on macOS because the window came after 12 s": late},
         "Count colours below the title bar only, against macOS's own count of the same app; measure once more after a late window instead of leaving 0.", ["farm/farm.py:225", "mac-suite/suite/farm_look.py:108"], reach={"apps": len(late)})
    pictures = sum(m.name.endswith((".png", ".jpg")) for f in common.REFERENCE.glob("*.tar.xz") if not common.blind(f.name) for m in tarfile.open(f))
    find("no-pictures", "farm", "No picture of an app on macOS is in the repository, so nothing compares how an app looks", "reference.py pack", "blind to", {"pictures in the recordings": pictures, "recordings": sum(map(len, packs.values())), "that know their number of colours": sum(bool(r.get("colours")) for p in packs.values() for r in p.values())},
         "pack a 64 x 40 thumbnail of the first window (about 2 KB) and compare its blocks; until then compare 'colours' and 'drawn', which are recorded on both sides.", ["farm/reference.py:74"])
    found, _, verdict = unused_facts.look(); unread = {p: found[p] for p, v in verdict.items() if v == "unread" and found[p]}
    find("unread", "farm", f"{sum(v != 'compared' for v in verdict.values())} of {len(verdict)} recorded fields are never held against macOS", "farm/reference", "blind to", {**collections.Counter(verdict.values()), "unread, most often filled": dict(sorted(unread.items(), key=lambda x: -x[1])[:12])},
         "Cheapest first: 'first window' (time to start), 'use.web' (pages), key equivalents of the menus, 'use.state.settings'.", ["farm/against.py:93"], reproduce="python3 -B unused_facts.py")

    # 7: the other headline numbers
    w = web()
    find("webtests", "webtests", "WebKit's pages: an answer that never came is not counted, a blank page equals a blank page, and pictures are Darling against Darling", "webtests.py judge/report", "too good", w,
         "Go through expected_parts(), not only through what was said: a missing PASS is a gap. Count tests listed and not judged. Take rows that begin with 'empty;' out of the rate.", ["webtests/webtests.py:200", "webtests/webtests.py:206", "webtests/webrunner.m:302"])
    matrix = added("swift-names-swift.patch", "swiftui_gui_control_matrix.swift"); views = re.findall(r'"(\w+)"', re.search(r"let viewContainers = \[(.*?)\]", matrix)[1])
    find("matrix", "SwiftUI matrix", "298 of 302: expectations are written by hand, no answer of macOS is in the repository, and looks are not checked", "cloud/matrix.sh", "blind to", {"checks that a control without any function passes ('off' in each container of views, 'goes away' of sheet and popover)": len(views) - 1 + 2, "of": 302, "records of macOS in the repository": sum("matrix" in p.name for p in (DEV / "compat/asked").glob("*.macos"))},
         "Run the program once on the lab's macOS and keep its lines as compat/asked/control-matrix.macos; demand that the sheet was visible before 'goes away'; a container that ends early should count its missing checks (it counts as one).", ["unfinished/rebase-c84a55145e/patches/swift-names-swift.patch", "cloud/matrix.sh:23"])
    symbols = collections.Counter(l.split("\t")[1] for l in (DEV / "compat/symbols/asked-by-apps.tsv").read_text().splitlines()[1:] if "\t" in l)
    find("symbols", "symbols", "'All 9,155 system symbols' means: more than 8 of 1,024 pixels have ink. No shape is compared with macOS", "appkit-system-symbols-all", "too good", {"names with sizes recorded on macOS": len(lzma.open(DEV / "compat/symbols/sizes-macos-27.3.1.tsv.xz", "rt").read().splitlines()), "ink that is enough": int(re.search(r"amount > (\d+)", added("names-for-applications-cocotron.patch", "tests/appkit-system-symbols-all.m"))[1]), "named by 84 apps": dict(symbols)},
         "Say 6,615 (own or put together) and 2,540 near. A test over all recorded sizes needs no picture: the sizes of all names are in compat/symbols.", ["unfinished/rebase-c84a55145e/patches/names-for-applications-cocotron.patch", "../DARLING_HANDOFF.md"])
    l = layouts()
    find("layouts", "layouts", f"Layouts: {l['same']} types 'as on macOS', but the place of a field was compared in {l['same, and the place of a field was compared']}", "compat/layouts/compare.py", "too good", l,
         "Print the three groups apart; tell types that aren't frozen and are missing here (an app that asks for one stops too).", ["compat/layouts/compare.py:31"], reproduce="python3 -B ../compat/layouts/compare.py; " + COMMAND)
    find("scoreboard", "scoreboard", "Scoreboard: an app whose only function is a hollow one 'has everything' and 'can start'", "compat/scoreboard.py", "too good", score(),
         "Add a third count: apps with everything and nothing hollow. Only functions that say 'STUB: NAME called' are known as hollow; classes made by the factory are not looked into.", ["compat/scoreboard.py:46", "compat/scoreboard.py:66"])
    ci = core_image()
    find("core-image", "Core Image", f"Core Image: macOS against itself reaches {ci['macOS against itself']} of {ci['filters']}; a Darling that draws nothing reaches {ci['nothing drawn at all']}", "compat/core_image.py", "too bad", ci, "Leave the filters that can't be compared out of the denominator. The comparison is sound otherwise.", ["compat/core_image.py:104"])
    weak = collections.Counter(m[1] for x in (DEV / "compat/asked/weak-properties.macos").read_text().splitlines() if (m := re.search(r": ([A-Za-z ]+)$", x)))
    find("weak", "weak properties", "weak.py's program fails only for DANGLING: a missing class or setter, a crash-free 'forgets' or 'KEEPS' passes", "compat/shape/weak.py", "too good", {"what macOS answers": dict(weak), "not testable even there": sum(n for k, n in weak.items() if k in ("no class", "no setter", "not made", "CRASHES", "ABORTS", "HANGS", "raises"))},
         "Hold each line against compat/asked/weak-properties.macos instead of counting one word.", ["compat/shape/weak.py:79"])
    find("excluded-kinds", "farm", "The apps that are too large are probably mostly Electron, games and 3D programs, which so never enter the rate", "farm.py list, LIMIT_MB", "blind to", {"too large in c84a-4": sum("too large" in l["why"] for l in lines), "Electron windows among recorded macOS apps": sum("ElectronNSWindow" in json.dumps((r.get("use") or {}).get("windows") or []) for p in packs.values() for r in p.values())},
         "Name the kind of each app in list.json; draw a sample by kind.", ["farm/farm.py:66", "farm/farm.py:70"], status="hypothesis", settle="Fetch the 22 with LIMIT_MB=600 and look for Electron Framework.framework, .pck, UnityPlayer in them. farm.py list also leaves out every app that isn't on GitHub or SourceForge, and .pkg installers.")
    common.write_findings("grades", F)
    for f in F: print(f"{f['id']:24} {f['status']:10} {f['title']}\n{'':25}{json.dumps(f['numbers'], ensure_ascii=False)[:330]}")


if __name__ == "__main__": main()
