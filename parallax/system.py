"""Rebuild a whole subsystem after macOS: ask macOS by the thousand, write its rules down, prove them, then hold Darling to them.

A system is a folder: ``probe.m`` does random things to the subsystem and prints everything that can be seen after each step,
``model.py`` says in Python what macOS's rules are, ``macos/`` holds what macOS answered. docs/systems.md is the way to work.

A probe is called ``probe SEED CASES STEPS [FROM]`` and prints lines of ``CASE start ...`` and ``CASE.STEP what was done | field | field``.
"""

from __future__ import annotations

import ast
import collections
import gzip
import hashlib
import importlib.util
import json
import os
import random
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

MACHINES = Path(os.environ.get("PARALLAX_MACHINES", "~/.config/parallax/machines.json")).expanduser()
LINE = re.compile(r"(\d+)(?:\.(\d+|crash))? (.*)")
GIVE_UP = 25  # crashes in one run
SAMPLE = 40  # sequences that are also run alone
UNSTEADY = 0.02  # of the sequences may be left out because macOS doesn't agree with itself

# A crash costs its own sequence, not those after it, and a program that only crashes ends after a while.
LOOP = """#!/bin/bash
cd "$(dirname "$0")"; n={first}; k=0; : > all
while [ $n -lt {cases} ] && [ $k -lt {give_up} ]; do
  k=$((k+1)); ./probe {seed} {cases} {steps} $n > part 2> errors < /dev/null; rc=$?; cat part >> all
  [ $rc = 0 ] && break
  l=$(tail -1 part | sed 's/[. ].*//'); [ -z "$l" ] && l=$n
  echo "$l.crash $rc $(grep -v '^ ' errors | tail -1 | tr '\\n|' '  ' | cut -c1-200)" >> all; n=$((l+1))
done
cat all
"""

# Each sequence in a process of its own.
ALONE = """#!/bin/bash
cd "$(dirname "$0")"
for n in {alone}; do ./probe {seed} $((n+1)) {steps} $n 2> /dev/null < /dev/null; rc=$?; [ $rc = 0 ] || echo "$n.crash $rc"; done
"""


@dataclass
class System:
    folder: Path
    fields: list[str] = field(default_factory=lambda: ["told", "state"])
    seeds: list[list[int]] = field(default_factory=lambda: [[1, 400, 14]])
    title: str = ""

    @classmethod
    def read(cls, folder: Path) -> System:
        about = folder / "system.json"
        if not about.exists():
            raise ValueError(f"{folder} is no system: system.json is missing (parallax system new {folder})")
        return cls(folder, **json.loads(about.read_text()))

    @property
    def version(self) -> str:
        """Recordings belong to one version of the probe. One from another version is never compared."""
        return hashlib.sha256((self.folder / "probe.m").read_bytes()).hexdigest()[:10]

    def recording(self, seed: int, cases: int, steps: int) -> Path:
        return self.folder / "macos" / f"{seed}-{cases}-{steps}-{self.version}.txt.gz"

    def recordings(self) -> list[Path]:
        return sorted((self.folder / "macos").glob(f"*-{self.version}.txt.gz"))

    def program(self) -> Path:
        """The probe for both processors. Built on a Mac; a built one is kept, so that other computers can use it."""
        built, mark = self.folder / "probe", self.folder / "probe.version"
        if built.exists() and mark.exists() and mark.read_text().strip() == self.version:
            return built
        if sys.platform != "darwin":
            raise ValueError("probe.m changed since probe was built. Building it needs a Mac with Xcode's command line tools.")
        command = ["xcrun", "clang", "-arch", "arm64", "-arch", "x86_64", "-mmacosx-version-min=11.0", "-O1", "-w", "-fobjc-arc", "-framework", "AppKit", "-I", str(Path(__file__).parent / "inside"), "-o", str(built), str(self.folder / "probe.m")]
        done = subprocess.run(command, capture_output=True, text=True)
        if done.returncode:
            raise ValueError("probe.m doesn't compile:\n" + done.stderr[-3000:])
        mark.write_text(self.version + "\n")
        return built


def machine(name: str) -> list[str]:
    known = json.loads(MACHINES.read_text()) if MACHINES.exists() else {}
    if name not in known:
        raise ValueError(f'{MACHINES} names no machine "{name}". It maps names to commands that are called with a folder (and the Darling to use, if one is given), run its go.sh there and print what that prints. See docs/systems.md.')
    return shlex.split(known[name]) if isinstance(known[name], str) else list(known[name])


