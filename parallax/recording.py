"""Puts the same questions to many Macs, and keeps what they answer: see references.py for the form.

A suite is either generated calls by the thousand (lab/compat/calls, asked by lab/compat/calls/drive.py), or a folder of small programs. Each is
built once, here, and every Mac gets that same file: a difference can't come from the compiler then. Each is asked more than once. What
doesn't answer the same way each time is kept apart.
"""

from __future__ import annotations

import datetime
import functools
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
import threading
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

from . import fast, find, machines, macs
from .macs import Mac, NoAnswer, Session
from .references import Reference, Suite, load, span, write

TOP = Path(__file__).resolve().parent.parent
CALLS = TOP / "lab/compat/calls"
PROCESSORS = ("arm64", "x86_64")
ROUNDS = 3
SECONDS = 60  # for one program
LONGEST = 200_000  # of what a program says, in characters
# So that what a program sees of the computer is the same everywhere
SURROUNDINGS = "env -i PATH=/usr/bin:/bin HOME=\"$PWD\" TMPDIR=\"$PWD\" TZ=UTC LANG=en_US.UTF-8"


@dataclass
class Questions:
    """A suite before anybody has answered it"""

    name: str
    sources: list[Path] = field(default_factory=list)  # programs; none: generated calls of the group that stands in the name
    walled: bool = False  # in a sandbox also where nothing could be harmed

    @property
    def group(self) -> str:
        return self.name.removeprefix("calls-") if not self.sources else ""

    @functools.cached_property
    def digest(self) -> str:
        if self.group:  # of the list of calls, which is the same for everybody: their numbers are the names of the questions
            return "md5:" + (CALLS / f"macos/{self.group}.cases.md5").read_text()[:32]
        all_of_it = hashlib.sha256()
        for path in self.sources:
            all_of_it.update(path.name.encode() + b"\0" + hashlib.sha256(path.read_bytes()).digest())
        return "sha256:" + all_of_it.hexdigest()[:24]


def suite(name: str) -> Questions:
    """foundation and appkit: the generated calls. asked, differences: programs of this repository. Otherwise a folder or a file of your own"""
    if name in ("foundation", "appkit", "calls-foundation", "calls-appkit"):
        if not CALLS.is_dir():
            raise ValueError("the generated calls are in the folder lab/ of Parallax's repository: run it from a clone")
        return Questions("calls-" + name.removeprefix("calls-"))
    known = {"asked": (TOP / "lab/compat/asked", False), "differences": (TOP / "research/differences/tests", True)}
    at, walled = known.get(name, (Path(name), False))
    sources = [at] if at.is_file() else sorted(path for path in at.glob("*") if path.suffix in (".m", ".c")) if at.is_dir() else []
    sources = [path for path in sources if "int main(" in path.read_text(errors="replace")]
    if not sources:
        raise ValueError(f"no suite is called {name}, and it is no folder with programs (.m, .c) either. There are: foundation, appkit, {', '.join(known)}")
    return Questions(name if name in known else "programs-" + (re.sub(r"[^a-z0-9]+", "-", at.stem.lower()).strip("-") or "here"), sources, walled)


# ---- building, on a Mac, once for all ----

def flags(source: str) -> list[str]:
    """What a program needs to be built, as its first lines say it: after CFLAGS:, in a command with clang, or not at all. Nothing but frameworks, libraries and the kind of language is taken from there"""
    head = "\n".join(line for line in source.splitlines()[:40] if line.startswith(("//", "/*", " *")))
    given = re.findall(r"(?:CFLAGS:|\blink:|\bclang)\s+([^\n&|;>]*)", head)
    words = " ".join(given).split()
    out: list[str] = []
    for at, word in enumerate(words):
        if word == "-framework" and at + 1 < len(words) and re.fullmatch(r"\w+", words[at + 1]):
            out += [word, words[at + 1]]
        elif re.fullmatch(r"-l\w+|-f(?:no-)?(?:objc-arc|blocks|objc-exceptions)", word):
            out.append(word)
    for name in re.findall(r"^\s*[#@]import\s+<?([A-Z]\w+)[/;]", source, re.M):
        if name not in out:
            out += ["-framework", name]
    pairs = list(dict.fromkeys(zip(out, out[1:]))) if "-framework" in out else []
    out = [word for word in out if word.startswith("-") and word != "-framework"] + [word for pair in pairs if pair[0] == "-framework" for word in pair]
    return out if "-framework" in out else [*out, "-framework", "Foundation"]


