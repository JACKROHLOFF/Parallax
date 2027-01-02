"""The Macs that can be asked, whatever they are: a virtual machine, this Mac, another one, or a machine that somebody made otherwise.

Everything above this file sees one thing: a Mac that runs a script and says how it ended. What differs is how one gets there
(a *line*) and what the Mac *is*. The second is never taken from a setting. The Mac is asked, and what it says about itself goes with
each answer: a virtual machine registered as a native Mac is refused, and a Linux computer that plays one in the tests can't
be taken for macOS.
"""

from __future__ import annotations

import io
import json
import os
import platform
import re
import shlex
import signal
import socket
import struct
import subprocess
import sys
import tarfile
import threading
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
from pathlib import Path

KINDS = ("virtual", "native")  # what can be registered
HOME = Path(os.environ.get("PARALLAX_MACS") or Path.home() / ".parallax/macs")
NAME = re.compile(r"[a-z0-9][a-z0-9._-]{0,40}")


class NoAnswer(ValueError):
    """The line broke or never stood: nothing is known about the script"""


@dataclass
class Said:
    """How a script ended. code is what a shell would say: 128 and the signal if one ended it. late: it was stopped after its time"""

    code: int
    out: bytes = b""
    err: bytes = b""
    late: bool = False

    @property
    def text(self) -> str:
        return self.out.decode("utf-8", "replace")

    def need(self, what: str) -> str:
        if self.code or self.late:
            raise ValueError(f"{what}: " + ("no end in time" if self.late else f"ended with {self.code}") + f": {(self.err or self.out).decode('utf-8', 'replace').strip()[-400:]}")
        return self.text


# ---- the lines ----

class Line:
    """A way to a Mac. ``user`` decides as whom the script runs; only the lines into our own machines know another one than the usual"""

    def run(self, script: str, given: bytes = b"", seconds: float = 120, hear: Callable[[bytes], None] | None = None) -> Said:
        raise NotImplementedError


def taken(stream: socket.socket, size: int) -> bytes:
    parts = []
    while size:
        part = stream.recv(min(size, 1 << 20))
        if not part:
            raise NoAnswer("the line to the Mac broke")
        parts.append(part)
        size -= len(part)
    return b"".join(parts)


@dataclass
class Socket(Line):
    """To inside/agent.c, which describes the words on this line"""

    path: Path

    def run(self, script, given=b"", seconds=120, hear=None):
        body = script.encode()
        with socket.socket(socket.AF_UNIX) as line:
            line.settimeout(seconds + 30)  # the agent ends it in time. This is for an agent that is gone
            try:
                line.connect(str(self.path))
            except OSError as error:
                raise NoAnswer(f"nobody at {self.path}: {error}") from None
            head = f"{seconds:g} {len(body)} {len(given)}\n".encode() + body

            def give():  # beside the reading: a script may answer before it has read all
                try:
                    line.sendall(head)
                    line.sendall(given)
                except OSError:
                    pass  # the reading side finds out

            giver = threading.Thread(target=give, daemon=True)
            giver.start()
            parts = {b"o": [], b"e": []}
            try:
                while True:
                    kind, size = struct.unpack(">cI", taken(line, 5))
                    what = taken(line, size)
                    if kind == b"x":
                        break
                    if kind == b"o" and hear:
                        hear(what)
                    else:
                        parts[kind].append(what)
            except (TimeoutError, OSError, KeyError) as error:
                raise NoAnswer(f"the line to the Mac broke: {error or type(error).__name__}") from None
            finally:
                # Closed only when nobody uses it any more. Otherwise its number goes to the next file that is opened, and the other thread holds on to that one
                try:
                    line.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass
                giver.join()
        word, _, value = what.decode().partition(" ")
        code = {"exit": 0, "signal": 128}.get(word, 124) + int(value or 0)
        return Said(code, b"".join(parts[b"o"]), b"".join(parts[b"e"]), word == "timeout")