def ask(system: System, on: str, seed: int, cases: int, steps: int, layer: str | None = None, alone: list[int] | None = None, patience: int = 300) -> str:
    with tempfile.TemporaryDirectory() as folder:
        shutil.copy2(system.program(), Path(folder, "probe"))
        go = Path(folder, "go.sh")
        go.write_text(ALONE.format(alone=" ".join(map(str, alone)), seed=seed, steps=steps) if alone else LOOP.format(seed=seed, cases=cases, steps=steps, first=0, give_up=GIVE_UP))
        go.chmod(0o755)
        done = subprocess.run([*machine(on), folder, *([layer] if layer else [])], capture_output=True, text=True, errors="replace", timeout=patience)
    lines = [line for line in done.stdout.splitlines() if LINE.match(line)]
    if not lines:
        raise ValueError(f'"{on}" answered nothing. This is no result: the machine, its Darling or the probe does not work.\n{(done.stdout + done.stderr)[-800:]}')
    return "\n".join(lines) + "\n"


def split(line: str) -> list[str]:
    """What was done, and the fields after it. The first field, what was told, is often empty."""
    did, _, rest = line.partition(" |")
    return [did.strip(), *(part.strip() for part in rest.split(" | "))] if rest or line.endswith(" |") else [did.strip()]


def read(text: str) -> dict[int, dict]:
    """Of each sequence its steps: -1 is the start, "crash" a crash."""
    found: dict[int, dict] = {}
    for line in text.splitlines():
        if match := LINE.match(line):
            case = found.setdefault(int(match[1]), {})
            if match[2] == "crash":
                case["crash"] = match[3]
            else:
                case[-1 if match[2] is None else int(match[2])] = split(match[3])
    return found


def stored(path: Path) -> str:
    return gzip.decompress(path.read_bytes()).decode()


def verb(what: str) -> str:
    return re.split(r"[( ]", what, maxsplit=1)[0]


@dataclass
class Account:
    """Where the sequences first leave macOS's way. What comes after the first difference says nothing: it may follow from it."""

    sequences: int = 0
    exact: set[int] = field(default_factory=set)
    crashes: list[int] = field(default_factory=list)
    steps: int = 0
    followed: int = 0
    first: dict[tuple[str, str], list[tuple]] = field(default_factory=lambda: collections.defaultdict(list))

    def summary(self) -> str:
        share = 100 * len(self.exact) / max(self.sequences, 1)
        return f"{len(self.exact)} of {self.sequences} sequences as on macOS to the end ({share:.1f}%), {len(self.crashes)} crashed where macOS goes on, {self.followed} of {self.steps} steps before the first difference"

    def show(self, limit: int = 12, examples: int = 1) -> str:
        out = [self.summary()]
        for (what, where), cases in sorted(self.first.items(), key=lambda item: -len(item[1]))[:limit]:
            out.append(f"\n{len(cases):5}  {what}: {where}")
            for case, step, before, there, here in cases[:examples]:
                out.append(f"       {case}.{step} {there[0]}   after: {' | '.join(before[2:])[:150]}\n         macOS    {' | '.join(there[1:])[:260]}\n         here     {' | '.join(here[1:])[:260]}")
        return "\n".join(out)


def compare(there: str, here: str, fields: list[str]) -> Account:
    a, b, account = read(there), read(here), Account()
    for case, steps in sorted(a.items()):
        account.sequences += 1
        left = None
        numbers = sorted(number for number in steps if number != "crash")
        for number in numbers:
            account.steps += 1  # those that macOS reached
            if left is not None:
                continue
            mine, theirs = b.get(case, {}).get(number), steps[number]
            if mine is None:
                died = "crash" in b.get(case, {}) and "crash" not in steps
                left = (number, "crash" if died else "not reached", ["", b.get(case, {}).get("crash", "nothing was printed")])
                if died:
                    account.crashes.append(case)
            elif mine[1:] != theirs[1:]:
                wrong = [fields[i - 1] if i <= len(fields) else f"field {i}" for i in range(1, max(len(mine), len(theirs))) if i >= len(mine) or i >= len(theirs) or mine[i] != theirs[i]]
                left = (number, " and ".join(wrong), mine)
            else:
                account.followed += 1
        if left is None:
            account.exact.add(case)
        else:
            number, where, mine = left
            account.first[verb(steps[number][0]), where].append((case, number, steps.get(number - 1, [""]), steps[number], mine))
    return account


