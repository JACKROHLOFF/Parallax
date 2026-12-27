"""Darling's Foundation and AppKit as an ordinary Linux process: change a line, see what it does, seconds later.

The machinery is in ``lab/parallel/bare``: it takes the flags of each file from Darling's own CMake description, compiles the
files, and lets a small loader put the objects together in memory. This module makes it easy to use, and adds ``prove``: does
a patch's own test fail without the patch and pass with it?

What it can't show: the kernel, servers, a real screen. A repair that works here still has to be tried in Darling.
"""

from __future__ import annotations

import ctypes
import json
import os
import re
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent / "lab/parallel/bare"
WORK = Path(os.environ.get("PARALLAX_FAST") or Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "parallax/fast")
GROUPS = ("foundation", "appkit")

# What is needed, and the package of Ubuntu 24.04 that has it
PROGRAMS = {"clang": "clang", "clang++": "clang", "cmake": "cmake", "make": "make", "g++": "g++", "gcc": "gcc", "git": "git", "patch": "patch"}
HEADERS = {"fontconfig/fontconfig.h": "libfontconfig-dev", "png.h": "libpng-dev", "freetype2/ft2build.h": "libfreetype-dev", "X11/Xlib.h": "libx11-dev", "dbus-1.0/dbus/dbus.h": "libdbus-1-dev"}
LIBRARIES = {
    "libicui18n.so.74": "libicu74", "libxml2.so.2": "libxml2", "libsqlite3.so.0": "libsqlite3-0", "libpng16.so.16": "libpng16-16t64", "libfreetype.so.6": "libfreetype6",
    "libfontconfig.so.1": "libfontconfig1", "libjpeg.so.8": "libjpeg-turbo8", "libtiff.so.6": "libtiff6",
}


def missing(include: Path = Path("/usr/include")) -> dict[str, str]:
    """what isn't there -> the package that brings it"""
    gone = {name: package for name, package in PROGRAMS.items() if not shutil.which(name)}
    gone |= {name: package for name, package in HEADERS.items() if not (include / name).exists()}
    for name, package in LIBRARIES.items():
        try:
            ctypes.CDLL(name)
        except OSError:
            gone[name] = package
    return gone


# ---- patches ----

@dataclass
class Change:
    """One patch, cut into its tests and the rest"""

    path: Path
    files: list[tuple[str, bool, str]] = field(default_factory=list)  # name below the root, is it new, its part of the patch

    @classmethod
    def read(cls, path: Path) -> Change:
        text = path.read_text(errors="surrogateescape")
        text = re.split(r"^-- \n\d+\.\d+", text, maxsplit=1, flags=re.M)[0] if text.startswith("From ") else text  # git's signature
        starts = r"^(?=diff --git )" if re.search(r"^diff --git ", text, re.M) else r"^(?=--- \S+.*\n\+\+\+ )"  # git's form, or that of diff -u
        parts = re.split(starts, text, flags=re.M)[1:]
        change = cls(path)
        for part in parts:
            if not re.search(r"^\+\+\+ ", part, re.M):
                continue  # only a mode, a rename or a picture
            old, new = (re.search(rf"^{sign} (\S+)", part, re.M)[1] for sign in ("---", r"\+\+\+"))
            change.files.append(((old if new == "/dev/null" else new).split("/", 1)[1], old == "/dev/null", part))
        if not change.files:
            raise ValueError(f"{path} holds no change that patch(1) could apply")
        return change

    @staticmethod
    def is_test(name: str) -> bool:
        return "/tests/" in f"/{name}" or "/test/" in f"/{name}"

    @property
    def tests(self) -> list[str]:
        """The programs among its tests"""
        return [name for name, _, _ in self.files if self.is_test(name) and name.endswith((".m", ".mm", ".c"))]

    @property
    def sources(self) -> list[str]:
        return [name for name, _, _ in self.files if not self.is_test(name)]

    def part(self, tests: bool) -> str:
        return "".join(part for name, _, part in self.files if self.is_test(name) == tests)

    def root(self, source: Path) -> Path | None:
        """Patches are made from the top of Darling or from the top of one of its parts. The folder where all the files are, None if there is none."""
        old = [name for name, new, _ in self.files if not new]
        parts = [source, *sorted(p for p in (source / "src/external").glob("*") if p.is_dir())]
        for at in parts:
            if old and all((at / name).is_file() for name in old):
                return at
        return None


