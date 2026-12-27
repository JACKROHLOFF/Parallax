#!/usr/bin/env python3
"""The faults that the small programs mined from real apps show here (factory/objc/retrace.py, learned/real).

real_faults.py ends                       every crash and hang once, with the step it came at and who called whom
real_faults.py missing [N]                methods that real apps call, and properties of the objects they use, that macOS has and this Darling lacks
real_faults.py show CLASS SELECTOR [N]    whole answers of macOS and of this Darling, of the first N programs that differ

Needs the answers of a run here (LAB/factory/objc/FRAMEWORK/here-real.jsonl); how to run: TO_THE_MAC.md.
"""
import collections
import json
import lzma
import os
import sys
from pathlib import Path

LEARNED = Path(__file__).resolve().parent.parent / "factory/objc/learned/real"
HERE = Path(os.environ.get("LAB", "/srv/lab")) / "factory/objc"
NOISE = ("handler_", "sig", "run_app")


def programs():
    """Each framework that has answers here: its name, macOS's programs, the answers here by their number"""
    for file in sorted(LEARNED.glob("*.jsonl.xz")):
        name = file.name.split(".")[0]
        here = HERE / name / "here-real.jsonl"
        if not here.exists():
            continue
        with lzma.open(file, "rt") as f:
            rows = [r for r in map(json.loads, f) if "id" in r]
        yield name, rows, {r["id"]: r for r in map(json.loads, filter(None, here.read_text().split("\n"))) if "id" in r}


def ends():
    seen = set()
    for name, rows, here in programs():
        for row in rows:
            got = here.get(row["id"], {})
            for end in got.get("ends") or ([{"how": got["end"], "asked": [], "code": []}] if got.get("end") else []):
                code = [c.replace(" ", "") for c in end["code"] if not c.startswith(NOISE)][:9]
                key = (end["how"], tuple(code[:4]), tuple(end["asked"][-1:]))
                if key in seen:
                    continue
                seen.add(key)
                at = len(got["said"])
                step = row["steps"][at] if at < len(row["steps"]) else {}
                same = " (on macOS too)" if row.get("end") else ""
                print(f"{name} {row['id']} {end['how']}{same} {end['asked']} | step {json.dumps(step)[:230]}\n      {' < '.join(code)[:420]}")


def missing(most=60):
    called, has = collections.defaultdict(set), collections.defaultdict(set)
    for name, rows, here in programs():
        for row in rows:
            apps = set(row.get("apps", []))
            for step, mac, ours in zip(row["steps"], row["said"], here.get(row["id"], {}).get("said", [])):
                if not isinstance(ours, dict) or isinstance(mac, dict) and "none" in mac:
                    continue
                if ours.get("none") in ("method", "class"):
                    called[f"{name}: {row.get('c')} {step.get('sel')} ({ours['none']})"] |= apps
                    break
                if isinstance(mac, dict) and "has" in mac and "has" in ours:
                    for key in mac["has"].keys() - ours["has"].keys():
                        has[f"{mac['c']}.{key}"] |= apps
    for title, found in (("called and missing", called), ("properties missing", has)):
        print(f"{title}: {len(found)}")
        for key, apps in sorted(found.items(), key=lambda x: (-len(x[1]), x[0]))[:most]:
            print(f"  {len(apps):3} apps  {key}")


def show(cls, selector, most=1):
    for _, rows, here in programs():
        for row in rows:
            if row.get("c") != cls or not any(selector in str(s.get("sel")) for s in row["steps"]):
                continue
            got = here.get(row["id"], {})
            for i, step in enumerate(row["steps"]):
                mac = row["said"][i] if i < len(row["said"]) else row.get("end")
                ours = got.get("said", [])
                ours = ours[i] if i < len(ours) else got.get("end", "-")
                if mac != ours:
                    print(json.dumps(step)[:200], "\n   mac ", json.dumps(mac)[:700], "\n   here", json.dumps(ours)[:700])
                    most -= 1
                    break
            if most <= 0:
                return


if __name__ == "__main__":
    if sys.argv[1:] == ["ends"]:
        ends()
    elif sys.argv[1:2] == ["missing"]:
        missing(int(sys.argv[2]) if len(sys.argv) > 2 else 60)
    elif len(sys.argv) in (4, 5) and sys.argv[1] == "show":
        show(sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 1)
    else:
        sys.exit(__doc__)
