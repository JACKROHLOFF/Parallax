"""The same real task in the same application on macOS and here. Is the work done, and is it kept?

A session is a folder: ``session.json`` holds what was done, how each launch ended and the files that were changed, with their exact content;
``state*/NAME.json`` the state after each step (``inside/state.m``). Nothing is excused because it looks like a time or an identifier. What macOS itself
does differently each time is known from a second session on macOS (``--again``), and what can't be compared is said, not passed over.

Failures: a step that wasn't reached or did nothing, other text in a document, a file that is missing, deleted, added or has other bytes, a launch that
crashed, had to be killed or ended with an error, at whatever moment. Without the evidence for all of this on both sides there is no success.
"""

from __future__ import annotations

import collections
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

RECORDER = 2
# Differences elsewhere in the library are told. Only what an application keeps for its user there is a failure.
KEPT_FOR_THE_USER = re.compile(r"(?!Library/)|Library/Application Support/")


@dataclass
class Session:
    states: dict[str, dict] = field(default_factory=dict)
    files: dict[str, dict] = field(default_factory=dict)
    gone: set[str] = field(default_factory=set)
    launches: list[dict] = field(default_factory=list)
    home: str = ""
    ran_on: str = ""
    lacks: list[str] = field(default_factory=list)  # evidence that isn't there

    @classmethod
    def read(cls, folder: Path) -> Session:
        found, about = cls(), None
        for path in sorted(folder.rglob("*.json")):
            if number := re.search(r"state(\d+)$", path.parent.name):
                found.states[f"{number[1]}.{path.stem}"] = json.loads(path.read_text())
            elif path.name.endswith("session.json"):
                if about is not None:
                    found.lacks.append("there are two session.json")
                about = json.loads(path.read_text())
        if about is None:
            found.lacks.append("session.json is missing: nobody knows what was done, how it ended and which files it left")
            return found
        if about.get("recorder") != RECORDER:
            found.lacks.append(f"it was recorded by another version of the recorder ({about.get('recorder', 1)}, not {RECORDER})")
        if "kept" not in about or "gone" not in about:
            found.lacks.append("which files were changed and deleted isn't recorded")
        found.files, found.gone, found.home = about.get("kept", {}), set(about.get("gone", [])), about.get("home", "")
        found.ran_on = about.get("ran on", "")
        if not found.ran_on:
            found.lacks.append("which system it ran on isn't recorded")
        found.lacks += [f"the file {name} couldn't be read" for name in about.get("unread", [])]
        found.launches = about.get("launches", [])
        script = about.get("script")
        if not found.launches or not script or not any(script):
            found.lacks.append("no step was done")
        for number, steps in enumerate(script or [], 1):
            done = found.launches[number - 1] if number <= len(found.launches) else None
            if done is None:
                found.lacks.append(f"launch {number} never happened")
                continue
            if "exit" not in done or "crashes" not in done or "alive_until_quit" not in done:
                found.lacks.append(f"how launch {number} ended isn't recorded")
            if [step[0] for step in done["steps"]] != steps[: len(done["steps"])]:
                found.lacks.append(f"launch {number} did something else than its script says")
        for name, state in found.states.items():
            if "windows" not in state:
                found.lacks.append(f"{name}: the state couldn't be recorded ({state.get('error', 'no windows in it')})")
            for view in (view for window in state.get("windows", []) for view in window["views"]):
                if "sel" in view and "exact" not in view:
                    found.lacks.append(f"{name}: a document's exact text isn't recorded")
        return found

    def script(self) -> list[list]:
        return [[step[0] for step in launch["steps"]] for launch in self.launches]

    def ended(self) -> list[str]:
        """What is wrong with how the launches ended."""
        wrong = []
        for number, launch in enumerate(self.launches, 1):
            if not launch.get("alive_until_quit", True):
                wrong.append(f"launch {number}: the application ended by itself (exit code {launch.get('exit')})")
            elif launch.get("exit") == "killed":
                wrong.append(f"launch {number}: the application didn't quit and had to be killed")
            elif launch.get("exit", 0) != 0:
                wrong.append(f"launch {number}: the application crashed or failed while it quit (exit code {launch['exit']})")
            wrong += [f"launch {number}: {crash}" for crash in launch.get("crashes", [])]
        return wrong


def roles(state: dict) -> dict[str, dict]:
    """Windows by what they are, not by their title: a title that differs is one difference, not one for everything in the window."""
    found, count = {}, collections.Counter()
    for window in state.get("windows", []):
        kind = ("key " if window["key"] else "") + window["k"]
        count[kind] += 1
        found[kind + (f" {count[kind]}" if count[kind] > 1 else "")] = window
    return found


def documents(state: dict) -> collections.Counter:
    """The texts that a person works on, exactly."""
    return collections.Counter(view["exact"] for window in state.get("windows", []) for view in window["views"] if "sel" in view and view.get("exact"))