def fits(change: Change, root: Path) -> str:
    """Why the patch doesn't apply at this place, or nothing. Exact surroundings only: near enough isn't the same change."""
    new = [name for name, fresh, _ in change.files if fresh and (root / name).exists()]
    if new:
        return f"{new[0]} is there already"
    said = subprocess.run(["patch", "-p1", "-F0", "--dry-run", "--batch", "--forward", "-d", str(root)], input=change.part(True) + change.part(False), capture_output=True, text=True, errors="surrogateescape")
    return "" if said.returncode == 0 else next((line for line in said.stdout.splitlines() if "FAILED" in line or "previously applied" in line or "malformed" in line), "it doesn't apply")


class Applied:
    """Puts parts of a patch into a source and takes them out again, whatever happens: also after a crash, the next time that the lab is used."""

    def __init__(self, root: Path, change: Change, journal: Path):
        self.root, self.change, self.journal = root, change, journal

    def __enter__(self):
        kept = self.journal / "files"
        shutil.rmtree(self.journal, ignore_errors=True)
        kept.mkdir(parents=True)
        listed = []
        for number, (name, new, _) in enumerate(self.change.files):
            if not new:
                shutil.copy2(self.root / name, kept / str(number))
            listed.append([str(self.root / name), None if new else str(kept / str(number))])
        (self.journal / "list.new").write_text(json.dumps(listed))
        (self.journal / "list.new").rename(self.journal / "list")
        return self

    def put(self, tests: bool) -> None:
        if text := self.change.part(tests):
            subprocess.run(["patch", "-p1", "-F0", "--batch", "--forward", "--no-backup-if-mismatch", "-s", "-d", str(self.root)], input=text, text=True, errors="surrogateescape", check=True, capture_output=True)

    def __exit__(self, *_):
        restore(self.journal)


def restore(journal: Path) -> int:
    """Undoes what a proof left behind. The files get today's date, so that they are compiled anew."""
    if not (journal / "list").exists():
        return 0
    listed = json.loads((journal / "list").read_text())
    for name, kept in listed:
        path = Path(name)
        path.unlink(missing_ok=True)
        if kept:
            shutil.copyfile(kept, path)
    shutil.rmtree(journal)
    return len(listed)


# ---- the lab ----

PASSED = ("ok", "ok old")
MEANING = {
    "proven": "its test fails without the change and passes with it",
    "passes anyway": "its test passes without the change: repaired since, or the test doesn't see it",
    "still fails": "its test fails with the change, too",
    "breaks its test": "its test passes without the change and fails with it",
    "doesn't compile": "the changed source doesn't compile",
    "doesn't fit": "it doesn't apply to this source",
    "no test": "it brings no test program",
    "test can't run here": "its test needs what this lab doesn't have",
    "out of reach": "it changes parts of Darling that don't run in this lab, or adds source files",
}


@dataclass
class Proof:
    patch: str
    verdict: str
    detail: str = ""
    tests: dict[str, list[str]] = field(default_factory=dict)  # test -> [without, with]
    seconds: float = 0


def judge(before: dict[str, str], after: dict[str, str]) -> str:
    """Every test must pass at the end, and at least one must have failed at the start."""
    runnable = [name for name in after if after[name] not in ("skip", "needs", "absent")]
    if not runnable:
        return "test can't run here"
    good = lambda some, name: some.get(name) in PASSED  # noqa: E731
    if any(good(before, name) and not good(after, name) for name in runnable):
        return "breaks its test"
    if not all(good(after, name) for name in runnable):
        return "still fails"
    return "passes anyway" if all(good(before, name) for name in runnable) else "proven"


