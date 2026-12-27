#!/usr/bin/env python3
"""shown.py REPORT...: what stood in the way in runs of real apps, by piece of work. REPORT is what farm/functions.py prints (farm/results/functions-*.txt). It names one first cause for each lost function, so nothing is counted twice.
The rules below sort causes by their wording, first match wins; "unsorted" is printed too, so that a new kind of cause can't hide. With --json for index.py (shown.json).
What it can't see: apps that the report leaves out because they never ran, and faults behind the first one."""
import json, re, sys
from pathlib import Path
RULES = [  # piece of work (architecture.json), pattern in the cause's own words
    ("life-of-the-app", r"^ends the app|^the app (ended|ends|crash)|no window at all|never|^stays|^raises|^complains|did not start|gone"),
    ("life-of-the-app", r"^hangs"),
    ("system-panels", r"no window: the \w+ panel"),
    ("standard-commands", r"no such menu item: (Close|Close All|Quit|Quit and Keep|Hide|Show All|Toggle Full|Enter Full|Minimize|Zoom|Bring All|Undo|Redo|Cut|Copy|Paste|Delete|Select All|Find|Merge|Move Tab|Show (Previous|Next) Tab|Remove Window|Fill|Center|About|Services|Emoji|Start Dictation|Show Tab|Tile)\b"),
    ("scenes-and-commands", r"no such menu item|menu item .*(off|disabled)|is off|no tick in the menu|SwiftUI|\(menu\)$.*window of its own|no window: one of its own"),
    ("window-content-by-choice", r"not there: (tool|tab|segment|row|click (tool|tab|row))|keeps its value|\b(tool|tab|segment) "),
    ("controls-found-again", r"not there|a label isn't there|a window shows less|shows something else|a menu shows|shows another"),
    ("effects-of-actions", r"nothing goes out|nothing new appears|nothing (happens|changes|is copied)|does nothing|window goes|doesn't change|gets the error"),
]
def sort(text):
    for piece, rule in RULES:
        if re.search(rule, text): return piece
    return "unsorted"
def read(path):
    text = Path(path).read_text(errors="replace"); head = re.search(r"^([^\n:]+): (\d+) apps, (\d+) functions[^\n]*?: (\d+) do the same", text, re.M)
    m = re.search(r"besides, inside the system's own panels[^\n]*?: (\d+) of (\d+)", text)
    out = {"report": Path(path).name, "apps": int(head[2]), "functions": int(head[3]), "same": int(head[4]), "panels": [int(m[1]), int(m[2])] if m else None, "pieces": {}, "unsorted": []}
    part = text[text.index("causes, by"):]; part = part[:part.index("\napps:")] if "\napps:" in part else part
    rows = re.findall(r"^ +(\d+) apps? +(\d+) functions?  (.*)\n +(.*)", part, re.M)
    for apps, functions, cause, names in rows:
        piece = sort(cause); names = set(names.split(";")[0].replace(",", " ").split())
        p = out["pieces"].setdefault(piece, {"functions": 0, "apps": set(), "causes": []})
        p["functions"] += int(functions); p["apps"] |= {n for n in names if not n.isdigit() and n != "and"}; p["causes"].append(f"{cause.strip()} ({functions})")
    for p in out["pieces"].values(): p["apps"] = sorted(p["apps"])
    out["named"] = sum(p["functions"] for p in out["pieces"].values())
    return out
def main(args):
    save = "--json" in args; got = [read(a) for a in args if a != "--json"]
    for r in got:
        lost = r["functions"] - r["same"]
        print(f"{r['report']}: {r['apps']} apps, {r['same']} of {r['functions']} the same, {lost} lost, {r['named']} of them with a cause in the report; system panels {r['panels']}")
        for piece, p in sorted(r["pieces"].items(), key=lambda x: -x[1]["functions"]): print(f"  {p['functions']:4} functions {len(p['apps']):3} apps  {piece}: " + "; ".join(p["causes"][:4])[:230])
    if save: (Path(__file__).resolve().parent / "shown.json").write_text(json.dumps(got, indent=1, ensure_ascii=False) + "\n")
if __name__ == "__main__": main(sys.argv[1:])
