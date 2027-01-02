"""The same real task in the same application on macOS and here. Is the work done, and is it kept?

A session is a folder: ``session.json`` holds what was done and the files that the application left, ``state*/NAME.json`` the state after each step
(from ``inside/state.m``). Some differences are failures whatever else is alike: a step that wasn't reached, other text in a document, a file that is
missing or has other content. The rest is listed from the first step on, as a pointer to what to repair next. There is no score.
"""

from __future__ import annotations

import collections
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

NOISE = [(re.compile(r'/(?:private|Volumes|Users|prefix|var|tmp)/[^\s"]*|~/'), "<path>"), (re.compile(r"[0-9A-F]{8}-(?:[0-9A-F]{4}-){3}[0-9A-F]{12}"), "<id>"), (re.compile(r"\b\d{4}-\d\d-\d\d[T ][\d:.-]+Z?"), "<time>"), (re.compile(r"(?<=-)[0-9a-f]{16}(?=/|$)"), "<hash>"), (re.compile(r"\b\d{1,2}:\d\d(?::\d\d)?( ?[AP]M)?\b|\b\d{1,2}/\d{1,2}/\d{2,4}\b|\b\d{1,2} (?:sec|min|hour|day)\w*( ago)?\b"), "<time>")]


def plain(text) -> str:
    for pattern, name in NOISE:
        text = pattern.sub(name, text or "")
    return re.sub(r"[\u2028\u00a0\ufffc]", " ", text).strip()


@dataclass
class Session:
    states: dict[str, dict] = field(default_factory=dict)
    files: dict[str, str] | None = None
    died: list[str] = field(default_factory=list)

    @classmethod
    def read(cls, folder: Path) -> Session:
        found = cls()
        for path in sorted(folder.rglob("*.json")):
            if re.search(r"state(\d+)$", path.parent.name):
                found.states[f"{re.search(r'(\d+)$', path.parent.name)[1]}.{path.stem}"] = json.loads(path.read_text())
            elif path.name.endswith("session.json"):
                about = json.loads(path.read_text())
                found.files = {plain(name): plain(text) for name, text in about["files"].items()}
                found.died = [f"launch {number}" for number, launch in enumerate(about["launches"], 1) if not launch["alive_until_quit"]]
        if not found.states and not found.died:
            raise ValueError(f"{folder} holds no states (state1/NAME.json)")
        return found


def roles(state: dict) -> dict[str, dict]:
    """Windows by what they are, not by their title: a title that differs is one difference, not one for everything in the window."""
    found, count = {}, collections.Counter()
    for window in state.get("windows", []):
        kind = window.get("class") or window["k"] if isinstance(window["k"], str) else "window"
        count[kind] += 1
        found[f"{'key ' if window['key'] is True else ''}{kind}" + (f" {count[kind]}" if count[kind] > 1 else "")] = window
    return found


def documents(state: dict) -> collections.Counter:
    """The texts that a person works on. An empty one is no work."""
    return collections.Counter(plain(view.get("text")) for window in state.get("windows", []) for view in window["views"] if "sel" in view and view.get("length"))


def facts(state: dict) -> set[tuple]:
    some = {("active", state.get("active")), ("windows", len(state.get("windows", [])))}
    for role, window in roles(state).items():
        some |= {("title", role, plain(window["title"])), ("first responder", role, window["first"]), ("edited", role, window["edited"])}
        for view in window["views"]:
            text, seen = plain(view.get("text", "")), view["seen"] and view["whole"] > 0.45
            if "rows" in view:
                some |= {("rows", role, view["rows"]), ("selected rows", role, tuple(view["selected"]))}
            if "sel" in view:
                some |= {("selection", role, text[:40], view["sel"]), ("undo", role, bool(view["undo"][0]), view["undo"][1])}
            elif text and seen:
                some.add(("text", role, text))
                if "state" in view:
                    some.add(("button", role, text, view["state"], view["on"]))
    for menu, items in state.get("menu", []):
        some |= {("command", plain(menu), plain(title), bool(enabled), on) for title, enabled, on, _ in items if plain(title)}
    return some


@dataclass
class Account:
    failures: list[str] = field(default_factory=list)
    differences: list[tuple[str, list, list]] = field(default_factory=list)
    steps: int = 0


def compare(there: Session, here: Session) -> Account:
    account, gone_there, gone_here = Account(steps=len(there.states)), set(), set()
    for name in here.died:
        if name not in there.died:
            account.failures.append(f"the application ended by itself in {name}")
    for step, state in there.states.items():
        if step not in here.states:
            account.failures.append(f"{step}: not reached")
            continue
        wanted, got = documents(state), documents(here.states[step])
        for text in (wanted - got):
            other = next(iter(got - wanted), None)
            account.failures.append(f"{step}: a document should read {text[:70]!r}" + (f", but reads {other[:70]!r}" if other is not None else ", and isn't there"))
        a, b = facts(state), facts(here.states[step])
        # Each difference is told once, at the step where it begins.
        lost, extra = (a - b) - gone_there, (b - a) - gone_here
        gone_there, gone_here = a - b, b - a
        if lost or extra:
            account.differences.append((step, sorted(lost, key=str), sorted(extra, key=str)))
    if there.files is not None and here.files is not None:
        for name, text in there.files.items():
            if name not in here.files:
                account.failures.append(f"the file {name} is missing" + (f"; its content is in {other}" if (other := next((n for n, t in here.files.items() if t == text and text), None)) else ""))
            elif here.files[name] != text:
                account.failures.append(f"the file {name} should hold {text[:70]!r}, but holds {here.files[name][:70]!r}")
        account.failures += [f"there is a file that macOS doesn't leave: {name}" for name in here.files if name not in there.files]
    elif there.files is not None or here.files is not None:
        account.failures.append("the files that the application left are recorded for one side only, so nobody knows whether the work was kept")
    return account


def cmd(args) -> int:
    there, here = Session.read(args.macos), Session.read(args.here)
    if not there.states:
        raise ValueError(f"{args.macos}: nothing was recorded on macOS")
    account = compare(there, here)
    print(f"{'FAILED' if account.failures else 'the work is done and kept'}: {account.steps} steps" + (f", {len(account.failures)} failures" if account.failures else ""))
    for failure in account.failures[: args.limit]:
        print(f"  {failure}")
    for step, lost, extra in account.differences[: args.steps]:
        print(f"{step}: first differences")
        for sign, some in (("macOS", lost), ("here ", extra)):
            for fact in some[: args.limit]:
                print(f"    {sign}  {fact[0]}: {' | '.join(map(str, fact[1:]))[:170]}")
    return 1 if account.failures else 2 if account.differences else 0


def arguments(parser) -> None:
    parser.add_argument("macos", type=Path, metavar="MACOS", help="the session on macOS")
    parser.add_argument("here", type=Path, metavar="HERE", help="the same session on the layer")
    parser.add_argument("--steps", type=int, default=3, help="for how many steps to list differences (default: %(default)s)")
    parser.add_argument("--limit", type=int, default=12)
