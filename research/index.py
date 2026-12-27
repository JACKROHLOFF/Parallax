#!/usr/bin/env python3
"""The patches in research/patches: are the folders whole, what does the list say, do they still hold?

    python3 research/index.py check            every folder has what it needs, and the list in README.md is current
    python3 research/index.py write            writes the list into README.md
    python3 research/index.py prove [NAME...]  proves them again with the fast lab (parallax fast setup comes first) -> results.json
    python3 research/index.py table FILE       the results in FILE as a table
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from parallax import fast  # noqa: E402

PATCHES = HERE / "patches"
START, END = "<!-- list: written by index.py -->", "<!-- end of the list -->"
STATES = ("wanted", "adopted", "offered", "merged", "withdrawn")
DOUBTED = "passes its own test; macOS disagrees"  # what the list says instead of "proven" when a Mac fails the test
BY_HAND = ("proven in a whole Darling", "proven by a test on Linux")  # for what the fast lab doesn't reach
FALLEN = ("still fails", "breaks its test", "doesn't compile")


def folders() -> list[Path]:
    return sorted(path for path in PATCHES.iterdir() if path.is_dir())


def about(folder: Path) -> dict:
    return json.loads((folder / "about.json").read_text())


def problems(folder: Path) -> list[str]:
    found = [f"{name} is missing" for name in ("change.patch", "README.md", "about.json") if not (folder / name).is_file()]
    if found:
        return found
    told = about(folder)
    found += [f"about.json lacks {key}" for key in ("title", "part", "state", "result", "macos", "darling", "date") if not told.get(key)]
    if told.get("state") not in STATES:
        found.append(f"state has to be one of {', '.join(STATES)}")
    if told.get("macos") not in ("passes", "fails", "not run"):
        found.append("macos says how the test ends on a Mac: passes, fails or not run")
    if told.get("result") not in (*fast.MEANING, *BY_HAND):
        found.append(f"unknown result {told.get('result')!r}")
    if told.get("state") in ("adopted", "offered", "merged") and not told.get("link"):
        found.append("say in link who adopted it, or where it was offered")
    if not any(fast.Change.is_test(name) for name, _, _ in fast.Change.read(folder / "change.patch").files):
        found.append("the patch brings no test")
    text = (folder / "README.md").read_text()
    found += [f"README.md has no part {part!r}" for part in ("## What it changes", "## Not checked", "## Where it comes from") if part not in text]
    return found


def listed() -> str:
    rows = ["| Patch | Part of Darling | Result | Its test on macOS | State |", "|---|---|---|---|---|"]
    for folder in folders():
        told = about(folder)
        state = f"[{told['state']}]({told['link']})" if told.get("link") else told["state"]
        rows.append(f"| [{told['title']}](patches/{folder.name}) | {told['part']} | {DOUBTED if told['macos'] == 'fails' and told['result'] in ('proven', *BY_HAND) else told['result']} | {'**fails**' if told['macos'] == 'fails' else told['macos']} | {state} |")
    return "\n".join(rows)


def written(text: str) -> str:
    head, rest = text.split(START)
    return f"{head}{START}\n{listed()}\n{END}{rest.split(END)[1]}"


def table(results: list[dict]) -> str:
    rows = ["| Patch | Result | Seconds | |", "|---|---|---|---|"]
    return "\n".join(rows + [f"| {one['patch']} | {one['verdict']} | {one['seconds']} | {one['detail'].replace('|', '/')[:120] if one['verdict'] != 'proven' else ''} |" for one in results])


def prove(names: list[str]) -> int:
    chosen = [folder for folder in folders() if (folder.name in names if names else about(folder)["result"] == "proven" and about(folder)["state"] not in ("merged", "withdrawn"))]
    lab = fast.Lab()
    broken, known, results, worse = lab.compile(), lab.compiled(), [], 0
    if broken:  # then a test fails for that reason, and nothing is said about the patch
        print(f"{len(broken)} files of Darling don't compile here, so nothing can be said about the patches:", *broken[:10], sep="\n  ")
        return 3
    for folder in chosen:
        one = lab.prove(folder / "change.patch", broken, known)
        one.patch = folder.name
        results.append(vars(one))
        Path("results.json").write_text(json.dumps(results, indent=1) + "\n")
        print(f"{one.verdict:20} {folder.name}  {one.detail if one.verdict != 'proven' else ''}", flush=True)
        if one.verdict != about(folder)["result"]:
            worse += one.verdict in FALLEN
            if os.environ.get("GITHUB_ACTIONS"):
                print(f"::{'error' if one.verdict in FALLEN else 'warning'}::{folder.name}: {one.verdict} ({fast.MEANING[one.verdict]})")
    lab.compile(quiet=True)
    print(f"{sum(one['verdict'] == 'proven' for one in results)} of {len(results)} proven")
    return 1 if worse or not results else 0  # what no longer fits was perhaps repaired by Darling: worth a look, not an error


def main(words: list[str]) -> int:
    match words:
        case ["check"]:
            found = [f"{folder.name}: {what}" for folder in folders() for what in problems(folder)]
            if not found and (HERE / "README.md").read_text() != written((HERE / "README.md").read_text()):
                found.append("the list in README.md is old: python3 research/index.py write")
            print("\n".join(found) or f"{len(folders())} patches, all in order")
            return bool(found)
        case ["write"]:
            (HERE / "README.md").write_text(written((HERE / "README.md").read_text()))
            return 0
        case ["prove", *names]:
            return prove(names)
        case ["table", file]:
            print(table(json.loads(Path(file).read_text())))
            return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