def steady(system: System, seed: int, cases: int, steps: int, on: str = "macos") -> tuple[str, list[int], list[str]]:
    """macOS against itself: the same twice, and some sequences each in a fresh process.

    Where macOS doesn't give the same answer, nobody can be held to it: such sequences are left out. Many of them are a fault of the probe.
    A crash of macOS that comes every time is an answer like any other; nothing after it is compared."""
    once, again = (ask(system, on, seed, cases, steps) for _ in range(2))
    unsure, faults = set(), []
    account = compare(once, again, system.fields)
    unsure |= {case[0] for some in account.first.values() for case in some}
    if unsure:
        faults.append(f"{len(unsure)} of {account.sequences} sequences: macOS doesn't answer the same twice (time, addresses, or an order that isn't fixed is printed):\n{account.show(3)}")
    # If each sequence is changed by those before it, every one of these differs: one that merely starts later would hide that.
    sample = sorted(set(random.Random(seed).sample(range(1, cases), min(SAMPLE, cases - 1))) - unsure) if cases > 1 else []
    alone = compare("".join(line + "\n" for line in once.splitlines() if int(LINE.match(line)[1]) in sample), ask(system, on, seed, cases, steps, alone=sample), system.fields) if sample else Account()
    if dependent := {case[0] for some in alone.first.values() for case in some}:
        faults.append(f"{len(dependent)} of {len(sample)} sequences: a sequence depends on those before it in the same process (a pasteboard, a shared object, a default). Reset that at the start of each case:\n{alone.show(3)}")
        unsure |= dependent if len(dependent) <= UNSTEADY * len(sample) else set(range(cases))
    kept = "".join(line + "\n" for line in once.splitlines() if int(LINE.match(line)[1]) not in unsure)
    return kept, sorted(unsure), faults


# ---- the rules, written as a program

def model_of(source: str, name: str = "model"):
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader=None))
    exec(compile(source, name, "exec"), module.__dict__)
    return module.Model


def follow(model, steps: dict) -> tuple[tuple | None, int]:
    """Where one sequence first leaves the rules (None: nowhere), and how many steps they say nothing about."""
    silent = 0
    try:
        one = model(steps.get(-1, [""]))
        for step in sorted(n for n in steps if n not in (-1, "crash")):
            says = one.step(steps[step][0], steps[step][1:])
            if says is None:
                silent += 1
            elif list(says) != steps[step][1:]:
                return (step, steps.get(step - 1, [""]), steps[step], ["", *says]), silent
    except Exception as problem:  # a model that fails has no answer, which is a wrong one
        return (0, [""], steps.get(0, [""]), ["", f"{type(problem).__name__}: {problem}"]), silent
    return None, silent


def obey(model, cases: dict[int, dict]) -> tuple[set[int], int, dict]:
    """(sequences that go as the model says, steps it has no rule for, first differences by what was done)."""
    good, silent, wrong = set(), 0, collections.defaultdict(list)
    for number, steps in sorted(cases.items()):
        left, unsaid = follow(model, steps)
        silent += unsaid
        if left is None:
            good.add(number)
        else:
            wrong[verb(left[2][0])].append((number, *left))
    return good, silent, wrong


class Plant(ast.NodeTransformer):
    """The mistakes that people make: a wrong comparison, one too many or too few, a condition turned round, a step forgotten, the other end."""

    SWAP = {ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.Eq: ast.NotEq, ast.NotEq: ast.Eq, ast.Is: ast.IsNot, ast.IsNot: ast.Is, ast.In: ast.NotIn, ast.NotIn: ast.In}

    def __init__(self, target: int):
        self.count, self.target, self.what = -1, target, None

    def here(self, node, what: str) -> bool:
        self.count += 1
        if self.count == self.target:
            self.what = (node.lineno, what)
        return self.count == self.target

    def visit_Compare(self, node):
        self.generic_visit(node)
        if type(node.ops[0]) in self.SWAP and self.here(node, f"another comparison: {ast.unparse(node)}"):
            node.ops[0] = self.SWAP[type(node.ops[0])]()
        return node

    def visit_BoolOp(self, node):
        self.generic_visit(node)
        if self.here(node, f"and for or: {ast.unparse(node)}"):
            node.op = ast.Or() if isinstance(node.op, ast.And) else ast.And()
        return node

    def visit_Constant(self, node):
        if type(node.value) is int and self.here(node, f"{node.value + 1} for {node.value}"):
            return ast.copy_location(ast.Constant(node.value + 1), node)
        if type(node.value) is bool and self.here(node, f"{not node.value} for {node.value}"):
            return ast.copy_location(ast.Constant(not node.value), node)
        return node

    def visit_Expr(self, node):
        self.generic_visit(node)
        if isinstance(node.value, ast.Call) and self.here(node, f"forgotten: {ast.unparse(node)}"):
            return ast.copy_location(ast.Pass(), node)
        return node


