#!/usr/bin/env python3
"""grade_audit.py: farm.py says "69 % show a window". Of ALL apps that were drawn, how many is that, how sure is the number, and is the window the one that a genuine macOS shows?

    LAB=... python3 -B grade_audit.py TAG [APP...] [--json FILE] [--packs NAME,...]     a run in LAB/farm/results/TAG (unpack farm/results/TAG.tar.xz there)
    LAB=... python3 -B grade_audit.py mac:explore-1                                     a recording of macOS as if it were a run, held against the other recordings: the noise of every number below

macOS's side: discovery-audit/common.py recordings(), so never the blind lists; of several recordings of one app the one that knows most (functions explored), not the one whose file name comes last.
Shares of texts and controls need the tree of windows on both sides (runs since 24 December, evening); older runs are held together by window titles, sizes, menus and words, and the table says "-".
"Looks fine but isn't" = farm.py counts it as showing a window, macOS shows one too, and one of WRONG is true. It is a list to look at, not a proof: the first window of an app may depend on its first start."""
import collections, json, math, os, sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "farm")]
import common, against, farm

LAB = Path(os.environ.get("LAB", "/srv/lab"))


def wilson(k, n, z=1.959964):
    """The 95 % interval of a share, (0, 1) if nothing was counted"""
    if not n: return 0.0, 1.0
    p, d = k / n, 1 + z * z / n
    middle, half = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, middle - half), min(1.0, middle + half)


def rate(k, n):
    low, high = wilson(k, n)
    return {"k": k, "n": n, "share": round(k / n, 4) if n else None, "low": round(low, 4), "high": round(high, 4)}


def say(r): return f"{r['k']} of {r['n']}" + (f" = {100 * r['share']:.0f} % (95 %: {100 * r['low']:.0f} to {100 * r['high']:.0f} %)" if r["n"] else "")


# ---- macOS's side ----

def knows(r):
    """How much a recording says: more is better"""
    use = r.get("use") or {}
    return (not r.get("trouble"), len((use.get("explored") or {}).get("functions") or []) > 0, bool(r.get("tree") or use.get("tree")))


def genuine(packs):
    """{app: (pack, recording)}: the one that knows most"""
    out = {}
    for pack, apps in packs.items():
        for app, r in apps.items():
            if app not in out or knows(r) > knows(out[app][1]): out[app] = (pack, r)
    return out


def mac_state(r):
    """What a genuine macOS made of the app. unusable: the recording failed (not fetched, refused by the launcher, the tester's own fault), which says nothing about the app"""
    if r is None: return "not recorded"
    if r.get("trouble"): return "unusable"
    if r.get("windows"): return "window"
    if ((r.get("use") or {}).get("status") or {}).get("items"): return "item"
    return "nothing" if r.get("alive") else "ended"


# ---- one app on both sides ----

def tree_of(r): return (r.get("use") or {}).get("tree") or r.get("tree")


def titles(r): return [against.tidy(w[0]) for w in r.get("windows") or []]


def content(r):
    """(texts, controls) of the app's own windows, each a Counter; None without a tree"""
    if not (tree := tree_of(r)): return None
    texts, controls = collections.Counter(), collections.Counter()
    for w in against.shown(tree):
        for e in w["in"]:
            if against.bar(e, w): continue
            if t := against.tidy(e.get("text"))[:80]: texts[t] += 1
            if e.get("action") or e.get("kind") in against.CONTROLS - {"text", "label"}: controls[e.get("action") or (e.get("kind"), against.plain(e.get("class")))] += 1
    return texts, controls


def part(want, got):
    n = sum(want.values())
    return round(sum((want & got).values()) / n, 3) if n else None


def only_alert(r):
    """Every window is an untitled panel of a few things: a question or a complaint, not the app"""
    some = [w for w in (r.get("use") or {}).get("windows") or [] if not against.re.search(r"StatusBar|GlassEffect", w["class"])]
    return bool(some) and all(not w["title"].strip() and against.re.search(r"^NSPanel$|AlertPanel", against.plain(w["class"])) for w in some)