def facts(state: dict, home: str) -> set[tuple]:
    tidy = lambda text: (text or "").replace(home, "~") if home else text or ""
    some = {("active", state.get("active")), ("windows", len(state.get("windows", [])))}
    for role, window in roles(state).items():
        some |= {("title", role, tidy(window["title"])), ("first responder", role, window["first"]), ("edited", role, window["edited"])}
        for view in window["views"]:
            text, seen = tidy(view.get("exact", view.get("text", ""))), view["seen"] and view["whole"] > 0.45
            if "rows" in view:
                some |= {("rows", role, view["rows"]), ("selected rows", role, tuple(view["selected"]))}
            if "sel" in view:
                some |= {("selection", role, text[:40], view["sel"]), ("undo", role, bool(view["undo"][0]), view["undo"][1], bool(view["undo"][2]))}
            elif text and seen:
                some.add(("text", role, text))
                if "state" in view:
                    some.add(("button", role, text, view["state"], view["on"]))
    for menu, items in state.get("menu", []):
        some |= {("command", menu, tidy(title), bool(enabled), on) for title, enabled, on, _ in items if title}
    return some


@dataclass
class Account:
    failures: list[str] = field(default_factory=list)
    lacks: list[str] = field(default_factory=list)  # evidence that is missing, or can't be compared
    unsteady: list[str] = field(default_factory=list)  # macOS itself does this differently each time
    differences: list[tuple[str, list, list]] = field(default_factory=list)
    counted: collections.Counter = field(default_factory=collections.Counter)

    def verdict(self) -> tuple[int, str]:
        if self.failures:
            return 1, "FAILED"
        if self.lacks:
            return 3, "NOT ENOUGH EVIDENCE"
        return (2, "the work is done and kept, and other things differ") if self.differences else (0, "as on macOS")


def shown(text: str) -> str:
    """The text, or around its end if it is long, so that what differs there can be seen."""
    return repr(text) if len(text) <= 90 else repr(text[:40]) + " … " + repr(text[-40:])


def apart(a: str, b: str) -> str:
    """Where two texts begin to differ."""
    at = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    return f"from character {at} on {a[max(0, at - 15):at + 25]!r}, but {b[max(0, at - 15):at + 25]!r}"


def compare(there: Session, here: Session, again: Session | None = None) -> Account:
    account = Account()
    for name, session in (("macOS", there), ("here", here), ("the second macOS session", again)):
        if session is not None:
            account.lacks += [f"{name}: {lack}" for lack in session.lacks]
    for session in (there, again):
        account.lacks += [f"macOS, {wrong}: this is no reference" for wrong in (session.ended() if session else [])]
    account.failures += here.ended()
    if there.ran_on and there.ran_on == here.ran_on:
        account.lacks.append(f"both sessions ran on the same system ({here.ran_on}): this compares macOS with itself")

    # What was done, and whether it did anything.
    if there.launches and here.launches:
        mine, theirs = here.script(), there.script()
        for number, steps in enumerate(theirs):
            done = mine[number] if number < len(mine) else []
            if done != steps[: len(done)]:
                account.lacks.append(f"launch {number + 1}: not the same steps on both sides")
            elif len(done) < len(steps):
                account.failures.append(f"launch {number + 1}: {len(steps) - len(done)} of {len(steps)} steps weren't done")
            for place, (step, _, result) in enumerate(there.launches[number]["steps"]):
                if step[0] in ("press", "state") and not result:
                    account.lacks.append(f"macOS, launch {number + 1}: the step {step} did nothing")
                elif place < len(done) and step[0] in ("press", "state") and not here.launches[number]["steps"][place][2]:
                    account.failures.append(f"launch {number + 1}: the step {step} did nothing")
                account.counted["steps"] += 1
        wanted = {f"{number}.{step[1]}" for number, steps in enumerate(theirs, 1) for step in steps if step[0] == "state"}
        account.lacks += [f"macOS: the state {name} isn't there" for name in sorted(wanted - set(there.states))]
        if not wanted:
            account.lacks.append("the script looks at nothing: it has no state")

    # What could be seen.
    gone_there, gone_here = set(), set()
    for step, state in there.states.items():
        if "windows" not in state or "windows" not in here.states.get(step, {"windows": []}):
            continue
        if step not in here.states:
            account.failures.append(f"{step}: not reached")
            continue
        account.counted["states"] += 1
        other = again.states.get(step, {}) if again else None
        wanted, got = documents(state), documents(here.states[step])
        account.counted["documents on the screen"] += sum(wanted.values())
        loose = documents(other) if other else wanted
        for text in wanted - got:
            if text not in loose:
                account.lacks.append(f"{step}: macOS itself shows another text each time: {shown(text)}")
                continue
            instead = next(iter(got - wanted), None)
            account.failures.append(f"{step}: a document should read {shown(text)}" + (f", but reads {shown(instead)}: {apart(text, instead)}" if instead is not None else ", and isn't there"))
        if len(got) > len(wanted) and not wanted - got:
            account.failures += [f"{step}: there is a text that macOS doesn't show: {shown(text)}" for text in got - wanted]
        if state["windows"] and not here.states[step]["windows"]:
            account.failures.append(f"{step}: no window is left")
        a, b = facts(state, there.home), facts(here.states[step], here.home)
        if other:
            c = facts(other, again.home)
            steady = {fact[:2] for fact in a ^ c}
            account.unsteady += [f"{step}: {fact[0]}: {' | '.join(map(str, fact[1:]))}" for fact in sorted(a - c, key=str)]
            a, b = a & c, {fact for fact in b if fact in c or fact[:2] not in steady}
        # Each difference is told once, at the step where it begins.
        lost, extra = (a - b) - gone_there, (b - a) - gone_here
        gone_there, gone_here = a - b, b - a
        if lost or extra:
            account.differences.append((step, sorted(lost, key=str), sorted(extra, key=str)))

    files(account, there, here, again)
    return account