def _caught(job: tuple) -> tuple | None:
    source, target, cases = job
    plant = Plant(target)
    tree = ast.fix_missing_locations(plant.visit(ast.parse(source)))
    if plant.what is None:
        return None
    try:
        model = model_of(ast.unparse(tree))
    except Exception:
        return (*plant.what, True)

    def enough(*_):
        raise TimeoutError

    signal.signal(signal.SIGALRM, enough)
    try:
        for steps in cases:
            signal.alarm(2)  # a mistake can also never come to an end
            if follow(model, steps)[0]:
                return (*plant.what, True)
    finally:
        signal.alarm(0)
    return (*plant.what, False)


def blind(source: str, cases: list[dict], most: int = 150, seed: int = 0) -> list[tuple[int, str, bool]]:
    """Plants one mistake at a time in the rules and asks whether the recorded sequences would show it. What isn't shown is a blind spot of the probe:
    Darling could be wrong in just that way and every check would pass. Only sequences that the rules get right can tell."""
    counter = Plant(-2)
    counter.visit(ast.parse(source))
    targets = list(range(counter.count + 1))
    random.Random(seed).shuffle(targets)
    good = model_of(source)
    known = [steps for steps in cases if follow(good, steps)[0] is None]
    if not known:
        raise ValueError("the rules are right in no sequence, so planted mistakes can't be told from their own. First: parallax system rules")
    with ProcessPoolExecutor() as pool:
        return sorted(found for found in pool.map(_caught, [(source, target, known) for target in targets[:most]], chunksize=4) if found)


NEW = {
    "probe.m": '''// probe SEED CASES STEPS [FROM]: what the subsystem does under random use, each step with all that can be seen after it.
#import <AppKit/AppKit.h>
#import "probe.h"

int main(int argc, char **argv) {
    PROBE_BEGIN  // for each case: a fresh autorelease pool, and random(n) starts at a number of its own
        // Make one fresh object of the subsystem here, in a random setting. Reset whatever processes share (pasteboard, defaults).
        NSMutableArray *subject = [NSMutableArray array];
        START(@"empty");
        STEPS {
            NSString *did;
            switch (random_(3)) {  // everything a program or a person can do to it, also at the wrong time and with wrong values
                case 0: case 1: did = [NSString stringWithFormat:@"add(%d)", step]; [subject addObject:@(step)]; break;
                default: did = @"removeLast"; ATTEMPT([subject removeLastObject]); break;
            }
            // First what was told (delegate methods, notifications, exceptions, in order: TELL(...)), then the whole state.
            SAY(did, [subject componentsJoinedByString:@","]);
        }
    PROBE_END
}
''',
    "model.py": '''"""The rules of macOS for this system. Parallax proves them against macos/, and plants mistakes in them to find what the probe can't see."""


class Model:
    def __init__(self, start):
        self.items = []

    def step(self, did, seen):
        """What macOS prints for this step, field by field. None: no rule yet. `seen` is macOS's answer, for what the rules don't cover."""
        if did.startswith("add("):
            self.items.append(did[4:-1])
        elif self.items:
            self.items.pop()
        return ["", ",".join(self.items)]
''',
    "notes.md": "# What this system is for macOS\n\nWhich classes, which apps use it, what is left out and why.\n\n## Rules\n\nIn words, each with how many answers of macOS it holds for.\n\n## Traps\n",
}


def new(folder: Path) -> None:
    if folder.exists() and any(folder.iterdir()):
        raise ValueError(f"{folder} exists already")
    (folder / "macos").mkdir(parents=True)
    for name, text in NEW.items():
        (folder / name).write_text(text)
    (folder / "system.json").write_text(json.dumps({"title": folder.name, "fields": ["told", "state"], "seeds": [[1, 400, 14]]}, indent=1) + "\n")


# ---- the commands

