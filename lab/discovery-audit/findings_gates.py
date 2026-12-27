#!/usr/bin/env python3
"""findings_gates.py: what gates.py and api_coverage.py say about the project's own measurements, computed anew (about half a minute) -> findings/gates.json, out/gates.json, out/api_coverage.json"""
import re, sys

sys.dont_write_bytecode = True
import api_coverage, gates
from common import DEV, HERE, seams, spread, text, write_findings

GATES, COVER = "python3 -B gates.py", "python3 -B api_coverage.py"


def numbers_of(path):
    top = there = 0; ids = set()
    for l in [*text(path).split("\n"), "R"]:
        p = l.split("\t", 2)
        if p[0] == "R": top += max(ids, default=0); there += len(ids); ids = set()
        elif p[0] in ("m", "c", "f", "w", "P") and len(p) > 1 and p[1].isdigit(): ids.add(int(p[1]))
    return top, there


def numbered():
    """(highest running numbers of the recordings added up, numbers that have a line): is anything missing from them?"""
    got = spread(numbers_of, [p for _, _, p in seams()]); return sum(a for a, _ in got), sum(b for _, b in got)


def main():
    every = gates.everything(); rows = gates.table(every); cover = api_coverage.measure(); right = gates.validate(); doubles = gates.doubles(); top, there = numbered()
    rows_open = [r for r in rows if r["sort"] in ("answer", "absent", "callback", "effect") and r["state"] == "open"]
    many = lambda sort, state=None: sum(r["sort"] == sort and state in (None, r["state"]) for r in rows)
    first = [{"gate": r["gate"], "sort": r["sort"], "apps": len(r["apps"]), "apps_at_start": r["at_launch"], "functions_behind": r["functions_behind"], "met_in_runs": r["met_in_runs"], "met_and_worked": r["met_and_worked"]} for r in rows_open[:15]]
    arm, intel, apps, functions = right["met arm-1"], right["met c84a-4"], right["apps un-1"], right["functions un-1"]
    record = text(DEV / "farm/results/functions-un-1-arm.txt"); said = int(re.match(r"un-1: (\d+) apps", record)[1])
    out = [
        {"id": "gates-1", "area": "gates", "title": "Every known gate of all recorded apps in one list, those behind the first one too", "status": "measured", "measures": "farm/causes.py, STRATEGY.md's 'an app shows only its first gate'", "misleads": "blind to",
         "numbers": {"apps": len(every), "functions": sum(len(p) for _, p, _ in every.values()), "gates": len(rows), "answers_differently_open": many("answer", "open"), "never_called_open": many("callback", "open"), "does_nothing_open": many("effect", "open"), "maybe_repaired": sum(r["state"] != "open" for r in rows), "first_open": first},
         "reach": {"apps": len({a for r in rows_open for a in r["apps"]}), "functions": sum(max((g["behind"] for g in some if g["sort"] in ("answer", "absent", "callback", "effect") and not g["repaired"]), default=0) for some, _, _ in every.values())},
         "reproduce": f"{GATES} 40", "repair": "Work through out/gates.json from the top; a row with state 'maybe repaired' only needs a look into the newest build", "files": ["discovery-audit/out/gates.json"]},
        {"id": "gates-2", "area": "gates", "title": "How far that list can be trusted: good for what an app will meet, no good for telling which function will fail", "status": "measured", "measures": "gates.py itself", "misleads": "too good",
         "numbers": {"runs": {"arm-1": arm, "c84a-4": intel}, "unfamiliar_apps": apps, "functions": {k: v for k, v in functions.items() if k != "blamed"}}, "reproduce": f"{GATES} --validate",
         "repair": "Use it to choose repairs, not to predict a score. A run of farm.py with SEAM=2, committed with its records, would let every gate be checked at its place; the rule for 'cluster' was made while looking at these same runs, so its gain is not a blind measurement"},
        {"id": "gates-3", "area": "gates", "title": "The list of hollow methods counts methods of base classes whose real objects are of a private class with its own answer", "status": "measured", "measures": "compat/shape/hollow.py, worklists hollow.tsv, WITNESS's watch list", "misleads": "too bad",
         "numbers": {"arm-1": {"met": arm["sort_cluster_met"], "never_met_although_the_app_asked_on_macOS": arm["sort_cluster_not_met"]}, "c84a-4": {"met": intel["sort_cluster_met"], "never_met_although_the_app_asked_on_macOS": intel["sort_cluster_not_met"]},
                     "example": "-[NSEvent characters], -[NSEvent buttonNumber]: Darling has NSEvent_keyboard and NSEvent_mouse"}, "reproduce": f"{GATES} --validate", "repair": "hollow.py: look at the private classes of factory/objc/stand-ins.tsv too, as have.py's idles() does already", "files": ["compat/shape/hollow.py", "factory/objc/have.py"]},
        {"id": "gates-4", "area": "gates", "title": "The factory's fixed or empty answers stand for methods that the merged source of Darling answers by itself", "status": "measured", "measures": "factory/objc/written, 'a name that Darling has is never lost'", "misleads": "too good",
         "numbers": {"methods": len(doubles), "which": [f"{m[0]}[{c} {m[1:]}]: factory {a}, merged {b}" for c, m, a, b in doubles]}, "reproduce": f"{GATES} --doubles",
         "repair": "Take these out when a framework is built over the merged source (have.py against the newest build, then written again)", "files": ["unfinished/in-work/merged.tar.xz", "factory/objc/written"]},
        {"id": "gates-5", "area": "gates", "title": "Where both of these are laid down, the factory's empty category wins and takes a repair back", "status": "hypothesis", "measures": "every run of the combined Darling with the generated frameworks", "misleads": "too bad",
         "numbers": {"methods": len(doubles)}, "reproduce": f"{GATES} --doubles", "settle": "in the lab, on the combined build: [window isOnActiveSpace] of a visible window. YES: Darling's own wins; NO: the category does", "repair": "as gates-4"},
        {"id": "gates-6", "area": "gates", "title": "unasked.tsv says that WebKit never calls a navigation delegate; the project's own test programs are built on that call", "status": "measured", "measures": "compat/shape/unasked.py, worklists unasked.tsv", "misleads": "too bad",
         "numbers": {"webkit_rows": sum(r[1] == "WebKit" for r in gates.rows("unasked.tsv.xz")), "rows": len(gates.rows("unasked.tsv.xz")), "programs_that_wait_for_didFinishNavigation": sum("didFinishNavigation" in text(p) for p in [*(DEV / "webtests").glob("*.m"), *(DEV / "mac-suite/suite/programs").glob("*.m")])},
         "reproduce": "grep -rl didFinishNavigation ../webtests ../mac-suite/suite/programs; xzcat ../compat/worklists-2026-12-24/unasked.tsv.xz | grep -c WebKit", "repair": "Make the list again with WebKit's library among those that are read; until then don't work from its WebKit rows", "files": ["compat/shape/unasked.py"]},
        {"id": "gates-7", "area": "gates", "title": "The record of the measurement on Apple Silicon is cut off", "status": "measured", "measures": "farm/results/functions-un-1-arm.txt", "misleads": "blind to",
         "numbers": {"apps_in_its_first_line": said, "apps_listed": apps["apps_listed_there"], "ends_with": record[-30:].strip()}, "reproduce": "tail -c 200 ../farm/results/functions-un-1-arm.txt", "repair": "Commit the run's APP.json (packed) or functions.py's table as JSON: then causes, regressions and predictions can be checked without the lab"},
        {"id": "coverage-1", "area": "api coverage", "title": "The recordings hold no call of a C function and none of Swift, so nothing that is learned from them can show a fault there", "status": "measured", "measures": "learned/real, 'answers recorded from real apps', farm/causes.py on these recordings", "misleads": "blind to",
         "numbers": {k: cover[k] for k in ("lines", "function_calls_recorded", "swift_calls_recorded", "functions_linked", "functions_linked_by_3_apps", "swift_names_linked", "swift_names_linked_by_3_apps")},
         "reproduce": COVER, "repair": "First see coverage-5; then record a list again with functions.tsv in its place, and SEAM_SWIFT=1 for the Swift names", "files": ["mac-suite/suite/on-mac/mac_look.py", "seam/seam.m"]},
        {"id": "coverage-5", "area": "api coverage", "title": "The recorder was meant to write down C functions; its list of types was probably not on the machine, and it says nothing about that", "status": "hypothesis", "measures": "seam.m with SEAM_FUNCTIONS (mac_look.py line 55)", "misleads": "blind to",
         "numbers": {"highest_running_numbers": top, "numbers_with_a_line": there, "function_calls_recorded": cover["function_calls_recorded"], "functions_tsv_in_the_repository": len(list(DEV.rglob("functions.tsv")))},
         "settle": "On the Mac: is functions.tsv (made by seam/functions.py) beside mac_look.py in the machine's suite/on-mac? No line was taken out later: the running numbers have no gaps", "reproduce": "python3 -B findings_gates.py", "repair": "seam.m: end loudly when SEAM_FUNCTIONS names a file that can't be read; reference.py: refuse a recording without one 'f' line", "files": ["seam/seam.m:634", "mac-suite/suite/on-mac/mac_look.py:55"]},
        {"id": "coverage-2", "area": "api coverage", "title": "What the recordings never touch, though apps link it: whole areas", "status": "measured", "measures": "learned/real, 'N % of the answers right'", "misleads": "blind to",
         "numbers": {k: cover[k] for k in ("public_pairs", "touched_pairs", "public_classes", "touched_classes", "linked_public_names", "linked_never_recorded", "linked_never_recorded_by_3_apps")} | {"areas": {r["area"]: {k: r[k] for k in ("public", "touched", "apps_recorded", "names_linked", "names_linked_never_recorded", "by_3_apps_or_more")} for r in cover["areas"]}},
         "reproduce": COVER, "repair": "Ask for these on macOS with small programs (compat/asked), and let the explorer do what it never does: print, drag, undo after typing, share, play media, scroll", "files": ["discovery-audit/out/api_coverage.json"]},
        {"id": "coverage-3", "area": "api coverage", "title": "More lists of the same kind bring less and less that is new", "status": "measured", "measures": "TO_THE_MAC.md aim 1 (hundreds more recordings)", "misleads": "blind to",
         "numbers": {k: cover[k] for k in ("curve", "growth", "next_app_brings", "last_10_apps_bring_each", "seen_in_one_app_only", "lists")}, "reproduce": COVER, "repair": "Choose the next apps by what they link and no recording has (out/api_coverage.json), not at random; other actions in the same apps rather than more apps"},
        {"id": "coverage-4", "area": "api coverage", "title": "An app chosen by what it links brings several times as many new methods as one drawn at random", "status": "hypothesis", "measures": "the choice of apps to record", "misleads": "blind to", "numbers": {"random_app_brings": cover["next_app_brings"]},
         "settle": "Record 10 apps chosen that way and count with api_coverage.py what they bring", "reproduce": COVER, "repair": "as coverage-3"},
    ]
    write_findings("gates", out)
    gates.main(["--json", str(HERE / "out/gates.json")]); api_coverage.main(["--json", str(HERE / "out/api_coverage.json")])


if __name__ == "__main__": main()