@dataclass
class Built:
    programs: dict[tuple[str, str], Path]  # (name, processor) -> file
    failed: dict[tuple[str, str], str]
    how: dict


def compiler() -> dict:
    return {"compiler": machines.call("xcrun", "clang", "--version").splitlines()[0], "sdk": machines.call("xcrun", "--show-sdk-version").strip(), "oldest": "11.0"}


def compile_one(source: Path, out: Path, processor: str, extra: list[str]) -> str:
    """For macOS 11, as the programs for Darling are, so that all versions can run it. What the compiler said if it didn't work"""
    done = subprocess.run(["xcrun", "clang", "-arch", processor, "-w", "-O1", "-mmacosx-version-min=11.0", *extra, "-o", str(out), str(source)], capture_output=True, text=True, errors="replace")
    return "" if done.returncode == 0 else next((line.split("error: ")[-1] for line in done.stderr.splitlines() if "error: " in line), done.stderr.strip()[-200:] or "failed")


def build(questions: Questions, processors: tuple[str, ...], folder: Path, one: Callable[[Path, Path, str, list[str]], str] = compile_one, how: Callable[[], dict] = compiler) -> Built:
    out = Built({}, {}, how())
    if questions.group:
        generate(questions, folder)
        source = folder / f"{questions.group}.m"
        extra = [word for line in source.read_text().splitlines() if line.startswith("// flags: ") for word in line[10:].split()]
        jobs = [(source, questions.group, processor, [*extra, "-fblocks", "-fno-objc-arc", "-framework", "Foundation", "-framework", "Cocoa", "-framework", "CoreFoundation", "-undefined", "dynamic_lookup"]) for processor in processors]
    else:
        jobs = [(source, source.stem, processor, flags(source.read_text(errors="replace"))) for source in questions.sources for processor in processors]

    def work(job):
        source, name, processor, extra = job
        to = folder / f"{name}.{processor}"
        return (name, processor), to, one(source, to, processor, extra)

    with ThreadPoolExecutor(os.cpu_count() or 2) as pool:
        for key, to, wrong in pool.map(work, jobs):
            if wrong:
                out.failed[key] = wrong
            else:
                out.programs[key] = to
    return out


def generate(questions: Questions, folder: Path) -> None:
    """The program and its list of calls, from an open description of macOS's interfaces that is fetched once. The list has to be the one whose numbers everybody uses."""
    kept = macs.HOME / "calls"
    survey = kept / "survey.tsv"
    if not survey.exists():
        at = re.search(r"^at=(\w+)", (TOP / "lab/compat/shape/get.sh").read_text(), re.M)[1]
        open_list = kept / "objc2-generated"
        if not (open_list / ".git/HEAD").exists():
            open_list.mkdir(parents=True, exist_ok=True)
            for words in (["init", "--quiet"], ["remote", "add", "origin", "https://github.com/madsmtm/objc2-generated"]):
                machines.call("git", "-C", open_list, *words)
        machines.call("git", "-C", open_list, "fetch", "--quiet", "--depth", "1", "origin", at, seconds=900)
        machines.call("git", "-C", open_list, "checkout", "--quiet", "FETCH_HEAD")
        new = survey.with_suffix(".new")
        new.write_text(machines.call(sys.executable, CALLS / "survey_open.py", open_list))
        new.replace(survey)
    machines.call(sys.executable, "-B", CALLS / "generate.py", survey, questions.group, folder)
    found = hashlib.md5((folder / f"{questions.group}.cases").read_bytes()).hexdigest()
    if f"md5:{found}" != questions.digest:
        raise ValueError(f"these aren't the calls that the others were asked ({found}): their numbers would mean something else. Delete {kept}")
    (kept / f"{questions.group}.cases").write_bytes((folder / f"{questions.group}.cases").read_bytes())