def cmd(args) -> int:
    folder = args.folder
    if args.what == "new":
        new(folder)
        print(f"{folder}: edit probe.m, then: parallax system record {folder}")
        return 0
    system = System.read(folder)
    if args.what == "record":
        code = 0
        for plan in [args.sequence] if args.sequence else system.seeds:
            text, unsure, faults = steady(system, *plan)
            for fault in faults:
                print(fault)
            if len(unsure) > plan[1] * UNSTEADY and not args.anyway:
                print(f"not recorded: {plan}")
                code = 2
                continue
            path = system.recording(*plan)
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(gzip.compress(text.encode(), mtime=0))
            print(f"{path.name}: {len(read(text))} sequences, {len(text.splitlines())} lines" + (f", without {len(unsure)} in which macOS doesn't agree with itself" if unsure else ", macOS agrees with itself") + (f"; macOS itself crashes in {crashed}" if (crashed := sum("crash" in case for case in read(text).values())) else ""))
        return code
    texts = [(path.name, stored(path)) for path in system.recordings()]
    if args.what in ("rules", "blind"):
        source = (folder / "model.py").read_text()
        if not texts:
            raise ValueError("nothing is recorded for this version of probe.m: parallax system record")
        if args.what == "rules":
            worst = 0
            for name, text in texts:
                cases = read(text)
                good, silent, wrong = obey(model_of(source), cases)
                worst = max(worst, len(cases) - len(good))
                print(f"{name}: the rules hold in {len(good)} of {len(cases)} sequences" + (f"; no rule for {silent} steps" if silent else ""))
                for what, left in sorted(wrong.items(), key=lambda item: -len(item[1]))[: args.limit]:
                    number, step, before, there, says = left[0]
                    print(f"{len(left):5}  {what}\n       {number}.{step} {there[0]}   after: {' | '.join(before[2:])[:150]}\n         macOS    {' | '.join(there[1:])[:260]}\n         rules    {' | '.join(map(str, says[1:]))[:260]}")
            return 2 if worst else 0
        found = blind(source, [steps for _, text in texts for steps in read(text).values()][: args.most_sequences], args.most)
        missed = [one for one in found if not one[2]]
        print(f"{len(found) - len(missed)} of {len(found)} planted mistakes would be noticed")
        for line, what, _ in missed[: args.limit]:
            print(f"  not noticed: model.py:{line}: {what}")
        return 0
    # check
    plans = [args.sequence] if args.sequence else [[int(n) for n in name.split("-")[:3]] for name, _ in texts]
    if args.unseen:
        # Nobody has looked at these before, so nobody can have repaired towards them.
        _, cases, steps = plans[0] if plans else (1, 400, 14)
        plans = [[random.SystemRandom().randrange(10**6, 10**9), cases, steps]]
    if not plans:
        raise ValueError("nothing is recorded for this version of probe.m: parallax system record, or --unseen with a Mac")
    worst = 0
    for plan in plans:
        path = system.recording(*plan)
        there = stored(path) if path.exists() else ask(system, "macos", *plan)
        now = compare(there, ask(system, args.on, *plan, layer=args.layer), system.fields)
        print(f"\n{' '.join(map(str, plan))}{' (unseen)' if args.unseen else ''}: {now.show(args.limit, args.examples)}")
        if args.before:
            old = compare(there, ask(system, args.on, *plan, layer=args.before), system.fields)
            lost = sorted(old.exact - now.exact)
            print(f"before: {old.summary()}\n{len(now.exact - old.exact)} sequences are as on macOS now that weren't; {len(lost)} no longer are" + (f": {lost[:12]}" if lost else ""))
            worst = max(worst, 1 if lost else 0)
        # No share of good answers makes up for a crash.
        worst = max(worst, 1 if now.crashes else 2 if now.first and worst != 1 else 0)
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            with args.out.open("a") as file:
                file.write(json.dumps({"system": system.folder.name, "probe": system.version, "plan": plan, "unseen": args.unseen, "layer": args.layer, "sequences": now.sequences, "exact": len(now.exact), "crashes": len(now.crashes), "steps": now.steps, "followed": now.followed}) + "\n")
    return worst


def arguments(parser) -> None:
    parser.add_argument("what", choices=("new", "record", "rules", "blind", "check"), help="new: a folder to begin with. record: ask macOS, if it agrees with itself. rules: does model.py say what macOS does? blind: which mistakes would the probe not notice? check: does Darling do what macOS does?")
    parser.add_argument("folder", type=Path, help="the system, e.g. systems/undo")
    parser.add_argument("--sequence", type=int, nargs=3, metavar=("SEED", "CASES", "STEPS"), help="instead of what system.json or macos/ name")
    parser.add_argument("--on", default="darling", help="the machine with Darling (machines.json)")
    parser.add_argument("--layer", help="check: the Darling to use, as the machine wants it named")
    parser.add_argument("--before", help="check: an earlier Darling, to see what got lost")
    parser.add_argument("--unseen", action="store_true", help="check: sequences that nobody has seen yet. Needs a Mac")
    parser.add_argument("--anyway", action="store_true", help="record: also when macOS often doesn't agree with itself")
    parser.add_argument("--out", type=Path, help="check: append the numbers to this file")
    parser.add_argument("--limit", type=int, default=12)
    parser.add_argument("--examples", type=int, default=1)
    parser.add_argument("--most", type=int, default=150, help="blind: how many mistakes")
    parser.add_argument("--most-sequences", type=int, default=1000, help="blind: how many recorded sequences to ask")
