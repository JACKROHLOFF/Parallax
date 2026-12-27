"""Run an application once and write down what can be seen.

It knows nothing about the compatibility layer but the command that starts an application, so it works with an
installed Darling, with a development build, with a Mac itself, or with a stand-in for tests. From outside it sees
whether the application goes on, whether it opened a window (with a private X server), and what it wrote. With the
explorer (``inside/explore.m``) it also tries every menu item and control and sees what each one did. An application
that dies on the way is started again and goes on behind the place where it died.

The application's files are somebody else's code. Run it in a container or a virtual machine: Darling is a
compatibility layer, not a sandbox.
"""

from __future__ import annotations

import os
import platform
import plistlib
import re
import shlex
import shutil
import signal
import subprocess
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path

from . import causes
from .explorer import Exploration
from .runs import Run
from .screen import Display

LOADS = 120  # seconds until the explorer, which comes before everything else, must have said a word
STARTS = 12  # so often an application is started again after it died, before the rest is left open
DRAWN = 0.01  # of its pixels must differ from the rest, or a window counts as empty
LOOKS = 1.0  # seconds between two pictures


@dataclass(frozen=True)
class Layer:
    """How to start a macOS program. COMMAND: words with ``{executable}``, and ``{environment}`` where variables for the program can be set. INSIDE: what the program finds this computer's files under."""

    command: str
    inside: str = ""
    variables: dict[str, str] = field(default_factory=dict)  # for the command itself

    @classmethod
    def darling(cls, program: str = "darling", prefix: Path | None = None) -> "Layer":
        """An installed Darling, or one that was built somewhere else. PREFIX: its folder for the state of its Mac, so that two versions don't share one."""
        variables = {"DPREFIX": str(Path(prefix).resolve())} if prefix else {}
        return cls(f"{shlex.quote(program)} shell /usr/bin/env {{environment}} /Volumes/SystemRoot{{executable}}", "/Volumes/SystemRoot", variables)

    @classmethod
    def mac(cls) -> "Layer":
        return cls("/usr/bin/env {environment} {executable}")

    @classmethod
    def named(cls, words: str | None, prefix: Path | None = None) -> "Layer":
        """From a command line: nothing for what this computer has, the path of a ``darling`` program, or a whole command."""
        if words and "{executable}" in words:
            return cls(words, "/Volumes/SystemRoot" if "/Volumes/SystemRoot" in words else "")
        if not words and platform.system() == "Darwin":
            return cls.mac()
        return cls.darling(words or "darling", prefix)

    def fails(self) -> str | None:
        """Does the layer start anything at all? If not: what it says. Asked when an application ends at once, since that may not be the application's fault."""
        program = shlex.split(self.command)[0]
        if "/Volumes/SystemRoot" not in self.command or not self.command.startswith(f"{shlex.quote(program)} shell "):
            return None  # a command of somebody's own: nobody knows what to try
        try:
            done = subprocess.run([program, "shell", "/usr/bin/true"], stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace", timeout=120, env={**os.environ, **self.variables})
        except (OSError, subprocess.TimeoutExpired) as error:
            return str(error)
        return " ".join((done.stderr + done.stdout).split())[-300:] or f"exit code {done.returncode}" if done.returncode else None

    def words(self, executable: Path, environment: dict[str, str]) -> list[str]:
        if environment and "{environment}" not in self.command:
            raise ValueError("the launch command needs {environment} for the explorer")
        out = []
        for word in shlex.split(self.command):
            out += [f"{name}={value}" for name, value in environment.items()] if word == "{environment}" else [word.replace("{executable}", str(executable))]
        return out


def executable(app: Path) -> Path:
    """The program inside of an application bundle, or the file itself."""
    app = Path(app).resolve()
    if app.is_file():
        return app
    info = app / "Contents/Info.plist"
    if not info.exists():
        raise FileNotFoundError(f"{app} has no Contents/Info.plist")
    name = plistlib.loads(info.read_bytes()).get("CFBundleExecutable", app.stem)
    file = app / "Contents/MacOS" / name
    if not file.is_file():
        raise FileNotFoundError(f"{app} names {name} as its program, which isn't there")
    return file


def run(app: Path, version: str, layer: Layer | None = None, seconds: float = 30, name: str | None = None, log_to: Path | None = None, explorer: Path | None = None, damage: str | None = None, functions: int = 200, keep_home: bool = False, picture_to: Path | None = None) -> Run:
    """Start the application, watch it for a while, end it.

    LOG_TO: a file for all that it wrote. PICTURE_TO: a PNG file for its windows, at the moment when they showed the most. EXPLORER: the library that tries its functions (``build.explorer``), at most FUNCTIONS of them. DAMAGE: a method that is to do nothing, to see whether that is noticed.
    An application remembers its settings, and a run must not depend on the one before. So each run gets an empty home folder, unless KEEP_HOME.
    """
    if damage and not explorer:
        raise ValueError("damage is planted by the explorer: it can't be left out")
    name, layer = name or Path(app).stem, layer or Layer.named(None)
    windows, log, tried, code, broken = None, "", Exploration(), None, None
    best, detail, looked = None, 0, 0.0
    end = time.monotonic() + seconds
    with Display() as display, tempfile.TemporaryDirectory(prefix="parallax-") as folder:
        os.chmod(folder, 0o755)
        surroundings = {**os.environ, **layer.variables, **({"DISPLAY": display.name} if display.name else {})}
        home = Path(folder, "run/home")  # two levels: a dialog shows the folder above, whose name mustn't change
        (home / "Library/Preferences").mkdir(parents=True)
        for start in range(STARTS if explorer else 1):
            answers, inner = Path(folder, f"answers-{start}"), {}
            if not keep_home and "{environment}" in layer.command:
                inner = {name: f"{layer.inside}{home}" for name in ("HOME", "CFFIXED_USER_HOME")}
            if explorer:
                library, done = Path(folder, "explore.dylib"), Path(folder, "done")
                shutil.copyfile(explorer, library)
                done.write_text("\n".join(tried.done()))
                answers.touch()
                inner |= {"DYLD_INSERT_LIBRARIES": f"{layer.inside}{library}", "PARALLAX_ANSWERS": f"{layer.inside}{answers}", "PARALLAX_DONE": f"{layer.inside}{done}", "PARALLAX_MOST": str(functions), **({"PARALLAX_BREAK": damage} if damage else {})}
            try:
                command = layer.words(executable(app), inner)
                output = Path(folder, f"output-{start}")
                with output.open("wb") as file:
                    process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=file, stderr=file, env=surroundings, start_new_session=True)
            except (OSError, ValueError) as error:
                return Run(name, version, trouble=f"can't be started: {error}")
            said, last = "", time.monotonic() + min(LOADS, seconds / 2)
            while process.poll() is None and time.monotonic() < end:
                time.sleep(min(0.25, seconds / 20))
                if (seen := display.places()) is not None:
                    windows = max(windows or 0, len(seen))
                if seen and time.monotonic() - looked >= LOOKS:
                    if (picture := display.picture()) and (more := picture.detail()) > detail:
                        best, detail = picture, more
                    looked = time.monotonic()
                said = answers.read_text(errors="replace") if explorer else ""
                if explorer and not said and (time.monotonic() > last or _REFUSED in output.read_text(errors="replace")):
                    break
                if '\n{"finished"' in said or '\n{"stuck"' in said:
                    break
            code = process.poll()
            if code is None:
                _end(process)
            log += output.read_text(errors="replace").replace(folder, "/parallax")  # its name is another one in every run
            if not explorer:
                break
            said = _ANY.sub("/parallax", answers.read_text(errors="replace"))
            broken = broken or next((line for line in said.splitlines() if line.startswith('{"not broken"')), None)
            before = len(tried.effects) + len(tried.ended)
            tried.read(said, over=code is not None)
            if tried.finished or time.monotonic() >= end or len(tried.effects) + len(tried.ended) == before:
                break
    if log_to:
        Path(log_to).write_text(log)
    if picture_to and best:
        Path(picture_to).write_bytes(best.png())
    if explorer and not tried.loaded and (code in (None, 0) or _REFUSED in log):  # one that died before that may well have died of a missing library
        return Run(name, version, trouble="the explorer couldn't get into the application: it is protected against that, or doesn't see the folder for temporary files")
    if broken:
        return Run(name, version, trouble=f"{damage} can't be broken: {broken}")
    if code not in (None, 0) and not tried.started and not windows and (why := layer.fails()):
        return Run(name, version, trouble=f"the layer itself doesn't start: {why}")
    facts = {"goes on or ends by itself without an error": code in (None, 0) and not tried.ended}
    if windows is not None or tried.started:
        facts["opens a window"] = bool(windows) or tried.window
    if best:
        facts["draws something in its windows"] = best.drawn() >= DRAWN
    if explorer:
        facts |= tried.facts()
    # Whether what isn't mentioned wasn't there, or wasn't reached. An application that never got to its event loop has shown all that it does.
    complete = not explorer or tried.finished and not any(why == "PARALLAX_MOST" for why in tried.left_out.values()) or not tried.started and code is not None
    return Run(name, version, facts, tried.causes + [cause for cause in causes.from_exit(code) + causes.from_log(log)], complete=complete)


_ANY = re.compile(re.escape(tempfile.gettempdir()) + r"/parallax-[\w#]{8}(?!\w)")  # the folder of a run, with # for digits, as the explorer writes what windows show
_REFUSED = "could not load inserted library"  # dyld


def _end(process: subprocess.Popen) -> None:
    for kind in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(process.pid, kind)
            process.wait(5)
            return
        except ProcessLookupError:
            return
        except subprocess.TimeoutExpired:
            continue
