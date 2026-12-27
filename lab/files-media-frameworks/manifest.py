#!/usr/bin/env python3
"""manifest.py BUGS_FOLDER: writes manifest.json from the first lines of the tests here and from the files-*.md of the shared bug report (branch claude/darling-bug-report). For agents: which test asks what, what it needs, which bug it belongs to, how many apps wait for it."""
import json, pathlib, re, sys
here, bugs = pathlib.Path(__file__).resolve().parent, pathlib.Path(sys.argv[1]); found = []
for f in sorted(bugs.glob("files-*.md")):
    t = f.read_text(); head = dict(re.findall(r"^(\w+): ?(.*)$", t.split("---")[1], re.M))
    found.append({"bug": f.stem, "title": head["title"], "apps_at_most": int(head["apps"] or 0), "counted": head["counted"], "certainty": head["certainty"], "status": head["status"], "needs": head["needs"], "tests": sorted({m for m in re.findall(r"tests/([\w.-]+\.[mc])", t) if (here / "tests" / m).exists()})})
found.sort(key=lambda b: -b["apps_at_most"]); tests = []
for f in sorted((here / "tests").glob("*.[mc]")):
    lines = [l[2:].strip() for l in f.read_text().split("\n#")[0].splitlines() if l.startswith("//")]; words = " ".join(lines)
    tests.append({"test": f.name, "asks": re.split(r"\s*clang ", words)[0].split(": ", 1)[1].strip(), "frameworks": sorted(set(re.findall(r"-framework (\w+)", words))), "checks": len(re.findall(r"\bexpect\(", f.read_text())), "bugs": [b["bug"] for b in found if f.name in b["tests"]]})
(here / "manifest.json").write_text(json.dumps({"run": "./run.sh OUT.json [TEST...]", "compare": "./compare.py MAC.json OTHER.json", "bugs_by_apps": found, "tests": tests}, indent=1, ensure_ascii=False) + "\n")
print(len(tests), "tests,", len(found), "bugs")
