#!/usr/bin/env python3
"""everywhere.py: what belongs to the system looks alike in every app. So where macOS is one constant over many apps, and Darling is another, Darling is wrong, for apps that nobody knows too.
told.py does this for the calls into apps; this one for what a person sees: the system's own windows (alerts, panels) and the menus that come up under the pointer.

  everywhere.py RESULTS...        the recorded functions of the known apps, here and on macOS (farm/reference), as the same tester saw them: size and contents of each kind of window

A share is of the windows of that kind; each app counts once for each thing."""
import collections, glob, json, os, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; DEV = HERE.parent.parent; sys.path[:0] = [str(DEV / "farm")]; sys.dont_write_bytecode = True
import against
LAB = Path(os.environ.get("LAB", "/srv/lab"))
SYSTEM = re.compile(r"^(?:_?NS[A-Z]\w*Panel\w*|NSOpenPanel|NSSavePanel|Safe\w+Panel_\w+|_?NS\w*(?:Popover|Menu|Alert|Tool[Tt]ip)\w*)$")


def plain(e):
    e = re.sub(r"\s+", " ", re.sub(r" (?:off|on)$", "", str(e))).strip()
    return re.sub(r"[\u200e\u200f]", "", e)


def windows(x):
    """(kind of window, size, [things in it]) of every system window that came while the app was explored"""
    for f in ((x.get("use") or {}).get("explored") or {}).get("functions", []):
        for y in f.get("did") or []:
            if y[0] == "window comes" and len(y) > 4 and SYSTEM.match(y[2]):
                yield re.sub(r"^Safe(\w+Panel)_\w+$", r"NS\1", y[2]) + (f" {y[1]!r}" if y[2] == "NSPanel" else ""), tuple(round(n) for n in y[3]), [plain(e) for e in y[4]]
            elif y[0] in ("menu comes", "menu") and len(y) > 1 and isinstance(y[-1], list): yield f"menu ({f.get('how')})", (), [plain(e) for e in y[-1]]


def gather(runs):
    size, things, n = collections.defaultdict(lambda: collections.defaultdict(set)), collections.defaultdict(lambda: collections.defaultdict(set)), collections.defaultdict(set)
    for app, x in runs:
        for kind, s, es in windows(x):
            n[kind].add(app)
            if s: size[kind][s].add(app)
            for e in es: things[kind][e].add(app)
    return size, things, n


def main(*results):
    mac = against.genuine(); here = [(os.path.basename(p)[:-5], json.load(open(p))) for r in results for p in glob.glob(str(LAB / "farm/results" / r / "*.json"))]
    here = [(a, x) for a, x in here if a in mac and not x.get("trouble")]; apps = {a for a, _ in here}
    M, H = gather(mac.items()), gather(here)
    for kind in sorted(set(M[2]) & set(H[2]), key=lambda k: -len(M[2][k])):
        nm, nh = len(M[2][kind]), len(H[2][kind])
        if nm < 3 or nh < 2: continue
        top = lambda s: ", ".join(f"{a}x{b} ({len(v)})" for (a, b), v in sorted(s.items(), key=lambda q: -len(q[1]))[:4])
        print(f"\n{kind}: {nm} apps on macOS, {nh} here\n  size  macOS {top(M[0][kind])}\n        here  {top(H[0][kind])}")
        only = sorted(((len(v) / nm, e) for e, v in M[1][kind].items() if len(v) / nm >= .5 and len(H[1][kind].get(e, ())) / nh <= .15), reverse=True)
        extra = sorted(((len(v) / nh, e) for e, v in H[1][kind].items() if len(v) / nh >= .5 and len(M[1][kind].get(e, ())) / nm <= .15), reverse=True)
        if only: print("  only macOS:", "; ".join(f"{e} {s:.0%}" for s, e in only[:24]))
        if extra: print("  only here: ", "; ".join(f"{e} {s:.0%}" for s, e in extra[:24]))


if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(__doc__)
    main(*sys.argv[1:])
