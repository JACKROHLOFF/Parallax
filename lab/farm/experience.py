#!/usr/bin/env python3
"""experience.py TAG [APP...]: what a person notices besides what the functions do (functions.py), from the same run and the same recordings. No new recordings are needed.

    opens      a window comes, in the apps that show one on macOS
    stays      still running after it was used, where it is on macOS
    size       its largest window has macOS's width and height (within 8 points)
    content    what can be read and pressed in the first windows: of macOS's texts and labelled controls, how many are there (the average app)
    painted    about as much of the window is painted as on macOS (within a tenth of it)
    quits      asked to quit, it ends as cleanly as on macOS
    starts     seconds to the first window, as a multiple of macOS's (median and 9 in 10). The machines differ, so compare run with run, not this with 1.

Prints the totals; with APP, those apps line by line. Writes LAB/farm/results/TAG/experience.txt: the totals, then a line per app."""
import collections, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
sys.dont_write_bytecode = True
import against
import farm


def said(node, out):
    """The texts and labelled controls of a window and of what is in it"""
    if isinstance(node, dict):
        if node.get("kind") and (text := against.tidy(node.get("text"))):
            out[str(node["kind"]), str(text)[:80]] += 1
        for v in node.values():
            said(v, out)
    elif isinstance(node, list):
        for v in node:
            said(v, out)


def contents(seen):
    out = collections.Counter()
    tree = seen.get("tree") or (seen.get("use") or {}).get("tree")  # the lab's own runs keep it with what was used
    for w in (tree or {}).get("windows") or []:
        if "StatusBar" not in str(w.get("first")):
            said(w, out)
    return out


def largest(seen):
    sizes = [(w[1][2], w[1][3]) for w in seen.get("windows") or [] if len(w) > 1 and w[1][3] > 40]
    return max(sizes, key=lambda s: s[0] * s[1], default=None)


def held(mac, here):
    """measure -> true or false, a share, or a ratio; only where macOS gives something to hold against"""
    out = {}
    if mac.get("first window") is not None:
        out["opens"] = here.get("first window") is not None
    if mac.get("alive"):
        out["stays"] = bool(here.get("alive"))
    if size := largest(mac):
        ours = largest(here)
        out["size"] = bool(ours) and all(abs(a - b) <= 8 for a, b in zip(size, ours))
    if (want := contents(mac)) and (here.get("tree") or (here.get("use") or {}).get("tree") or here.get("first window") is None):  # not looked at isn't nothing there
        out["content"] = sum((want & contents(here)).values()) / sum(want.values())
    if mac.get("drawn"):
        out["painted"] = abs((here.get("drawn") or 0) - mac["drawn"]) <= 0.1 * max(mac["drawn"], 0.1)
    if (quit := (mac.get("steps") or {}).get("quit")) is not None:
        out["quits"] = (here.get("steps") or {}).get("quit") == quit
    if mac.get("first window") and here.get("first window"):
        out["starts"] = here["first window"] / mac["first window"]
    return out


def main(tag, *apps):
    mac, lines = against.genuine(), {}
    for path in sorted((farm.FARM / "results" / tag).glob("*.json")):
        if path.stem not in mac:
            continue
        here = json.loads(path.read_text())
        if farm.grade(here)[0] == "none":  # it never got to a run
            continue
        lines[path.stem] = held(mac[path.stem], here)
    if apps:
        for a in apps:
            print(a, {k: round(v, 2) for k, v in lines.get(a, {}).items()})
        return
    total, words = {}, []
    for m in ("opens", "stays", "size", "content", "painted", "quits"):
        values = [l[m] for l in lines.values() if m in l]
        total[m] = [round(100 * sum(values) / max(len(values), 1), 1), len(values)]
        words.append(f"{m} {total[m][0]} % of {total[m][1]}")
    ratios = sorted(l["starts"] for l in lines.values() if "starts" in l)
    if ratios:
        total["starts"] = [round(ratios[len(ratios) // 2], 2), round(ratios[int(len(ratios) * 0.9)], 2)]
        words.append(f"starts {total['starts'][0]}x macOS's time (9 in 10 within {total['starts'][1]}x)")
    summary = f"{tag}, {len(lines)} apps: " + "; ".join(words)
    print(summary)
    # not a .json: farm.py takes every .json of a run for an app
    each = [f"{a} " + json.dumps({k: round(v, 2) for k, v in l.items()}) for a, l in sorted(lines.items())]
    (farm.FARM / "results" / tag / "experience.txt").write_text("\n".join([summary, *each]) + "\n")


if __name__ == "__main__":
    main(*(sys.argv[1:] or sys.exit(__doc__)))
