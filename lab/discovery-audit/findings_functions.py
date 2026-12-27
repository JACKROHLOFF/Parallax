#!/usr/bin/env python3
"""findings_functions.py: what blind_spots.py and health.py measured about the project's one number (farm/functions.py), as findings/functions.json"""
import json, os

os.environ.setdefault("LAB", "/nonexistent")
from common import HERE, recordings, write_findings
import blind_spots as b, functions as fn


def main():
    apps = b.explored(); got = b.measure(apps); quiet = b.quiet(apps); faults = got["faults"]
    (HERE / "out/blind_spots.json").write_text(json.dumps({**got, "quiet": quiet}, indent=1, ensure_ascii=False) + "\n")
    unseen = {n: r for n, r in faults.items() if not r["control"]}
    per = sorted((sum(bool(fn.facts(f)[0]) for f in fn.functions(s)) for s in apps.values()), reverse=True)
    known = {a: r for p in recordings().values() for a, r in p.items() if not r.get("trouble")}
    documents = [a for a, r in known.items() if (r.get("use") or {}).get("document")]; saved = [a for a in documents if known[a]["use"]["document"].get("saves it") is True]
    write_findings("functions", [
        {"id": "functions-blind-spots", "area": "farm/functions.py", "title": f"{sum((r['share noticed'] or 0) < 0.05 for r in unseen.values())} of {len(unseen)} kinds of planted fault go unnoticed in at least 19 of 20 functions that they touch", "status": "measured", "measures": "functions the same (20.3 %, 21.0 %)", "misleads": "too good",
         "numbers": {n: {k: r[k] for k in ("touched", "noticed", "share noticed", "the number would read")} for n, r in faults.items()}, "reproduce": "python3 -B blind_spots.py",
         "repair": "Keep the number, and print a second, stricter one beside it that also counts settings, undo, menu states, removed things, contents without words and window sizes; blind_spots.py --gate keeps what is noticed.",
         "files": ["farm/functions.py: facts() puts them into `more`, which nothing scores; share() asks for 80 % of the words"], "reach": {"apps": got["apps"]}},
        {"id": "functions-quiet", "area": "farm/functions.py", "title": f"{quiet['left out']} of {got['functions']} recorded functions are left out as quiet, {quiet['of these with an effect written down']['any of these']} of them did something that was written down", "status": "measured", "measures": "functions the same", "misleads": "blind to",
         "numbers": quiet, "reproduce": "python3 -B blind_spots.py", "repair": "Count those whose only effect is a setting, undo, a menu's state or a title."},
        {"id": "functions-few-apps", "area": "farm/functions.py", "title": f"A tenth of the apps holds {100 * sum(per[:len(per) // 10]) / sum(per):.0f} % of all functions, so the number follows a few apps", "status": "measured", "measures": "functions the same", "misleads": "too sure",
         "numbers": {"apps": len(per), "functions that do something": sum(per), "in the largest tenth of the apps": sum(per[:len(per) // 10]), "median app": per[len(per) // 2]}, "reproduce": "python3 -B findings_functions.py",
         "repair": "ratchet.py --rate TAG prints the interval from drawing apps again, each app counted once, and the rate with the apps that never ran."},
        {"id": "functions-whole-tasks", "area": "farm", "title": f"Opening, changing and saving a document is recorded for {len(documents)} of {len(known)} apps, and only {len(saved)} recordings show macOS saving it", "status": "measured", "measures": "apps proven by use", "misleads": "blind to",
         "numbers": {"apps recorded": len(known), "with a document tried": len(documents), "seen saving on macOS": len(saved), "which": sorted(saved)}, "reproduce": "python3 -B findings_functions.py",
         "repair": "TO_THE_MAC.md point 5 (one whole task per document app): begin with the apps whose document opens on macOS.", "reach": {"apps": len(documents)}},
        {"id": "functions-not-repeatable", "area": "farm/results", "title": "Neither of the two quoted numbers can be computed again from the repository", "status": "measured", "measures": "functions the same (20.3 %, 21.0 %)", "misleads": "can't be checked",
         "numbers": {"runs with the explorer in farm/results": 0}, "reproduce": "python3 -B health.py", "repair": "Commit fun-0 and un-1-arm as farm/results/TAG.tar.xz; ratchet.py then holds each new run against them function by function."},
    ])


if __name__ == "__main__": main()
