#!/usr/bin/env python3
"""apps.py RUN/functions.tsv [SECOND RUN...]: which repair brings how many apps to their next level? From runs of real apps in a real Darling (farm/results on claude/lead-integration, functions.tsv in the pack), so what is counted here is "full Darling, real app" of that run; the ranking itself is arithmetic.

An app's functions are the steps that do something on macOS. An app stands on level 4 (SCALE.md) for this list when at least SHARE (default 0.9) of them do the same. A cause counts by the apps that it would bring there: alone, as one of a set, and by functions.
  - a function "behind another" belongs to the cause of the step in front of it: repairing that step only makes it reachable, so it counts as won with WON (default: the run's own share of right among the functions that were reached), never in full
  - an app of which nothing was reached has one cause: it doesn't get that far (levels 0 to 2)
  - with several runs of the same Darling only what fails in every one of them counts as a cause; what comes and goes is listed apart
  - steps inside the system's own panels (colours, fonts, spelling) count as one cause each, whatever app opened them
compare OLD NEW: did the causes that went from OLD to NEW lift the apps that this arithmetic foretold?"""
import collections, itertools, os, re, sys
from pathlib import Path

SHARE = float(os.environ.get("SHARE", .9)); RIGHT = {"same"}; NO = {"quiet on macOS"}


def cause(name, verdict, c):
    last = name.split(" / ")[-1]; whole = name + " " + c
    if verdict == "not reached": return "the app doesn't get that far"
    if c.startswith("ends the app") or verdict in ("ends the app", "hangs"): return re.sub(r"\s+", " ", c)[:90] if c else "the app ends or hangs"
    for word, what in ((r"_switchViewForToolbarItem|the colour panel|Color (Palettes|Sliders)|Image Palettes", "inside the colour panel"), (r"_chooseGuess|_changeLanguage|howGuessPanel|Spelling and Grammar", "the spelling panel"), (r"rderFrontFontPanel|the font panel", "the font panel"), (r"runPageLayout|print:|printDocument|PDF", "printing"), (r"toggleTabBar|Show Tab Bar|Show All Tabs|mergeAllWindows|selectNextTab|selectPreviousTab|moveTabToNewWindow", "window tabs"), (r"toggleFullScreen", "full screen"), (r"ettings…|references…", "settings window")):
        if re.search(word, whole) and (what != "settings window" or re.match("no such menu|no window|nothing", c)): return what
    if c.startswith("no such menu item"): return "a menu item isn't there: " + ("made by SwiftUI" if "menuAction:" in c else "of AppKit or the app's window file")
    if c.startswith("not there:"): k = c.split(":")[1].split()[0]; return "not there: " + {"tool": "a toolbar item", "type": "a field", "click": "a button or checkbox", "choose": "a choice", "row": "a row", "segment": "a segment", "right": "a context menu"}.get(k, k)
    return re.sub(r" #\d+|'.*?'", "", c)[:90] or verdict


def read(path):
    """app -> function -> (verdict, cause)"""
    out = collections.defaultdict(dict)
    for l in open(path, encoding="utf-8", errors="replace"):
        f = l.rstrip("\n").split("\t") + ["", ""]; out[f[0]][f[1]] = (f[2], cause(f[1], f[2], f[3]) if f[2] not in RIGHT | NO and f[2] != "behind another" else "")
    for app, fs in out.items():   # behind another: the nearest lost step in front of it
        for name, (v, c) in list(fs.items()):
            if v != "behind another": continue
            parts = name.split(" / "); front = next((" / ".join(parts[:k]) for k in range(len(parts) - 1, 0, -1) if fs.get(" / ".join(parts[:k]), ("same",))[0] not in RIGHT | NO | {"behind another"}), None)
            fs[name] = (v, fs[front][1] if front else "behind a step that isn't listed")
    return out


def gather(runs):
    """app -> (functions, right in every run, {cause: functions lost directly, functions behind}, shaky)"""
    apps = {}
    for a in set.intersection(*(set(r) for r in runs)):
        names = set.intersection(*(set(r[a]) for r in runs)); n = right = shaky = 0; lost = collections.defaultdict(lambda: [0, 0])
        for f in names:
            vs = [r[a][f] for r in runs]
            if any(v in NO for v, _ in vs): continue
            n += 1; ok = [v in RIGHT for v, _ in vs]
            if all(ok): right += 1
            elif any(ok): shaky += 1
            else: lost[vs[0][1]][vs[0][0] == "behind another"] += 1
        if n: apps[a] = (n, right, dict(lost), shaky)
    return apps