def calls_by_number(group: str) -> dict[str, str]:
    """12680 -> -[NSString length], if the list of calls is on this computer"""
    for path in (macs.HOME / f"calls/{group}.cases", fast.WORK / f"calls/{group}.cases"):
        if path.exists():
            rows = (line.split("\t") for line in path.read_text().splitlines())
            return {row[0]: f"{row[2]}[{row[1]} {row[3]}] (call {row[0]})" for row in rows}
    return {}


def confirm(paths: list[Path], some: list[Mac], say: Callable[[str], None] = print, one: Callable = compile_one, how: Callable[[], dict] = compiler, ready: bool = False) -> list[dict]:
    """What several Macs say of the tests that fast find wrote, and of their sealed calls. All of them have to agree before a test is worth a repair:
    where they don't, the test asks for one version of macOS, and not for macOS. For each test, what find.Case keeps as checked."""
    files = {path.stem: path for path in paths} | {path.stem + ".sealed": path.with_suffix(".sealed.m") for path in paths if path.with_suffix(".sealed.m").exists()}
    questions = Questions("confirm", list(files.values()), True)
    heard: list[tuple[dict, dict[str, str], dict[str, list[str]], dict]] = []
    with tempfile.TemporaryDirectory(prefix="parallax-") as place:
        built = build(questions, PROCESSORS, Path(place), one, how)

        def work(mac):
            with mac.session(ready) as session:
                for processor in PROCESSORS:
                    if processor == session.who.machine or processor == "x86_64" and session.who.intel:
                        steady, unsteady, _ = ask_programs(session, built, processor, True, find.TIMES, 20, say)
                        heard.append((who_is(session, processor), steady, unsteady, built.failed))

        with ThreadPoolExecutor(machines.MOST) as pool:
            list(pool.map(work, some))
    heard.sort(key=lambda its: (machines.order(its[0]["version"]), its[0]["kind"], its[0]["machine"]))
    return [checked(path.stem, path.stem + ".sealed" in files, heard) for path in paths]


def checked(name: str, has_sealed: bool, heard: list) -> dict:
    on = []
    for who, steady, unsteady, failed in heard:
        result, said = "passes", ""
        for file, prefix in ((name, ""), *(((name + ".sealed", "sealed calls: "),) if has_sealed else ())):
            if (file, who["machine"]) in failed:
                result, said = prefix + "doesn't compile", failed[file, who["machine"]]
            elif file in unsteady:
                result, said = prefix + "changes", " / ".join(json.loads(one)["end"] if one.startswith("{") else one for one in unsteady[file])
            elif (its := json.loads(steady[file]))["end"] != "exit 0":
                result, said = prefix + "fails", " | ".join(its["out"].splitlines()[:3]) or its["end"]
            if result != "passes":
                break
        on.append({"macos": who["version"], "build": who["build"], "kind": who["kind"], "machine": who["machine"], "result": result, "said": said})
    good, bad = ([one for one in on if (one["result"] == "passes") == wanted] for wanted in (True, False))
    out = {"macos": span({one["macos"] for one in on}), "machine": " ".join(sorted({one["machine"] for one in on})), "on": on}
    if not bad:
        return {**out, "result": "passes", "said": ""}
    if not good:
        return {**out, "result": bad[0]["result"], "said": bad[0]["said"]}
    alike = {(one["macos"], one["build"]) for one in good} & {(one["macos"], one["build"]) for one in bad}
    why = "depends on the Mac" if alike else "depends on the version"
    named = lambda some: ", ".join(dict.fromkeys(f"{one['macos']} {one['kind']} {one['machine']}" for one in some))  # noqa: E731
    return {**out, "result": why, "said": f"passes on {named(good)}; not on {named(bad)}: {bad[0]['said']}"}


