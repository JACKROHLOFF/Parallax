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
LINE = re.compile(r"(\d+)(?:\.(\d+))? (.*)", re.S)
GIVE_UP = 25  # crashes in one run
SAMPLE = 40  # sequences that are also run alone
UNSTEADY = 0.02  # of the sequences may be left out because macOS doesn't agree with itself
FORMAT = 3  # of a recording

# What the probe prints is its own. What the loop knows begins with "#": every end that isn't a clean one, the last sequence, and where it ran.
# A crash costs its own sequence, not those after it. A program that hangs is stopped, and one that only crashes ends after a while.
LOOP = """#!/bin/bash
cd "$(dirname "$0")"
echo "#ran on $(sw_vers -productVersion 2>/dev/null) $(uname -m)"
for f in AppKit:C Foundation:C CoreFoundation:A; do g=/System/Library/Frameworks/${{f%:*}}.framework/Versions/${{f#*:}}/${{f%:*}}; [ -f $g ] && echo "#library $(cksum < $g) ${{f%:*}}"; done
g=/System/Library/PrivateFrameworks/UIFoundation.framework/Versions/A/UIFoundation; [ -f $g ] && echo "#library $(cksum < $g) UIFoundation"
run() {{ # LAST FIRST: one process, from FIRST to before LAST
  ./probe {seed} $1 {steps} $2 > part 2> errors < /dev/null & p=$!
  ( sleep {hang}; kill -9 $p ) > /dev/null 2>&1 & w=$!
  wait $p 2>/dev/null; rc=$?; kill $w 2>/dev/null; wait $w 2>/dev/null
  cat part; l=$(grep -E '^[0-9]+[. ]' part | tail -1 | sed 's/[. ].*//'); [ -z "$l" ] && l=$2
  if [ $rc != 0 ]; then echo "#crash $l $rc $(grep -v '^ ' errors | tail -1 | tr '\\n' ' ' | cut -c1-200)"; return 1; fi
  if [ $l != $(($1-1)) ]; then echo "#crash $l 0 the program ended by itself"; return 1; fi
}}
"""
ALL = """n=0; k=0; while [ $n -lt {cases} ] && [ $k -lt {give_up} ]; do run {cases} $n && break; k=$((k+1)); n=$((l+1)); done
echo "#end"
"""
# Each sequence in a process of its own.
ALONE = """for n in {alone}; do run $((n+1)) $n; done
echo "#end"
"""


