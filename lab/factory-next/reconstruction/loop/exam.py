#!/usr/bin/env python3
"""exam.py CASES PATCH...: does the machine know where the cause lies? Solved cases are the exam: the runs from before a repair, and the files that were changed in the end by somebody who understood it. It costs no attempt.

CASES: a folder of cases.py stopped, made of runs from before. PATCH: repairs made afterwards whose text names the apps they were made for. For each such app:
  file      one of the places that the case names is a file that the repair changed
  folder    the same library, another file
  no        neither. This is what a repairer had to find out alone"""
import json, re, sys
from pathlib import Path


WORDS = {"run", "amie", "context", "agi"}  # names that are words of the language: they count only where they are written as a name


def apps_of(patch, names):
    """The apps that the text of a repair names, however they are written: qidistudio, QIDI Studio"""
    head = patch.split("\ndiff --git", 1)[0].split("\n--- ", 1)[0]; out = []
    for n in names:
        letters = [re.escape(c) for c in n if c != "-"]; pattern = r"(?<![A-Za-z0-9])" + "[ -]?".join(letters) + r"(?![A-Za-z0-9])"
        if re.search(pattern if n not in WORDS else rf"(?<![A-Za-z]){n.capitalize()}(?= \(|,| now| works)", head, 0 if n in WORDS else re.I): out.append(n)
    return out


def library(path):
    """The part of the source that makes one library, as far as a path says it"""
    p = path.split("/"); k = 4 if p[:3] in (["src", "external", "cocotron"], ["src", "external", "swift"]) else 3; return "/".join(p[:min(k, len(p) - 1)])


def main(folder, patches):
    cases = {}
    for f in sorted(Path(folder).glob("*.json")):
        c = json.loads(f.read_text())
        for a in [c["app"], *c["held"]]: cases[a] = c
    score = {"file": 0, "folder": 0, "no": 0}; seen = 0
    for p in map(Path, patches):
        text = p.read_text(errors="replace"); files = {m for m in re.findall(r"^\+\+\+ b/(\S+)", text, re.M) if "/tests/" not in m}
        for a in apps_of(text, list(cases)):
            c = cases[a]; at = c.get("places", []); seen += 1
            got = "file" if set(at) & files else "folder" if {library(x) for x in at} & {library(f) for f in files} else "no"; score[got] += 1
            print(f"{got:7}{p.name[:44]:46}{a:20} said: {', '.join(dict.fromkeys(Path(x).name for x in at)) or '-'}  | was: {', '.join(sorted(Path(f).name for f in files))[:110]}")
    print(f"{seen} solved cases: the right file named in {score['file']}, the right library in {score['folder']} more, neither in {score['no']}")


if __name__ == "__main__":
    if len(sys.argv) < 3: sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2:])