@dataclass
class Command(Line):
    """Any command that takes a script and runs it on a Mac, with {script} where it belongs: ssh, or the tool of a machine that was there before.
    Without a word of its own, {script} goes last. What it can't tell apart (its own failure and the script's) we ask it to mark."""

    words: list[str]

    MARK = "parallax-ended-"

    def run(self, script, given=b"", seconds=120, hear=None):
        # The line may have a way of its own to fail, and ssh ends with the script's code, too. So the end is said in so many words.
        whole = f"( {script}\n); printf '\\n{self.MARK}%d\\n' $?"
        words = [word.replace("{script}", whole) for word in self.words] if any("{script}" in word for word in self.words) else [*self.words, whole]
        kept: list[bytes] = []
        with subprocess.Popen(words, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True) as job:
            late = threading.Event()

            def stop():
                late.set()
                os.killpg(job.pid, signal.SIGKILL)

            watch = threading.Timer(seconds, stop)
            watch.start()
            errors: list[bytes] = []
            others = [threading.Thread(target=lambda: errors.append(job.stderr.read()), daemon=True), threading.Thread(target=self._give, args=(job, given), daemon=True)]
            for one in others:
                one.start()
            tail = b""
            while part := job.stdout.read1(1 << 16):
                tail += part
                if hear and len(tail) > 64:  # the last words may be the mark
                    hear(tail[:-64])
                    tail = tail[-64:]
                elif not hear:
                    kept.append(tail)
                    tail = b""
            job.wait()
            watch.cancel()
            try:
                os.killpg(job.pid, signal.SIGKILL)  # what it left behind, which may still hold its input
            except (ProcessLookupError, PermissionError):
                pass
            for one in others:
                one.join(5)
        out, err = b"".join(kept) + tail, b"".join(errors)
        found = re.search(rb"\n" + self.MARK.encode() + rb"(\d+)\r?\n?$", out)
        if late.is_set():
            return Said(124, out, err, True)
        if not found:
            raise NoAnswer(f"{self.words[0]} gave no end of the script (its own: {job.returncode}): {(err or out).decode('utf-8', 'replace').strip()[-300:]}")
        out = out[: found.start()]
        if hear:
            hear(out)
            out = b""
        return Said(int(found[1]), out, err)

    @staticmethod
    def _give(job, given):
        try:
            job.stdin.write(given)
            job.stdin.close()
        except OSError:
            pass


class Here(Line):
    """This computer itself"""

    def run(self, script, given=b"", seconds=120, hear=None):
        return Command(["/bin/sh", "-c", "{script}"]).run(script, given, seconds, hear)


# ---- what a Mac says about itself ----

# One question, so that all answers belong together. Only what an answer may depend on, and nothing by which one could find its owner: no serial number, no name.
WHO = r"""
say() { printf '%s\t%s\n' "$1" "$2"; }
say system "$(uname -s)"
say machine "$(uname -m)"
say release "$(uname -r)"
say version "$(sw_vers -productVersion 2>/dev/null)"
say extra "$(sw_vers -productVersionExtra 2>/dev/null)"
say build "$(sw_vers -buildVersion 2>/dev/null)"
say model "$(sysctl -n hw.model 2>/dev/null)"
say guest "$(sysctl -n kern.hv_vmm_present 2>/dev/null)"
say processor "$(sysctl -n machdep.cpu.brand_string 2>/dev/null)"
say translated "$(sysctl -n sysctl.proc_translated 2>/dev/null)"
say intel "$(arch -x86_64 /usr/bin/true 2>/dev/null && echo yes)"
say console "$(stat -f %Su /dev/console 2>/dev/null)"
say user "$(id -un)"
say home "$HOME"
say language "$(defaults read -g AppleLanguages 2>/dev/null | tr -d ' \n()\"')"
say locale "$(defaults read -g AppleLocale 2>/dev/null)"
say zone "$(readlink /etc/localtime 2>/dev/null | sed 's,.*zoneinfo/,,')"
say darling "$(test -d /Volumes/SystemRoot && echo yes)"
say prepared "$(cat /usr/local/parallax/prepared 2>/dev/null)"
"""


@dataclass(frozen=True)
class Who:
    """A Mac as it described itself"""

    kind: str  # virtual, native; darling or simulated if it isn't macOS at all
    version: str
    build: str
    machine: str  # the processor: arm64 or x86_64
    model: str = ""
    processor: str = ""
    intel: bool = False  # can it run Intel programs
    desktop: bool = False  # is the one who asks also the one signed in at the screen: without that, AppKit has no window server
    language: str = ""
    locale: str = ""
    zone: str = ""
    prepared: str = ""  # which state of inside/prepare.sh made it, if one did
    private: tuple[str, ...] = field(default=(), compare=False, repr=False)  # the user's name and home folder: to be taken out of each answer, never to be written down

    @property
    def real(self) -> bool:
        return self.kind in KINDS

    def told(self) -> dict:
        return {key: value for key, value in asdict(self).items() if key != "private"}