def files(account: Account, there: Session, here: Session, again: Session | None) -> None:
    """What is on the disk, byte for byte."""
    same = lambda a, b: a["sha256"] == b["sha256"] and a["bytes"] == b["bytes"]
    missing = [name for name in there.files if name not in here.files]
    added = [name for name in here.files if name not in there.files]
    lost, extra = [], []
    for name, one in there.files.items():
        account.counted["files"] += 1
        fails = KEPT_FOR_THE_USER.match(name)
        if name in here.files:
            if same(one, here.files[name]):
                continue
            if again is not None and (name not in again.files or not same(one, again.files[name])):
                (account.lacks if fails else account.unsteady).append(f"the file {name} can't be compared: macOS itself writes it differently each time")
                continue
            a, b = one.get("text"), here.files[name].get("text")
            how = apart(a, b) if a is not None and b is not None else f"{one['bytes']} bytes there, {here.files[name]['bytes']} here, and not the same"
            account.failures.append(f"the file {name} has other content: {how}") if fails else lost.append(("file", name, "other content"))
            continue
        twin = next((other for other in added if same(one, here.files[other])), None)
        if again is not None and name not in again.files and twin:
            # Its name is new each time. The content has to be there all the same.
            added.remove(twin)
            account.unsteady.append(f"the file {name} is named anew each time, here {twin}, with the same content")
            continue
        words = f"the file {name} is missing" + (f"; the same content is in {twin}" if twin else "")
        account.failures.append(words) if fails else lost.append(("file", name, "missing"))
    for name in added:
        account.failures.append(f"there is a file that macOS doesn't leave: {name}") if KEPT_FOR_THE_USER.match(name) else extra.append(("file", name, "added"))
    for name in sorted(here.gone ^ there.gone):
        account.failures.append(f"the file {name} was deleted " + ("here, and not on macOS" if name in here.gone else "on macOS, and not here"))
    account.counted["files deleted"] += len(there.gone)
    if lost or extra:
        account.differences.append(("files of the system", lost, extra))


def cmd(args) -> int:
    account = compare(Session.read(args.macos), Session.read(args.here), Session.read(args.again) if args.again else None)
    code, words = account.verdict()
    print(f"{words}. Compared: " + ", ".join(f"{number} {what}" for what, number in account.counted.items()) + (f"; macOS twice: {len(account.unsteady)} things differ by themselves" if args.again else "; macOS once, so what it does differently each time isn't known"))
    for title, some in (("failure", account.failures), ("evidence", account.lacks), ("macOS differs by itself", account.unsteady[: args.limit] if args.again else [])):
        for one in some[: args.limit]:
            print(f"  {title}: {one}")
        if len(some) > args.limit:
            print(f"  {title}: {len(some) - args.limit} more (--limit)")
    for step, lost, extra in account.differences[: args.steps]:
        print(f"{step}: first differences")
        for sign, some in (("macOS", lost), ("here ", extra)):
            for fact in some[: args.limit]:
                print(f"    {sign}  {fact[0]}: {' | '.join(map(str, fact[1:]))[:170]}")
    return code


def arguments(parser) -> None:
    parser.add_argument("macos", type=Path, metavar="MACOS", help="the session on macOS")
    parser.add_argument("here", type=Path, metavar="HERE", help="the same session on the layer")
    parser.add_argument("--again", type=Path, metavar="MACOS", help="a second session on macOS, which shows what it does differently each time. Without it nothing is excused")
    parser.add_argument("--steps", type=int, default=3, help="for how many steps to list differences (default: %(default)s)")
    parser.add_argument("--limit", type=int, default=12)