# ---- asking ----

def merged(rounds: list[dict[str, str]]) -> tuple[dict[str, str], dict[str, list[str]]]:
    """What was the same each time, and what wasn't. A question that one round has no answer to isn't steady either."""
    steady, unsteady = {}, {}
    for key in dict.fromkeys(key for one in rounds for key in one):
        said = [one.get(key, "no answer") for one in rounds]
        if len(set(said)) == 1:
            steady[key] = said[0]
        else:
            unsteady[key] = list(dict.fromkeys(said))
    return steady, unsteady


def walls(questions: Questions, session: Session, spare: bool) -> bool:
    """Is this to run in a sandbox? Always, where somebody's files are."""
    if spare or questions.walled:
        return questions.walled
    if questions.name == "calls-appkit" or any("AppKit" in flags(path.read_text(errors="replace")) for path in questions.sources):
        raise ValueError(f"{session.name} is a Mac that somebody may use, and {questions.name} needs the desktop, which the sandbox keeps away. Ask a machine, or an installation that is only for this (--spare)")
    return True


def ask_programs(session: Session, built: Built, processor: str, walled: bool, rounds: int, seconds: float, say: Callable[[str], None] = print) -> tuple[dict[str, str], dict[str, list[str]], list[str]]:
    """Each in an empty folder that is its home, too. One after the other: they share a pasteboard, a desktop and a clock."""
    programs = {name: path for (name, its), path in built.programs.items() if its == processor}
    at = f"{session.place}/{processor}"
    session.put(programs, at)
    if walled:
        session.put({"walls": find.WALLS.encode()}, session.place)
    heard, trouble = [], []
    for number in range(rounds):
        said = {}
        for name in programs:
            # perl is on every Mac, and timeout isn't. It ends the program in time also where the line can't. If the program can't even start, perl goes on,
            # and would end with 0: so it has to say that, or a test that never ran would have passed
            run = f"{SURROUNDINGS} perl -e 'alarm shift; exec @ARGV; print STDERR qq(parallax: $!\\n); exit 125' {seconds:g} {f'sandbox-exec -f {session.place}/walls ' if walled else ''}{at}/{shlex.quote(name)}"
            work = f"{session.place}/work"
            one = session.run(f"rm -rf {work} && mkdir {work} && cd {work} || {{ echo 'parallax: no folder' >&2; exit 125; }}\n{run}\n", seconds=seconds + 5)
            if one.code == 125 and b"parallax: " in one.err or any(line.startswith(b"sandbox-exec: ") for line in one.err.splitlines()):
                raise NoAnswer(f"{name} couldn't be started on {session.name}: {one.err.decode('utf-8', 'replace').strip().splitlines()[-1][:200]}")
            end = "no end" if one.late or one.code == 142 else f"signal {one.code - 128}" if 128 < one.code < 160 else f"exit {one.code}"
            text = session.clean(one.text)
            if len(text) > LONGEST:
                text = text[:LONGEST] + f"\n... and {len(text) - LONGEST} characters more"
            said[name] = json.dumps({"end": end, "out": text.rstrip("\n")}, ensure_ascii=True)
            if number == 0 and end != "exit 0" and one.err:
                trouble.append(f"{name}: {end}: {session.clean(one.err.decode('utf-8', 'replace')).strip().splitlines()[-1][:300]}")
        heard.append(said)
        say(f"{session.name} {processor}: round {number + 1} of {rounds}, {len(said)} programs")
    return *merged(heard), trouble