def hold(there, here):
    """The figures of one app that shows a window on both sides"""
    a, b = there.get("use") or {}, here.get("use") or {}
    big = lambda r: max((w[1][2] * w[1][3] for w in r["windows"]), default=0)
    first = lambda r: max((w[1] for w in r["windows"]), key=lambda x: x[2] * x[3])
    ca, cb, ma, mb = content(there), content(here), a.get("menus") or {}, b.get("menus") or {}
    wa, wb = ((u.get("texts") or {}).get("words in the picture") for u in (a, b))
    named = [t for t in titles(there) if t]
    dw, dh = (first(here)[i] - first(there)[i] for i in (2, 3))
    return {"titles": round(sum(t in titles(here) for t in named) / len(named), 2) if named else None, "area": round(big(here) / big(there), 2), "same size": abs(dw) <= 8 and abs(dh) <= 40,
            "texts": part(ca[0], cb[0]) if ca and cb else None, "controls": part(ca[1], cb[1]) if ca and cb else None,
            "menus on": [mb.get("on"), ma.get("on")], "words": [wb, wa], "colours": [here.get("colours"), there.get("colours")], "alert": [only_alert(here), only_alert(there)]}


WRONG = [("only an alert, where macOS shows the app", lambda h: h["alert"] == [True, False]),
         ("no window of that name", lambda h: h["titles"] == 0),
         ("less than half or more than twice the size", lambda h: not 0.5 <= h["area"] <= 2),
         ("under half of the texts", lambda h: h["texts"] is not None and h["texts"] < 0.5),
         ("under half of the controls", lambda h: h["controls"] is not None and h["controls"] < 0.5),
         ("under half of the menu items are on", lambda h: None not in h["menus on"] and h["menus on"][1] >= 5 and h["menus on"][0] < h["menus on"][1] / 2)]


def audit(run, mac, others=()):
    """[{app, grade, ...}]. RUN {app: result}, MAC {app: (pack, recording)}, OTHERS {tag: {app: grade}}"""
    out = []
    for app, r in sorted(run.items()):
        state, why = farm.grade(r)
        pack, there = mac.get(app, (None, None))
        line = {"app": app, "grade": state, "why": why[:120], "shows": state in farm.SHOWS, "macOS": mac_state(there), "recording": pack, "macOS's grade": farm.grade(there)[0] if there and not there.get("trouble") else None,
                "history": {t: g[app] for t, g in dict(others).items() if g.get(app, "none") != "none"}}
        if line["shows"] and r.get("windows") and line["macOS"] == "window":
            line["held"] = hold(there, r)
            line["wrong"] = [name for name, test in WRONG if test(line["held"])]
        elif line["shows"] and line["macOS"] == "window": line["wrong"] = ["no window, only an item in the menu bar"]
        out.append(line)
    return out