class Lab:
    def __init__(self, work: Path = WORK, source: Path | None = None):
        if not HERE.is_dir():
            raise ValueError("the fast lab is in the folder lab/ of Parallax's repository: run it from a clone (python3 -m parallax fast ...)")
        self.work = work.expanduser().resolve()
        known = self.work / "source"
        if source is None and not known.exists():
            raise ValueError("not set up yet: parallax fast setup --source FOLDER (Darling's source)")
        self.source = (source or Path(known.read_text())).expanduser().resolve()
        if not (self.source / "src/external/cocotron/AppKit").is_dir():
            raise ValueError(f"{self.source} isn't Darling's source with its submodules (src/external/cocotron is empty or missing)")
        if self.work.is_relative_to(self.source):
            raise ValueError("the work folder has to be outside of Darling's source")
        self.env = {**os.environ, "TREE": str(self.source), "WORK": str(self.work), "PYTHONPATH": str(HERE), "PYTHONDONTWRITEBYTECODE": "1"}
        self.journal = self.work / "proof"

    def call(self, *command, **more) -> subprocess.CompletedProcess:
        return subprocess.run([str(word) for word in command], env={**self.env, **more.pop("env", {})}, **more)

    @property
    def ready(self) -> bool:
        return (self.work / "source").exists() and (self.work / "headless.o").exists() and (self.work / "bare").exists()

    def setup(self) -> bool:
        """About two minutes the first time, seconds after that. False: something important didn't compile."""
        self.work.mkdir(parents=True, exist_ok=True)
        old = self.work / "source"
        if old.exists() and old.read_text() != str(self.source):
            raise ValueError(f"{self.work} belongs to {old.read_text()}: give another folder with --work, or delete it")
        restore(self.journal)
        done = self.call("bash", HERE / "new.sh").returncode == 0
        if done:
            old.write_text(str(self.source))
        return done

    def compile(self, quiet: bool = False) -> list[str]:
        """Compiles what changed. What didn't compile."""
        if restore(self.journal):
            print("an interrupted proof was undone first", file=sys.stderr)
        made = self.call(sys.executable, HERE / "cc.py", stderr=subprocess.PIPE, text=True, errors="replace")
        lines = made.stderr.splitlines()
        if made.returncode:
            raise ValueError("the compiler step ended with an error:\n" + "\n".join(lines[-8:]))
        summary = next((line for line in lines if re.match(r"\d+ files, ", line)), "")
        failed = [line.strip() for line in lines if line.startswith("   ")]
        if not quiet:
            print(summary, file=sys.stderr)
        return failed

    def run(self, program: Path, words: list[str]) -> int:
        return self.call("bash", HERE / "run.sh", program.resolve(), *words).returncode

    def calls(self, group: str, classes: str) -> int:
        return self.call("bash", HERE / "calls.sh", group, *([classes] if classes else [])).returncode

    def tests(self, names: list[Path]) -> dict[str, tuple[str, str]]:
        """name -> how it ended (ok, fails, ends, needs, skip, no end), and what it said"""
        listed, out = self.work / "asked.txt", self.work / "tests-some.tsv"
        listed.write_text("\n".join(str(name.relative_to(self.source / "src")) for name in names))
        out.unlink(missing_ok=True)
        self.call(sys.executable, HERE / "tests.py", env={"ONLY": str(listed)}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        rows = [line.split("\t") for line in out.read_text(errors="replace").splitlines()] if out.exists() else []
        said = {row[0]: (row[1], row[2] if len(row) > 2 else "") for row in rows if len(row) > 1}
        return {name.name: said.get(str(name.relative_to(self.source / "src")), ("absent", "")) for name in names}

    def compiled(self) -> set[str]:
        """The files of Darling that this lab runs"""
        known = json.loads((self.work / "index.json").read_text())
        have = {folder.name for folder in (self.work / "obj").iterdir()}
        return {file for target, files in known.items() if {target, target.removesuffix("_obj"), target + "_obj"} & have for file, *_ in files}

    def prove(self, patch: Path, broken: list[str], known: set[str]) -> Proof:
        """``broken``: what doesn't compile without the patch either."""
        start, change = time.time(), Change.read(patch)

        def proof(verdict, detail="", tests=None):
            return Proof(patch.name, verdict, detail, tests or {}, round(time.time() - start, 1))

        root = change.root(self.source)
        if root is None:
            return proof("doesn't fit", "files that it changes aren't there")
        if why := fits(change, root):
            return proof("doesn't fit", why)
        code = [(name, new) for name, new, _ in change.files if not change.is_test(name) and name.endswith((".m", ".mm", ".c", ".cpp", ".cc"))]
        if strange := [name for name, new in code if new or str(root / name) not in known]:
            return proof("out of reach", strange[0])
        if not change.tests:
            return proof("no test")
        names = [root / name for name in change.tests]
        self.compile(quiet=True)  # the source is whole again after an earlier proof, but its objects still hold that patch
        with Applied(root, change, self.journal) as applied:
            applied.put(tests=True)
            before = self.tests(names)
            applied.put(tests=False)
            keep, self.journal = self.journal, self.work / "none"  # compile() would undo it
            try:
                failed = [line for line in self.compile(quiet=True) if line not in broken]
            finally:
                self.journal = keep
            if failed:
                return proof("doesn't compile", failed[0][:300])
            after = self.tests(names)
        first, last = ({name: how for name, (how, _) in some.items()} for some in (before, after))
        verdict = judge(first, last)
        said = next((words for some in ((after,) if verdict in ("still fails", "breaks its test") else (before,)) for how, words in some.values() if how not in PASSED and words), "")
        return proof(verdict, said[:300], {name: [first[name], last[name]] for name in first})