def ask_calls(session: Session, questions: Questions, built: Built, folder: Path, processor: str, walled: bool, rounds: int, parts: int = 4, say: Callable[[str], None] = print) -> tuple[dict[str, str], dict[str, list[str]], list[str]]:
    """drive.py starts the program again after each call that ends it, over the same line as everything else"""
    group, cases = questions.group, folder / f"{questions.group}.cases"
    at = f"{session.place}/{processor}"
    session.put({group: built.programs[group, processor], "cases": cases}, at)
    if walled:
        session.put({"walls": find.WALLS.encode()}, session.place)
    heard = []
    for number in range(rounds):
        out = folder / f"{session.name}-{processor}-{number}.tsv"
        before = [sys.executable, "-m", "parallax", "mac", "exec", "--ready", "--seconds", "3600", session.name, "--", *(["sandbox-exec", "-f", f"{session.place}/walls"] if walled else [])]
        done = subprocess.run([sys.executable, "-B", str(CALLS / "drive.py"), f"{at}/{group}", str(cases), str(out), *before], capture_output=True, text=True, errors="replace",
                              env={**os.environ, "GUEST_CASES": f"{at}/cases", "PARTS": str(parts), "PYTHONPATH": str(TOP), "PARALLAX_MACS": str(macs.HOME)})
        if done.returncode:
            raise NoAnswer(f"{session.name}: {(done.stderr or done.stdout).strip()[-300:]}")
        said = dict(line.split("\t", 1) for line in out.read_bytes().decode("utf-8", "replace").split("\n") if "\t" in line)
        heard.append({key: session.clean(answer) for key, answer in said.items()})
        say(f"{session.name} {processor}: round {number + 1} of {rounds}, {done.stdout.strip().splitlines()[-1]}")
    return *merged(heard), []


def who_is(session: Session, processor: str) -> dict:
    """The Mac as it stands beside its answers. An Intel program on an Apple processor is another thing to ask, so that stands there, too"""
    return {**session.who.told(), "machine": processor, "translated": processor != session.who.machine}


def date() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def todo(mac: Mac, questions: list[Questions], folder: Path, rounds: int, processors: tuple[str, ...]) -> list[Questions]:
    """What this Mac hasn't answered yet. Only a machine that Parallax made is known without asking it"""
    if not (wanted := mac.about.get("build")):
        return questions
    having = [one for one in load(folder) if one.who["build"] == wanted and one.who["kind"] == mac.kind]

    def answered(one: Questions, processor: str) -> bool:
        return any(one.name in its.suites and its.suites[one.name].questions == one.digest and its.suites[one.name].rounds >= rounds for its in having if its.who["machine"] == processor)

    can = [processor for processor in processors if processor == "arm64" or mac.about.get("intel")]
    return [one for one in questions if not all(answered(one, processor) for processor in can)]


def record(mac: Mac, questions: list[Questions], built: dict[str, Built], folders: dict[str, Path], to: Path, rounds: int = ROUNDS, processors: tuple[str, ...] = PROCESSORS,
           say: Callable[[str], None] = print, lock: threading.Lock | None = None, ready: bool = False) -> list[Path]:
    """One Mac, several suites, each on a fresh copy of the machine: what one leaves behind must not be seen by the next"""
    out = []
    for one in questions:
        with mac.session(ready) as session:
            walled = walls(one, session, mac.spare)
            for processor in processors:
                if processor != session.who.machine and not (processor == "x86_64" and session.who.intel):
                    continue
                start = time.monotonic()
                its = built[one.name]
                if one.group:
                    if (one.group, processor) not in its.programs:
                        raise ValueError(f"the calls don't compile for {processor}: {its.failed.get((one.group, processor), 'not built')}")
                    steady, unsteady, trouble = ask_calls(session, one, its, folders[one.name], processor, walled, rounds, say=say)
                    program = hashlib.sha256(its.programs[one.group, processor].read_bytes()).hexdigest()[:24]
                else:
                    steady, unsteady, trouble = ask_programs(session, its, processor, walled, rounds, SECONDS, say)
                    program = hashlib.sha256(b"".join(hashlib.sha256(path.read_bytes()).digest() for (_, p), path in sorted(its.programs.items()) if p == processor)).hexdigest()[:24]
                if not steady and not unsteady:
                    raise NoAnswer(f"{mac.name} answered nothing")
                how = {**its.how, "date": date(), "seconds": round(time.monotonic() - start), "mac": mac.name, "trouble": trouble[:50], "not built": {name: why for (name, p), why in its.failed.items() if p == processor}}
                reference = Reference(who_is(session, processor), {one.name: Suite(one.digest, steady, rounds, unsteady, walled, program, how)})
                with lock or threading.Lock():
                    at = write(to, reference)
                out.append(at)
                say(f"{mac.name}: {one.name}: {len(steady)} answers, {len(unsteady)} not steady: {at}")
    return out