def after(app, causes, won):
    """The share that does the same when these causes are gone. What was shaky counts by half."""
    n, right, lost, shaky = app; return (right + shaky / 2 + sum(lost[c][0] + won * lost[c][1] for c in causes if c in lost)) / n


def table(apps, won):
    here = {a for a, x in apps.items() if after(x, (), won) >= SHARE}; causes = sorted({c for x in apps.values() for c in x[2]}); out = []
    for c in causes:
        touches = [a for a, x in apps.items() if c in x[2]]; alone = [a for a in touches if a not in here and after(apps[a], (c,), won) >= SHARE]; f = sum(sum(apps[a][2][c]) for a in touches)
        out.append((c, touches, alone, sum(apps[a][2][c][0] + won * apps[a][2][c][1] for a in touches), f))
    return here, out


def sequence(apps, won, steps=12):
    """Greedy, one, two or three causes at a time, by apps brought there for each cause; between equals by functions."""
    done, curve = (), []; every = sorted({c for x in apps.values() for c in x[2]}, key=lambda c: -sum(sum(x[2][c]) for x in apps.values() if c in x[2]))
    count = lambda cs: sum(after(x, cs, won) >= SHARE for x in apps.values()); gain = lambda cs: sum(after(x, cs, won) for x in apps.values()); base = count(())
    while len(done) < steps:
        rest = [c for c in every if c not in done][:45]; best = max((((count(done + s) - base) / len(s), gain(done + s) / len(s) ** .5, s) for k in (1, 2, 3) for s in itertools.combinations(rest[:45 if k < 3 else 18], k)), key=lambda x: x[:2], default=None)
        if not best: break
        done += best[2]; base = count(done); curve.append((len(done), base, best[2]))
        if len(done) >= len(every): break
    return curve


if __name__ == "__main__":
    if sys.argv[1] == "compare":
        old, new = (gather([read(p)]) for p in sys.argv[2:4]); both = old.keys() & new.keys(); won = sum(x[1] for x in old.values()) / sum(x[0] for x in old.values())
        share = lambda x: x[1] / x[0]; before, now = collections.Counter(), collections.Counter()
        for a in both:
            for c, k in old[a][2].items(): before[c] += sum(k)
            for c, k in new[a][2].items(): now[c] += sum(k)
        gone = [c for c in before if before[c] >= 3 and now[c] <= .34 * before[c]]; hit = [(after(old[a], gone, won) - share(old[a]), share(new[a]) - share(old[a]), a) for a in both]
        up = lambda t: {a for x, y, a in hit if (x, y)[t] > .05}; print(f"{len(both)} apps, right {sum(share(old[a]) for a in both) / len(both):.3f} -> {sum(share(new[a]) for a in both) / len(both):.3f}; causes that went: {gone}")
        print(f"foretold to rise {len(up(0))}, rose {len(up(1))}, both {len(up(0) & up(1))}; fell by more than 0.05: {sum(y < -.05 for _, y, _ in hit)}"); mx, my = (sum(h[i] for h in hit) / len(hit) for i in (0, 1)); s = lambda f: sum(f(h) for h in hit); r = s(lambda h: (h[0] - mx) * (h[1] - my)) / ((s(lambda h: (h[0] - mx) ** 2) * s(lambda h: (h[1] - my) ** 2)) ** .5 or 1); print(f"foretold gain against real gain over the apps: r = {r:.2f}"); sys.exit()
    apps = gather([read(p) for p in sys.argv[1:]]); n, right, sh = (sum(x[i] for x in apps.values()) for i in (0, 1, 3)); won = right / max(1, sum(x[1] + sum(k[0] for k in x[2].values()) for x in apps.values()))
    here, rows = table(apps, won); print(f"{len(apps)} apps, {n} functions, {right} right in every run, {sh} come and go; won behind a repaired step: {won:.2f}; at {SHARE:.0%} right: {len(here)} apps now\n\n apps  alone  functions (worth)  cause")
    for c, t, alone, w, f in sorted(rows, key=lambda r: (-len(r[2]), -r[3]))[:int(os.environ.get("SHOW", 30))]: print(f"{len(t):5}  {len(alone):5}  {f:5} ({w:5.0f})      {c}" + (f"   [{', '.join(sorted(alone))[:80]}]" if alone else ""))
    print("\nsets, soonest first:"); [print(f"  {k:2} repairs: {b:2} apps at {SHARE:.0%}   + " + " + ".join(s)) for k, b, s in sequence(apps, won)]