def summary(lines):
    drawn, ran = len(lines), [l for l in lines if l["grade"] != "none"]
    shows = [l for l in ran if l["shows"]]
    known = [l for l in ran if l["macOS"] in ("window", "item", "nothing", "ended")]
    window = [l for l in known if l["macOS"] == "window"]
    good = [l for l in window if l["shows"] and not l.get("wrong")]
    flips = [(a in farm.SHOWS) != (b in farm.SHOWS) for l in lines if l["grade"] != "none" for a, b in [(g, l["grade"]) for g in l["history"].values()]]
    return {"as farm.py counts": rate(len(shows), len(ran)), "of all drawn": rate(len(shows), drawn), "never ran": dict(collections.Counter(l["why"].split(":")[0] + (": " + l["why"].split(": ")[1][:40] if ": " in l["why"] else "") for l in lines if l["grade"] == "none")),
            "table": dict(collections.Counter(("shows" if l["shows"] else "never ran" if l["grade"] == "none" else "fails") + " here, macOS: " + l["macOS"] for l in lines)),
            "macOS shows a window, so does Darling": rate(sum(l["shows"] for l in window), len(window)), "and nothing speaks against it": rate(len(good), len(window)),
            "shows here, not on macOS": [l["app"] for l in known if l["shows"] and l["macOS"] in ("nothing", "ended")], "fails here and on macOS": [l["app"] for l in known if not l["shows"] and l["macOS"] in ("nothing", "ended")],
            "looks fine but isn't": {l["app"]: l["wrong"] for l in lines if l.get("wrong")}, "reasons": dict(collections.Counter(w for l in lines for w in l.get("wrong") or []).most_common()),
            "same size": rate(sum(l["held"]["same size"] for l in lines if "held" in l), sum("held" in l for l in lines)),
            "window came or went against other runs": rate(sum(flips), len(flips)), "grades that macOS itself gets": dict(collections.Counter(l["macOS's grade"] for l in lines if l["macOS's grade"]))}


def gather(tag, packs):
    """(run, macOS, other runs) of a TAG or of mac:PACK"""
    if tag.startswith("mac:"): return packs[tag[4:]], genuine({p: a for p, a in packs.items() if p != tag[4:]}), {}
    run = farm.load(tag)
    if not run: sys.exit(f"nothing in {farm.FARM / 'results' / tag}")
    others = {d.name: {a: farm.grade(r)[0] for a, r in farm.load(d.name).items()} for d in sorted((farm.FARM / "results").iterdir()) if d.is_dir() and d.name != tag and not common.blind(d.name)}
    return run, genuine(packs), others


def main(args):
    options = {"--json": None, "--packs": None}
    for o in options:
        if o in args: i = args.index(o); options[o] = args[i + 1]; del args[i:i + 2]
    if not args: sys.exit(__doc__)
    packs = common.recordings()
    if options["--packs"]: packs = {p: packs[p] for p in options["--packs"].split(",")}
    lines = audit(*gather(args[0], packs))
    if args[1:]: lines = [l for l in lines if l["app"] in args[1:]]
    s = summary(lines)
    print(f"{'app':28} {'grade':9} {'macOS':12} {'its grade':9} {'size':>5} {'texts':>6} {'contr.':>6} {'menus on':>9}  history; what speaks against it")
    its = lambda l: l["macOS's grade"] or "-"
    dash = lambda x: "-" if x is None else x if isinstance(x, str) else f"{x:.2f}"
    for l in lines:
        h = l.get("held") or {}
        print(f"{l['app'][:28]:28} {l['grade']:9} {l['macOS']:12} {its(l):9} {dash(h.get('area')):>5} {dash(h.get('texts')):>6} {dash(h.get('controls')):>6} {'/'.join(map(str, h['menus on'])) if h else '-':>9}  "
              + " ".join(l["history"].values()) + ("; " + ", ".join(l["wrong"]) if l.get("wrong") else ""))
    print(f"\n{args[0]}\n  as farm.py counts            {say(s['as farm.py counts'])}\n  of all that were drawn       {say(s['of all drawn'])}; never ran: {s['never ran']}\n"
          f"  macOS shows a window, Darling too   {say(s['macOS shows a window, so does Darling'])}\n  ... and nothing speaks against it   {say(s['and nothing speaks against it'])}\n  same size of the largest window     {say(s['same size'])}")
    for k in ("table", "reasons", "shows here, not on macOS", "fails here and on macOS", "grades that macOS itself gets"): print(f"  {k}: {s[k]}")
    print(f"  the window came or went against another run: {say(s['window came or went against other runs'])}")
    if options["--json"]: Path(options["--json"]).write_text(json.dumps({"tag": args[0], "summary": s, "apps": lines}, indent=1, ensure_ascii=False) + "\n")
    return s


if __name__ == "__main__": main(sys.argv[1:])