def sweep(some: list[Mac], questions: list[Questions], to: Path, rounds: int = ROUNDS, processors: tuple[str, ...] = PROCESSORS, again: bool = False, together: int = machines.MOST,
          say: Callable[[str], None] = print, one: Callable = compile_one, how: Callable[[], dict] = compiler) -> dict[str, str]:
    """Everything that is still missing, on all of these Macs. What went wrong with one is said and doesn't keep the others. Started again, it goes on."""
    jobs = [(mac, left) for mac in some if (left := questions if again else todo(mac, questions, to, rounds, processors))]
    for mac in some:
        if mac not in [job[0] for job in jobs]:
            say(f"{mac.name}: everything is there already")
    wrong: dict[str, str] = {}
    if not jobs:
        return wrong
    lock = threading.Lock()
    with tempfile.TemporaryDirectory(prefix="parallax-") as place:
        built, folders = {}, {}
        for its in {its.name: its for _, left in jobs for its in left}.values():
            folders[its.name] = Path(place, its.name)
            folders[its.name].mkdir()
            say(f"building {its.name}")
            built[its.name] = build(its, processors, folders[its.name], one, how)
            for (name, processor), why in list(built[its.name].failed.items())[:10]:
                say(f"  doesn't compile: {name} ({processor}): {why}")

        def work(job):
            mac, left = job
            for its in left:
                try:
                    record(mac, [its], built, folders, to, rounds, processors, say, lock)
                except (ValueError, OSError, subprocess.SubprocessError) as error:
                    with lock:
                        wrong[f"{mac.name}: {its.name}"] = str(error)
                    say(f"{mac.name}: {its.name} failed: {error}")

        with ThreadPoolExecutor(max(1, min(together, machines.MOST))) as pool:
            list(pool.map(work, jobs))
    return wrong


# ---- what macOS answered before there was this ----

def recorded_before() -> list[Reference]:
    """The answers in lab/compat/calls/macos, as they are used everywhere else: from the lab's own macOS machine (on_mac.sh), asked once"""
    who = {"kind": "virtual", "machine": "arm64", "model": "", "processor": "", "intel": False, "desktop": True, "language": "en-US", "locale": "en_US", "zone": "GMT", "prepared": "", "translated": False}
    import lzma
    out: dict[str, Reference] = {}
    for group in ("foundation", "appkit"):
        answers = CALLS / f"macos/{group}.tsv.xz"
        if not answers.exists():
            continue
        version, number = (CALLS / f"macos/{group}.from").read_text().split()
        said = dict(line.split("\t", 1) for line in lzma.decompress(answers.read_bytes()).decode("utf-8", "replace").split("\n") if "\t" in line)
        reference = out.setdefault(version, Reference({**who, "version": version, "build": number}, origin="lab/compat/calls/macos"))
        reference.suites[f"calls-{group}"] = Suite("md5:" + (CALLS / f"macos/{group}.cases.md5").read_text()[:32], said, how={"date": "2026-12"})
    return list(out.values())


def everything(folder: Path) -> list[Reference]:
    """The recordings in this folder, and those from before, unless the same Mac has answered anew"""
    having = load(folder) if folder.is_dir() else []
    for old in recorded_before():
        new = next((one for one in having if one.name == old.name), None)
        if not new:
            having.append(old)
        else:
            new.suites = {**old.suites, **new.suites}
    return sorted(having, key=lambda one: (machines.order(one.version), one.name))