class NoEvidence(ValueError):
    """What is there doesn't allow a statement."""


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
        go.write_text(LOOP.format(seed=seed, steps=steps, hang=int(os.environ.get("PARALLAX_HANG", max(20, patience // 3)))) + (ALONE.format(alone=" ".join(map(str, alone))) if alone else ALL.format(cases=cases, give_up=GIVE_UP)))
        go.chmod(0o755)
        done = subprocess.run([*machine(on), folder, *([layer] if layer else [])], capture_output=True, text=True, errors="replace", timeout=patience)
    text = done.stdout
    trace = Trace(text)
    if not trace.cases:
        raise NoEvidence(f'"{on}" answered nothing. This is no result: the machine, its Darling or the probe does not work.\n{(done.stdout + done.stderr)[-800:]}')
    if not trace.ended:
        raise NoEvidence(f'"{on}" stopped in the middle, after {len(trace.cases)} sequences. What it would have shown is unknown.\n{done.stderr[-500:]}')
    return text


def split(line: str) -> list[str]:
    """What was done, and the fields after it, exactly: spaces belong to the answer. The first field, what was told, begins after one space if there is something."""
    did, _, rest = line.partition(" |")
    if not _:
        return [did]
    fields = rest.split(" | ")
    return [did, fields[0].removeprefix(" "), *fields[1:]]


class Trace:
    """What a run printed, read strictly."""

    def __init__(self, text: str):
        self.cases: dict[int, dict[int, list[str]]] = {}
        self.crashes: list[tuple[int, int, str]] = []  # the sequence, its last step, what is known
        self.strays: list[str] = []  # lines that are no answer, or an answer given twice
        self.about: list[str] = []
        self.ended = False
        for line in text.split("\n"):
            if line.startswith("#"):
                word, _, rest = line[1:].partition(" ")
                if word == "crash":
                    case, code, what = (rest.split(" ", 2) + [""])[:3]
                    self.crashes.append((int(case), max(self.cases.get(int(case), {}), default=-2), f"exit code {code}: {what.strip()}"))
                elif word == "end":
                    self.ended = True
                else:
                    self.about.append(line[1:])
            elif match := LINE.fullmatch(line):
                case, step = int(match[1]), -1 if match[2] is None else int(match[2])
                steps = self.cases.setdefault(case, {})
                if step in steps or step != max(steps, default=-2) + 1:
                    self.strays.append(line)
                else:
                    steps[step] = split(match[3])
            elif line:
                self.strays.append(line)


def read(text: str) -> dict[int, dict[int, list[str]]]:
    return Trace(text).cases


@dataclass
class Recording:
    """What macOS answered, and that it is whole."""

    text: str
    plan: list[int]
    unsure: list[int]

    def pack(self) -> bytes:
        head = {"format": FORMAT, "plan": self.plan, "left out": self.unsure, "sha256": hashlib.sha256(self.text.encode()).hexdigest()}
        return gzip.compress((json.dumps(head) + "\n" + self.text).encode(), mtime=0)

    @classmethod
    def unpack(cls, path: Path) -> Recording:
        try:
            first, _, text = gzip.decompress(path.read_bytes()).decode().partition("\n")
            head = json.loads(first)
            if head["format"] != FORMAT:
                raise ValueError
        except (ValueError, KeyError, TypeError, OSError, EOFError):
            raise NoEvidence(f"{path.name} is no recording of this version of Parallax: record it again") from None
        found = cls(text, head["plan"], head["left out"])
        if head["sha256"] != hashlib.sha256(text.encode()).hexdigest():
            raise NoEvidence(f"{path.name} was changed after it was recorded")
        found.whole(path.name)
        return found

    def whole(self, name: str) -> None:
        _, cases, steps = self.plan
        trace = Trace(self.text)
        crashed = {case for case, _, _ in trace.crashes}
        wanted = set(range(cases)) - set(self.unsure)
        if missing := wanted - set(trace.cases):
            raise NoEvidence(f"{name} lacks {len(missing)} of {len(wanted)} sequences")
        if short := [case for case in wanted - crashed if len(trace.cases[case]) != steps + 1]:
            raise NoEvidence(f"{name}: {len(short)} sequences have another number of steps than planned")
        if not wanted:
            raise NoEvidence(f"{name} holds no sequence")


def verb(what: str) -> str:
    return re.split(r"[( ]", what, maxsplit=1)[0]


@dataclass
class Account:
    """Where the sequences first leave macOS's way. What comes after the first difference says nothing about that system, as it may follow from it. A crash is
    told wherever it comes, also after a difference, after the last step or when the program ends."""

    sequences: int = 0
    exact: set[int] = field(default_factory=set)
    crashes: list[tuple[int, int, str]] = field(default_factory=list)
    steps: int = 0
    followed: int = 0
    strays: list[str] = field(default_factory=list)
    first: dict[tuple[str, str], list[tuple]] = field(default_factory=lambda: collections.defaultdict(list))

    def summary(self) -> str:
        share = 100 * len(self.exact) / max(self.sequences, 1)
        return f"{len(self.exact)} of {self.sequences} sequences as on macOS to the end ({share:.1f}%), {len(self.crashes)} crashes that macOS doesn't have, {self.followed} of {self.steps} steps before the first difference"

    def show(self, limit: int = 12, examples: int = 1) -> str:
        out = [self.summary()]
        out += [f"\nCRASH in sequence {case} after step {step}: {what}" for case, step, what in self.crashes[:limit]]
        out += [f"\nno answer, or one given twice: {line[:200]}" for line in self.strays[:3]] + ([f"  ({len(self.strays)} such lines)"] if len(self.strays) > 3 else [])
        for (what, where), cases in sorted(self.first.items(), key=lambda item: -len(item[1]))[:limit]:
            out.append(f"\n{len(cases):5}  {what}: {where}")
            for case, step, before, there, here in cases[:examples]:
                out.append(f"       {case}.{step} {there[0]}   after: {' | '.join(before[2:])[:150]}\n         macOS    {' | '.join(there[1:])[:260]}\n         here     {' | '.join(here[1:])[:260]}")
        return "\n".join(out)


def compare(there: str, here: str, fields: list[str], only: set[int] | None = None) -> Account:
    """``only``: the sequences to look at, when others were left out on purpose."""
    a, b, account = Trace(there), Trace(here), Account()
    known = {(case, step) for case, step, _ in a.crashes}
    account.crashes = [crash for crash in b.crashes if crash[:2] not in known and (only is None or crash[0] in only)]
    crashed = {case: what for case, _, what in account.crashes}
    account.strays = b.strays
    for case, steps in sorted(a.cases.items()):
        if only is not None and case not in only:
            continue
        account.sequences += 1
        left, mine = None, b.cases.get(case, {})
        for number in sorted(steps):
            account.steps += 1
            if left is not None:
                continue
            if number not in mine:
                left = (number, "crash" if case in crashed else "not reached", ["", crashed.get(case, "nothing was printed")])
            elif mine[number] != steps[number]:
                wrong = ["what was done"] if mine[number][0] != steps[number][0] else []
                wrong += [fields[i - 1] if i <= len(fields) else f"field {i}" for i in range(1, max(len(mine[number]), len(steps[number]))) if i >= len(mine[number]) or i >= len(steps[number]) or mine[number][i] != steps[number][i]]
                left = (number, " and ".join(wrong), mine[number])
            else:
                account.followed += 1
        if left is None and len(mine) > len(steps) and case not in {crash[0] for crash in a.crashes}:
            number = max(steps) + 1
            left = (number, "goes on where macOS has ended", mine[number])
            steps = steps | {number: ["the end"]}
        if left is None and case in crashed:
            number = max(steps) + 1
            left = (number, "crash after the last step", ["", crashed[case]])
            steps = steps | {number: ["the end"]}
        if left is None:
            account.exact.add(case)
        else:
            number, where, got = left
            account.first[verb(steps[number][0]), where].append((case, number, steps.get(number - 1, [""]), steps[number], got))
    for case in sorted(set(b.cases) - set(a.cases)) if only is None else []:
        account.first["a sequence", "that macOS doesn't have"].append((case, -1, [""], [""], b.cases[case].get(-1, [""])))
    return account


def steady(system: System, seed: int, cases: int, steps: int, on: str = "macos") -> tuple[Recording, list[str]]:
    """macOS against itself: the same twice, and some sequences each in a fresh process.

    Where macOS doesn't give the same answer, nobody can be held to it: such sequences are left out, and the recording says which. Many of them are a fault
    of the probe. A crash of macOS that comes every time is an answer like any other; nothing after it is compared."""
    once, again = (ask(system, on, seed, cases, steps) for _ in range(2))
    unsure, faults = set(), []
    for one in (once, again):
        if strays := Trace(one).strays:
            raise NoEvidence(f"the probe prints {len(strays)} lines on macOS that are no answers, or an answer twice: {strays[0][:200]}")
    account, other = compare(once, again, system.fields), compare(again, once, system.fields)
    unsure |= {case[0] for some in (*account.first.values(), *other.first.values()) for case in some} | {case for case, _, _ in account.crashes + other.crashes}
    if unsure:
        faults.append(f"{len(unsure)} of {account.sequences} sequences: macOS doesn't answer the same twice (time, addresses, or an order that isn't fixed is printed):\n{account.show(3)}")
    # If each sequence is changed by those before it, every one of these differs: one that merely starts later would hide that.
    sample = sorted(set(random.Random(seed).sample(range(1, cases), min(SAMPLE, cases - 1))) - unsure) if cases > 1 else []
    alone = compare(once, ask(system, on, seed, cases, steps, alone=sample), system.fields, set(sample)) if sample else Account()
    if dependent := {case[0] for some in alone.first.values() for case in some}:
        faults.append(f"{len(dependent)} of {len(sample)} sequences: a sequence depends on those before it in the same process (a pasteboard, a shared object, a default). Reset that at the start of each case:\n{alone.show(3)}")
        unsure |= dependent if len(dependent) <= UNSTEADY * len(sample) else set(range(cases))
    belongs = lambda line: int(re.match(r"(?:#crash )?(\d+)", line)[1]) if re.match(r"(?:#crash )?\d", line) else None
    kept = "".join(line + "\n" for line in once.split("\n") if line and belongs(line) not in unsure)
    return Recording(kept, [seed, cases, steps], sorted(unsure)), faults


# ---- the rules, written as a program

def model_of(source: str, name: str = "model"):
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader=None))
    exec(compile(source, name, "exec"), module.__dict__)
    return module.Model


def follow(model, steps: dict) -> tuple[tuple | None, int]:
    """Where one sequence first leaves the rules (None: nowhere), and how many steps they say nothing about.
    The rules learn what was done, and never what macOS answered: what merely repeats the answer proves nothing."""
    silent = 0
    try:
        one = model(list(steps.get(-1, [""])))
        for step in sorted(n for n in steps if n != -1):
            says = one.step(steps[step][0])
            if says is None:
                silent += 1
            elif list(says) != steps[step][1:]:
                return (step, steps.get(step - 1, [""]), steps[step], ["", *map(str, says)]), silent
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

    def step(self, did):
        """What macOS prints for this step, field by field and exactly. None: no rule yet, and then nothing is proven."""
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

def recordings(system: System, plans: list[list[int]]) -> list[Recording]:
    """Those that are planned, each of them, whole."""
    found = []
    for plan in plans:
        path = system.recording(*plan)
        if not path.exists():
            raise NoEvidence(f"nothing is recorded for the sequences {plan} with this version of probe.m: parallax system record {system.folder}")
        found.append(Recording.unpack(path))
    if not found:
        raise NoEvidence("system.json plans no sequences")
    return found


def keep(folder: Path | None, name: str, text: str) -> str:
    """The raw answers, so that anybody can count again without the machines. Returns their hash."""
    if folder:
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{name}.txt.gz").write_bytes(gzip.compress(text.encode(), mtime=0))
    return hashlib.sha256(text.encode()).hexdigest()


def judge(there: str, heres: list[str], fields: list[str]) -> tuple[Account, set[int]]:
    """One account of several runs: a crash counts if it came in any of them, and a sequence is right if it was in all of them. And what differs between the runs."""
    accounts = [compare(there, here, fields) for here in heres]
    worst = min(accounts, key=lambda account: (len(account.exact), -len(account.crashes)))
    worst.crashes = list({crash[:2]: crash for account in accounts for crash in account.crashes}.values())
    exact = set.intersection(*(account.exact for account in accounts))
    wavering = {case for here in heres[1:] for cases in compare(heres[0], here, fields).first.values() for case, *_ in cases}
    worst.exact = exact
    worst.strays = max((account.strays for account in accounts), key=len)
    return worst, wavering


def check(system: System, args) -> int:
    plans = [args.sequence] if args.sequence else system.seeds
    if args.unseen:
        # Nobody has looked at these before, so nobody can have repaired towards them.
        _, cases, steps = plans[0]
        plans = [[random.SystemRandom().randrange(10**6, 10**9), cases, steps]]
        there, faults = steady(system, *plans[0])
        if len(there.unsure) > cases * UNSTEADY:
            raise NoEvidence("macOS doesn't agree with itself:\n" + "\n".join(faults))
        there.whole("what macOS answered")
        references = [there]
    else:
        references = recordings(system, plans)
    worst = 0
    for reference in references:
        plan = "-".join(map(str, reference.plan))
        keep(args.keep, f"{system.folder.name}.{plan}.macos", reference.text)
        answers = [ask(system, args.on, *reference.plan, layer=args.layer) for _ in range(max(1, args.times))]
        if Trace(answers[0]).about == Trace(reference.text).about:
            raise NoEvidence(f'"{args.on}" ran on the same system as the reference: {Trace(answers[0]).about}')
        hashes = [keep(args.keep, f"{system.folder.name}.{plan}.{args.name or 'here'}.{number}", text) for number, text in enumerate(answers, 1)]
        now, wavering = judge(reference.text, without(answers, reference.unsure), system.fields)
        print(f"\n{system.folder.name} {plan}{' (unseen)' if args.unseen else ''}, asked {len(answers)} times" + (f", without {len(reference.unsure)} sequences in which macOS doesn't agree with itself" if reference.unsure else "") + f": {now.show(args.limit, args.examples)}")
        if wavering:
            print(f"{len(wavering)} sequences don't go the same way every time here: {sorted(wavering)[:10]}")
        if args.before:
            former = [ask(system, args.on, *reference.plan, layer=args.before) for _ in range(max(1, args.times))]
            hashes += [keep(args.keep, f"{system.folder.name}.{plan}.before.{number}", text) for number, text in enumerate(former, 1)]
            old, _ = judge(reference.text, without(former, reference.unsure), system.fields)
            lost = sorted(old.exact - now.exact)
            print(f"before: {old.summary()}\n{len(now.exact - old.exact)} sequences are as on macOS now that weren't; {len(lost)} no longer are" + (f": {lost[:12]}" if lost else ""))
            worst = max(worst, 1 if lost else 0)
        # No share of good answers makes up for a crash.
        if now.crashes:
            worst = 1
        elif worst == 0 and (len(now.exact) < now.sequences or now.first or now.strays or wavering):
            worst = 2
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            with args.out.open("a") as file:
                row = {"system": system.folder.name, "probe": system.version, "plan": reference.plan, "left out": reference.unsure, "unseen": args.unseen, "name": args.name, "ran on": Trace(answers[0]).about, "sequences": now.sequences, "exact": len(now.exact), "crashes": len(now.crashes), "steps": now.steps, "followed": now.followed, "wavering": len(wavering), "strays": len(now.strays), "answers sha256": hashes}
                if args.before:
                    row["before"] = {"exact": len(old.exact), "crashes": len(old.crashes), "followed": old.followed, "lost since": len(lost)}
                file.write(json.dumps(row) + "\n")
    return worst


def without(answers: list[str], unsure: list[int]) -> list[str]:
    """The same sequences left out as in the recording, with what they crashed on."""
    drop = set(unsure)
    gone = lambda line: (match := re.match(r"(?:#crash )?(\d+)", line)) is not None and int(match[1]) in drop
    return ["\n".join(line for line in text.split("\n") if not gone(line)) for text in answers] if drop else answers


def cmd(args) -> int:
    folder = args.folder
    if args.what == "new":
        new(folder)
        print(f"{folder}: edit probe.m, then: parallax system record {folder}")
        return 0
    system = System.read(folder)
    if args.what == "recount":
        # From what was kept, without any machine.
        there, *heres = (gzip.decompress(Path(file).read_bytes()).decode() for file in args.answers)
        # A Darling has its libraries as files, and says so. macOS has none of these.
        darling = [any(line.startswith("library") for line in Trace(text).about) for text in (there, *heres)]
        if darling != [False] + [True] * len(heres) or not heres:
            raise NoEvidence("first what macOS answered, then what Darling did: these files are in another order, or from elsewhere")
        now, wavering = judge(there, heres, system.fields)
        print(now.show(args.limit, args.examples) + (f"\n{len(wavering)} sequences don't go the same way every time" if wavering else ""))
        return 1 if now.crashes else 2 if len(now.exact) < now.sequences or now.first or now.strays or wavering else 0
    if args.what == "record":
        code = 0
        for plan in [args.sequence] if args.sequence else system.seeds:
            found, faults = steady(system, *plan)
            for fault in faults:
                print(fault)
            if len(found.unsure) > plan[1] * UNSTEADY and not args.anyway:
                print(f"not recorded: {plan}")
                code = 2
                continue
            path = system.recording(*plan)
            found.whole(path.name)
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(found.pack())
            trace = Trace(found.text)
            print(f"{path.name}: {len(trace.cases)} sequences" + (f", without {len(found.unsure)} in which macOS doesn't agree with itself" if found.unsure else ", macOS agrees with itself") + (f"; macOS itself crashes in {len(trace.crashes)}" if trace.crashes else ""))
        return code
    if args.what == "check":
        return check(system, args)
    source = (folder / "model.py").read_text()
    known = recordings(system, [args.sequence] if args.sequence else system.seeds)
    if args.what == "rules":
        worst = 0
        for recording in known:
            cases = read(recording.text)
            good, silent, wrong = obey(model_of(source), cases)
            steps = sum(len(case) - 1 for case in cases.values())
            worst = max(worst, 2 if len(good) < len(cases) or silent else 0)
            print(f"{'-'.join(map(str, recording.plan))}: the rules hold in {len(good)} of {len(cases)} sequences" + (f"; they say nothing about {silent} of {steps} steps, which proves nothing for them" if silent else ""))
            for what, left in sorted(wrong.items(), key=lambda item: -len(item[1]))[: args.limit]:
                number, step, before, there, says = left[0]
                print(f"{len(left):5}  {what}\n       {number}.{step} {there[0]}   after: {' | '.join(before[2:])[:150]}\n         macOS    {' | '.join(there[1:])[:260]}\n         rules    {' | '.join(map(str, says[1:]))[:260]}")
        return worst
    found = blind(source, [steps for recording in known for steps in read(recording.text).values()][: args.most_sequences], args.most)
    missed = [one for one in found if not one[2]]
    print(f"{len(found) - len(missed)} of {len(found)} planted mistakes would be noticed")
    for line, what, _ in missed[: args.limit]:
        print(f"  not noticed: model.py:{line}: {what}")
    return 2 if missed or not found else 0


def arguments(parser) -> None:
    parser.add_argument("what", choices=("new", "record", "rules", "blind", "check", "recount"), help="new: a folder to begin with. record: ask macOS, if it agrees with itself. rules: does model.py say what macOS does? blind: which mistakes would the probe not notice? check: does Darling do what macOS does? recount: the same from answers that were kept, without any machine")
    parser.add_argument("folder", type=Path, help="the system, e.g. systems/undo")
    parser.add_argument("answers", nargs="*", type=Path, help="recount: what macOS answered, and what Darling did, once or more")
    parser.add_argument("--sequence", type=int, nargs=3, metavar=("SEED", "CASES", "STEPS"), help="instead of what system.json names")
    parser.add_argument("--on", default="darling", help="the machine with Darling (machines.json)")
    parser.add_argument("--layer", help="check: the Darling to use, as the machine wants it named")
    parser.add_argument("--before", help="check: an earlier Darling, to see what got lost")
    parser.add_argument("--name", help="check: what to call this Darling in --out and --keep")
    parser.add_argument("--unseen", action="store_true", help="check: sequences that nobody has seen yet. Needs a Mac")
    parser.add_argument("--times", type=int, default=2, help="check: how often to ask Darling (default: %(default)s)")
    parser.add_argument("--keep", type=Path, metavar="FOLDER", help="check: keep the raw answers there")
    parser.add_argument("--anyway", action="store_true", help="record: also when macOS often doesn't agree with itself")
    parser.add_argument("--out", type=Path, help="check: append the numbers to this file")
    parser.add_argument("--limit", type=int, default=12)
    parser.add_argument("--examples", type=int, default=1)
    parser.add_argument("--most", type=int, default=150, help="blind: how many mistakes")
    parser.add_argument("--most-sequences", type=int, default=1000, help="blind: how many recorded sequences to ask")