def read_who(text: str) -> Who:
    said = dict(line.split("\t", 1) for line in text.splitlines() if "\t" in line)
    version, system = said.get("version", ""), said.get("system", "")
    if system != "Darwin":
        kind = "simulated"  # whatever it says besides
    elif said.get("darling"):
        kind = "darling"
    elif not version or not said.get("build"):
        raise NoAnswer("it doesn't say which macOS it is")
    else:
        # Apple's own word for "there is a hypervisor below me". The model says it too, and if the two don't agree we don't know what this is.
        below, model = said.get("guest") == "1", said.get("model", "")
        if below != (model.startswith("VirtualMac") or bool(re.match(r"VMware|Parallels|QEMU", model))) and said.get("machine") == "arm64":
            raise ValueError(f"is this a virtual machine? kern.hv_vmm_present says {said.get('guest') or 'nothing'}, the model is {model or 'unknown'}")
        kind = "virtual" if below else "native"
    processor = "arm64" if said.get("translated") == "1" else said.get("machine", "")  # a shell that runs as an Intel program hides what it runs on
    extra = said.get("extra", "")
    return Who(kind, version + (f" {extra}" if extra else ""), said.get("build", ""), processor, said.get("model", ""), said.get("processor", ""), said.get("intel") == "yes",
               bool(said.get("user")) and said.get("console") == said.get("user"), said.get("language", ""), said.get("locale", ""), said.get("zone", ""), said.get("prepared", ""),
               tuple(one for one in (said.get("home", ""), said.get("user", "")) if len(one) > 2 and one not in ("root", "/var/root")))


# ---- a Mac that can be asked ----

@dataclass
class Session:
    """A Mac that is there now"""

    name: str
    line: Line
    who: Who
    place: str  # a folder there, empty at the start and gone at the end

    def run(self, script: str, given: bytes = b"", seconds: float = 120, hear=None) -> Said:
        return self.line.run(script, given, seconds, hear)

    def put(self, files: dict[str, bytes | Path], to: str) -> None:
        """name -> contents, or the file that has them. Programs stay programs; whose files they were isn't told."""
        out = io.BytesIO()
        with tarfile.open(fileobj=out, mode="w", format=tarfile.USTAR_FORMAT) as all_of_it:
            for name, what in files.items():
                data = what.read_bytes() if isinstance(what, Path) else what
                one = tarfile.TarInfo(name)
                one.size, one.mode = len(data), 0o755 if isinstance(what, Path) and os.access(what, os.X_OK) else 0o644
                all_of_it.addfile(one, io.BytesIO(data))
        self.run(f"mkdir -p {shlex.quote(to)} && tar -xf - -C {shlex.quote(to)}", out.getvalue(), 600).need(f"copying to {self.name}")

    def clean(self, text: str) -> str:
        """An answer without the traces of who was asked: that isn't macOS's answer, and it is nobody's business"""
        text = text.replace("/private" + self.place, "<here>").replace(self.place, "<here>")
        if self.who.private and self.who.kind != "virtual":  # the user of a virtual one is nobody
            home, *names = self.who.private
            text = text.replace(home, "~")
            for name in names:
                text = re.sub(rf"(?<![A-Za-z0-9]){re.escape(name)}(?![A-Za-z0-9])", "<user>", text)
        return text


