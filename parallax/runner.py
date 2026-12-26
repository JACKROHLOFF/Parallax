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

import ctypes
import ctypes.util
import os
import platform
import plistlib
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

LOADS = 120  # seconds until the explorer, which comes before everything else, must have said a word
STARTS = 12  # so often an application is started again after it died, before the rest is left open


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


class Display:
    """A private X server, so that only this application's windows are on it. ``missing`` says why windows can't be seen."""

    def __init__(self):
        self.process = self.name = None
        self.missing = " and ".join(name for name, there in (("Xvfb", shutil.which("Xvfb")), ("libX11", ctypes.util.find_library("X11"))) if not there)

    def __enter__(self) -> "Display":
        if not self.missing:
            reader, writer = os.pipe()
            command = ["Xvfb", "-displayfd", str(writer), "-screen", "0", "1280x800x24", "-nolisten", "tcp"]
            self.process = subprocess.Popen(command, pass_fds=[writer], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            os.close(writer)
            with os.fdopen(reader) as file:
                number = file.readline().strip()
            self.name = f":{number}" if number else None
        return self

    def __exit__(self, *_):
        if self.process:
            self.process.terminate()
            self.process.wait()

    def windows(self) -> list[tuple[int, int]] | None:
        """The sizes of the visible windows of at least 50 by 50 pixels, or None if they can't be seen."""
        if not self.name:
            return None
        x = ctypes.CDLL(ctypes.util.find_library("X11"))
        x.XOpenDisplay.restype = ctypes.c_void_p
        display = x.XOpenDisplay(self.name.encode())
        if not display:
            return None
        display = ctypes.c_void_p(display)
        ignore = _ERROR_HANDLER(lambda *_: 0)  # a window may be gone before it is asked for its size
        x.XSetErrorHandler(ignore)
        x.XDefaultRootWindow.restype = ctypes.c_ulong
        parent, children, count = ctypes.c_ulong(), ctypes.POINTER(ctypes.c_ulong)(), ctypes.c_uint()
        root = ctypes.c_ulong(x.XDefaultRootWindow(display))
        x.XQueryTree(display, root, ctypes.byref(parent), ctypes.byref(parent), ctypes.byref(children), ctypes.byref(count))
        sizes = []
        for i in range(count.value):
            about = _WindowAttributes()
            if x.XGetWindowAttributes(display, ctypes.c_ulong(children[i]), ctypes.byref(about)) and about.map_state == 2:
                if about.width >= 50 and about.height >= 50:
                    sizes.append((about.width, about.height))
        if children:
            x.XFree(children)
        x.XCloseDisplay(display)
        return sizes


_ERROR_HANDLER = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p)


class _WindowAttributes(ctypes.Structure):
    """XWindowAttributes of Xlib.h"""

    _fields_ = [
        *((name, ctypes.c_int) for name in ("x", "y", "width", "height", "border_width", "depth")),
        *((name, ctypes.c_void_p) for name in ("visual", "root")),
        *((name, ctypes.c_int) for name in ("class_", "bit_gravity", "win_gravity", "backing_store")),
        *((name, ctypes.c_ulong) for name in ("backing_planes", "backing_pixel")),
        ("save_under", ctypes.c_int),
        ("colormap", ctypes.c_ulong),
        *((name, ctypes.c_int) for name in ("map_installed", "map_state")),
        *((name, ctypes.c_long) for name in ("all_event_masks", "your_event_mask", "do_not_propagate_mask")),
        ("override_redirect", ctypes.c_int),
        ("screen", ctypes.c_void_p),
    ]


def run(app: Path, version: str, layer: Layer | None = None, seconds: float = 30, name: str | None = None, log_to: Path | None = None, explorer: Path | None = None, damage: str | None = None, functions: int = 200, keep_home: bool = False) -> Run:
    """Start the application, watch it for a while, end it.

    LOG_TO: a file for all that it wrote. EXPLORER: the library that tries its functions (``build.explorer``), at most FUNCTIONS of them. DAMAGE: a method that is to do nothing, to see whether that is noticed.
    An application remembers its settings, and a run must not depend on the one before. So each run gets an empty home folder, unless KEEP_HOME.
    """
    if damage and not explorer:
        raise ValueError("damage is planted by the explorer: it can't be left out")
    name, layer = name or Path(app).stem, layer or Layer.named(None)
    windows, log, tried, code, broken = None, "", Exploration(), None, None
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
                if (seen := display.windows()) is not None:
                    windows = max(windows or 0, len(seen))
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
            said = answers.read_text(errors="replace").replace(folder, "/parallax")
            broken = broken or next((line for line in said.splitlines() if line.startswith('{"not broken"')), None)
            before = len(tried.effects) + len(tried.ended)
            tried.read(said, over=code is not None)
            if tried.finished or time.monotonic() >= end or len(tried.effects) + len(tried.ended) == before:
                break
    if log_to:
        Path(log_to).write_text(log)
    if explorer and not tried.loaded and (code in (None, 0) or _REFUSED in log):  # one that died before that may well have died of a missing library
        return Run(name, version, trouble="the explorer couldn't get into the application: it is protected against that, or doesn't see the folder for temporary files")
    if broken:
        return Run(name, version, trouble=f"{damage} can't be broken: {broken}")
    if code not in (None, 0) and not tried.started and not windows and (why := layer.fails()):
        return Run(name, version, trouble=f"the layer itself doesn't start: {why}")
    facts = {"goes on or ends by itself without an error": code in (None, 0) and not tried.ended}
    if windows is not None or tried.started:
        facts["opens a window"] = bool(windows) or tried.window
    if explorer:
        facts |= tried.facts()
    # Whether what isn't mentioned wasn't there, or wasn't reached. An application that never got to its event loop has shown all that it does.
    complete = not explorer or tried.finished and not any(why == "PARALLAX_MOST" for why in tried.left_out.values()) or not tried.started and code is not None
    return Run(name, version, facts, tried.causes + [cause for cause in causes.from_exit(code) + causes.from_log(log)], complete=complete)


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