@dataclass
class Mac:
    """One that was registered. kind is what its owner says; the Mac is asked, too."""

    name: str
    kind: str
    how: str  # made (by Parallax: see machines.py), here, command
    words: list[str] = field(default_factory=list)  # of the command
    begin: str = ""  # commands on this computer that start it and throw it away, if somebody else's tool does that
    end: str = ""
    spare: bool = False  # nobody's files are on it, so programs may run there outside of a sandbox: a machine that is thrown away, or an installation that is only for this
    about: dict = field(default_factory=dict)  # of one that Parallax made: image, build, what was done to it

    @property
    def folder(self) -> Path:
        return HOME / self.name

    def save(self) -> None:
        self.folder.mkdir(parents=True, exist_ok=True)
        new = self.folder / "mac.json.new"
        new.write_text(json.dumps(asdict(self), indent=1) + "\n")
        new.replace(self.folder / "mac.json")

    def line(self) -> Line:
        if self.how == "here":
            return Here()
        return Command(self.words) if self.how == "command" else Socket(self.folder / "run/user.sock")

    @contextmanager
    def session(self, ready: bool = False) -> Iterator[Session]:
        """Starts it if it has to be started, makes sure that it is what it was called, and leaves nothing behind. ready: somebody has started it already"""
        from . import machines
        if not ready:
            if self.how == "made":
                machines.up(self)
            elif self.begin:
                done = subprocess.run(self.begin, shell=True, capture_output=True, text=True, timeout=900)
                if done.returncode:
                    raise NoAnswer(f"{self.name} didn't start: {(done.stdout + done.stderr).strip()[-300:]}")
        try:
            line = self.line()
            who = ask_who(line)
            self.check(who)
            place = line.run("umask 077; mktemp -d /tmp/parallax.XXXXXXXX", seconds=30).need(f"a folder on {self.name}").strip()
            if not re.fullmatch(r"/tmp/parallax\.\w+", place):
                raise NoAnswer(f"{self.name} gave no folder: {place[:100]}")
            try:
                yield Session(self.name, line, who, place)
            finally:
                try:
                    line.run(f"rm -rf {place}", seconds=60)
                except NoAnswer:
                    pass  # it is gone, and the folder with it
        finally:
            if not ready:
                if self.how == "made":
                    machines.down(self)
                elif self.end:
                    subprocess.run(self.end, shell=True, capture_output=True, timeout=300)

    def check(self, who: Who) -> None:
        if who.real and who.kind != self.kind:
            raise ValueError(f"{self.name} is registered as {self.kind}, but says that it is {who.kind}. Its answers would stand under a wrong name")
        if (wanted := self.about.get("build")) and who.real and who.build != wanted:
            raise ValueError(f"{self.name} was made with {wanted} and now is {who.build}: it has updated itself, or it is another machine")


def ask_who(line: Line) -> Who:
    return read_who(line.run(WHO, seconds=60).need("asking what it is"))


# ---- which ones there are ----

def known() -> dict[str, Mac]:
    return {path.parent.name: Mac(**json.loads(path.read_text())) for path in sorted(HOME.glob("*/mac.json"))}


def get(name: str) -> Mac:
    all_of_them = known()
    if name == "here" and name not in all_of_them:
        return Mac("here", "native", "here")
    if name not in all_of_them:
        raise ValueError(f"no Mac is called {name}" + (f". There are: {', '.join(all_of_them)}" if all_of_them else ": parallax mac make or parallax mac add"))
    return all_of_them[name]


def add(name: str, kind: str, how: str, words: list[str] = (), begin: str = "", end: str = "", spare: bool = False) -> tuple[Mac, Who]:
    """Registers a Mac that is there, after asking it what it is"""
    if not NAME.fullmatch(name):
        raise ValueError("a name has small letters, digits, dots and dashes, 41 at most")
    if name in known():
        raise ValueError(f"there is a Mac called {name} already: {HOME / name}")
    mac = Mac(name, kind, how, list(words), begin, end, spare)
    with mac.session() as session:
        who = session.who
    if not who.real:
        raise ValueError(f"this is no macOS: {who.kind}")
    mac.save()
    return mac, who


def wait(line: Line, seconds: float, alive: Callable[[], bool] = lambda: True) -> float:
    """Until it answers. How long that took"""
    start = time.monotonic()
    while time.monotonic() - start < seconds:
        if not alive():
            raise NoAnswer("it ended before it answered")
        try:
            if line.run("echo here", seconds=5).text.strip() == "here":
                return time.monotonic() - start
        except NoAnswer:
            pass
        time.sleep(0.5)
    raise NoAnswer(f"no answer within {seconds:.0f} seconds")


def on_a_mac() -> bool:
    return sys.platform == "darwin" and platform.machine() in ("arm64", "x86_64")
