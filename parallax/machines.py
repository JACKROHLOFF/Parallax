"""macOS machines that Parallax makes itself, with Apple's Virtualization framework: one for each version, and a fresh copy for each use.

A machine is made once: Apple's restore image, a first start, our agent onto its disk, then inside/prepare.sh in it. What comes out is
the original ("gold"), and it is never started again. Each use takes a copy, which costs no room until it changes, and throws it away. So every
question meets the same Mac, and no answer depends on what was asked before.

Nothing is typed, clicked or asked, and nothing here needs an administrator's password.

Two things decide how this is done:
- macOS sets up a user by itself only from version 27 on. Older ones ignore that and wait in the Setup Assistant. So for all versions the
  agent is put onto the disk from outside, and then the machine is set up by a script in it.
- macOS starts a program at boot only if its description belongs to root, and a disk that is mounted here without an
  administrator gives no file to root. But a file that belongs to root already stays root's when it gets another name and other contents.
"""

from __future__ import annotations

import hashlib
import json
import os
import plistlib
import re
import secrets
import shlex
import shutil
import signal
import subprocess
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from . import build, macs
from .macs import Mac, NoAnswer, Socket

USER = "parallax"
MOST = 2  # Apple allows two macOS machines at a time on one Mac, in its licence and in the framework
DISK, CPUS, MEMORY = 60, 4, 6  # GB, processors, GB. The disk only takes the room that it needs: 25 to 35 GB
PARTS = ("disk.img", "auxiliary", "identity", "model")
APPLE = "https://updates.cdn-apple.com/"
# Files of root's that are on every Mac and that no Mac without a file server or a router needs
SPARE = ("private/etc/afpovertcp.cfg", "private/etc/rtadvd.conf", "private/etc/rmtab", "private/etc/xtab", "private/etc/csh.logout")
THERE = "/usr/local/parallax"  # in a machine: what we put there
STAGES = ("installed", "started", "planted", "prepared")


def call(*words, seconds: float = 300, given: str | None = None) -> str:
    """One of macOS's own programs"""
    done = subprocess.run([str(word) for word in words], input=given, capture_output=True, text=True, errors="replace", timeout=seconds)
    if done.returncode:
        raise ValueError(f"{Path(str(words[0])).name} {words[1] if len(words) > 1 else ''} ended with {done.returncode}: {(done.stderr or done.stdout).strip()[-400:]}")
    return done.stdout


# ---- which versions ----

@dataclass(frozen=True)
class Image:
    version: str
    build: str
    size: int
    sha256: str
    url: str

    @property
    def order(self) -> tuple[int, ...]:
        return order(self.version)


def order(version: str) -> tuple[int, ...]:
    """26.10 comes after 26.9. What isn't a number (a beta's letter) doesn't count"""
    return tuple(int(part) for part in re.findall(r"\d+", version.split(" ")[0])[:3]) + (0,) * (3 - min(3, len(re.findall(r"\d+", version.split(" ")[0]))))


def images() -> list[Image]:
    return sorted((Image(**one) for one in json.loads((build.INSIDE / "images.json").read_text())), key=lambda one: one.order, reverse=True)


def find(wanted: str) -> Image:
    """27 is the newest 27.x, 15.6 the newest 15.6.x; a build (24G90) is exactly that one"""
    numbers = wanted.split(".")
    for one in images():
        if one.build == wanted or one.version == wanted or one.version.split(".")[: len(numbers)] == numbers:
            return one
    raise ValueError(f"macOS {wanted} isn't in the list (parallax mac images). A newer one can be given as a file: --image")


def fetch(image: Image, folder: Path, say: Callable[[str], None] = print) -> Path:
    """Apple's restore image, from Apple, as its size and SHA-256 say it has to be. Goes on where it stopped."""
    if not image.url.startswith(APPLE):
        raise ValueError(f"only from Apple itself: {image.url}")
    folder.mkdir(parents=True, exist_ok=True)
    out = folder / image.url.rsplit("/", 1)[1]
    if out.exists():
        return out  # it only gets this name after it was checked
    part = out.with_suffix(".part")
    have = part.stat().st_size if part.exists() else 0
    if (room := shutil.disk_usage(folder).free) < image.size - have + (40 << 30):
        raise ValueError(f"{room >> 30} GB are free. This needs {(image.size - have >> 30) + 40}: for the image, which goes away again, and for the machine")
    if have < image.size:
        say(f"fetching {image.size / 1e9:.1f} GB from Apple")
        subprocess.run(["curl", "--fail", "--location", "--proto", "=https", "--retry", "20", "--retry-all-errors", "--continue-at", "-", "--progress-bar", "--output", str(part), image.url], check=True)
    say("checking it")
    sum_of_it = hashlib.sha256()
    with part.open("rb") as file:
        while piece := file.read(1 << 24):
            sum_of_it.update(piece)
    if sum_of_it.hexdigest() != image.sha256:
        part.unlink()
        raise ValueError("what came isn't what Apple offered (another SHA-256). It was deleted")
    part.rename(out)
    return out


# ---- the program that holds a machine ----

def tool() -> Path:
    """inside/machine.m, built and signed on this Mac once for each state of its source"""
    sources = [build.INSIDE / name for name in ("machine.m", "virtualization.h", "cocoa.h", "machine.entitlements")]
    state = hashlib.sha256(b"".join(path.read_bytes() for path in sources) + Path(build.__file__).read_bytes()).hexdigest()[:12]
    out = macs.HOME / f"bin/machine-{state}"
    if not out.exists():
        new = build.build(sources[0], out.with_suffix(".new"), "arm64", ("Virtualization",), call("sw_vers", "-productVersion").strip())
        call("codesign", "--sign", "-", "--force", "--entitlements", sources[-1], new)  # the framework works only for programs that say so, and only the system's own tool can write it in
        new.rename(out)
    return out


def agent() -> Path:
    """inside/agent.c for the machines. It is old enough for all of them"""
    source = build.INSIDE / "agent.c"
    out = macs.HOME / f"bin/agent-{hashlib.sha256(source.read_bytes()).hexdigest()[:12]}"
    if not out.exists():
        out.parent.mkdir(parents=True, exist_ok=True)
        new = out.with_suffix(".new")
        call("xcrun", "clang", "-O2", "-Wall", "-arch", "arm64", "-mmacosx-version-min=13.0", "-o", new, source)
        call("codesign", "--sign", "-", "--force", "--identifier", "parallax.agent", new)
        new.rename(out)
    return out


def answers(said: str) -> dict[str, str]:
    """The lines KEY VALUE of inside/machine.m"""
    return {key: value for key, _, value in (line.partition(" ") for line in said.splitlines() if line)}


def ask_tool(*words, seconds: float = 120) -> dict[str, str]:
    done = subprocess.run([str(tool()), *map(str, words)], capture_output=True, text=True, errors="replace", timeout=seconds)
    said = answers(done.stdout)
    if done.returncode or "done" not in said:
        raise ValueError(f"machine {words[0]}: {said.get('failed') or (done.stderr or done.stdout).strip()[-400:] or done.returncode}")
    return said


# ---- running one ----

HELD: dict[int, subprocess.Popen] = {}  # the ones that this process started itself: whoever started a program has to ask for its end, or it stays as a shadow


@dataclass
class Running:
    """A machine in a folder of its own, which holds its parts"""

    folder: Path

    @property
    def pid(self) -> int | None:
        """Of the program that holds it. The number alone could belong to anybody by now, so its command has to name this folder"""
        try:
            number = int((self.folder / "pid").read_text())
            words = subprocess.run(["ps", "-ww", "-o", "command=", "-p", str(number)], capture_output=True, text=True).stdout
        except (OSError, ValueError):
            return None
        if f" run {self.folder}" in words:
            return number
        if number in HELD:
            HELD.pop(number).wait(5)
        return None

    @property
    def root(self) -> Socket:
        return Socket(self.folder / "root.sock")

    @property
    def user(self) -> Socket:
        return Socket(self.folder / "user.sock")

    @property
    def log(self) -> str:
        return (self.folder / "log").read_text(errors="replace") if (self.folder / "log").exists() else ""

    def start(self, *settings: str, word: str = "") -> None:
        if self.pid:
            raise ValueError(f"it runs already: {self.folder}")
        if (others := running()) >= MOST:
            raise ValueError(f"{others} machines run already, and Apple allows {MOST} at a time (parallax mac down)")
        if len(str(self.folder / "user.sock")) > 103:
            raise ValueError(f"the folder's path is too long for a socket, 93 characters at most: {self.folder}. Set PARALLAX_MACS to a shorter one")
        with (self.folder / "log").open("w") as log:
            job = subprocess.Popen([str(tool()), "run", str(self.folder), *settings], stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True, env={**os.environ, "PARALLAX_WORD": word})
        HELD[job.pid] = job
        (self.folder / "pid").write_text(str(job.pid))
        started = time.monotonic()
        while "running" not in (said := answers(self.log)):
            if job.poll() is not None or "failed" in said:
                raise ValueError(f"the machine doesn't start: {said.get('failed') or self.log[-400:]}")
            if time.monotonic() - started > 60:
                self.stop()
                raise ValueError("the machine doesn't start: nothing happened for a minute")
            time.sleep(0.1)

    def gone(self, seconds: float) -> bool:
        end = time.monotonic() + seconds
        while self.pid:
            if time.monotonic() > end:
                return False
            time.sleep(0.1)
        return True

    def stop(self) -> None:
        """At once, as if the power had failed"""
        for number in (signal.SIGTERM, signal.SIGKILL):
            if pid := self.pid:
                os.kill(pid, number)
                if self.gone(15):
                    break
        for name in ("pid", "root.sock", "user.sock"):
            (self.folder / name).unlink(missing_ok=True)

    def shut_down(self) -> None:
        """In good order, as an original has to be"""
        try:
            self.root.run("sync; shutdown -h now", seconds=30)
        except NoAnswer:
            pass  # it may go before it answers
        if not self.gone(180):
            self.stop()
            raise ValueError("the machine doesn't shut down by itself")
        self.stop()


def running() -> int:
    return sum(Running(folder).pid is not None for name in macs.HOME.glob("*") for folder in (name / "run", name / "making") if folder.is_dir())


def copy(here: Path, there: Path) -> None:
    """A machine's parts as APFS clones: done in a moment, and no room is taken before something changes"""
    shutil.rmtree(there, ignore_errors=True)
    there.mkdir(parents=True)
    call("cp", "-c", *(here / part for part in PARTS), there)
    (there / "disk.img").chmod(0o600)  # the original can't be written to, its copy has to be


def up(mac: Mac, *settings: str, seconds: float = 180) -> Running:
    """A fresh copy, and the desktop is there"""
    gold, here = mac.folder / "gold", Running(mac.folder / "run")
    if not (gold / "disk.img").exists():
        raise ValueError(f"{mac.name} was never finished: parallax mac make {mac.name}")
    if here.pid:
        raise ValueError(f"{mac.name} runs already (parallax mac down {mac.name}). Somebody may be using it")
    copy(gold, here.folder)
    here.start(f"cpus={mac.about.get('cpus', CPUS)}", f"memory={mac.about.get('memory', MEMORY)}", "throwaway=yes", *settings)
    try:
        macs.wait(here.user, seconds, lambda: here.pid is not None)
    except NoAnswer as error:
        said = here.log[-300:]
        down(mac)
        raise NoAnswer(f"{mac.name} started, but nobody signed in answers: {error}. {said}") from None
    return here


def down(mac: Mac) -> None:
    here = Running(mac.folder / "run")
    here.stop()
    if not here.pid:
        shutil.rmtree(here.folder, ignore_errors=True)


# ---- making one ----

def settled(disk: Path, least: float, most: float, quiet: float = 40, alive: Callable[[], bool] = lambda: True) -> None:
    """Waits until macOS has stopped unpacking itself: its disk doesn't grow any more. That is all one can see before there is an agent."""
    start = last = time.monotonic()
    size = 0
    while time.monotonic() - start < most:
        if not alive():
            raise ValueError("the machine ended during its first start")
        now = disk.stat().st_blocks * 512
        if now > size + (32 << 20):
            size, last = now, time.monotonic()
        if time.monotonic() - start > least and time.monotonic() - last > quiet:
            return
        time.sleep(2)
    raise ValueError(f"macOS was still busy after {most / 60:.0f} minutes")


JOB = {"Label": "parallax.root", "ProgramArguments": [f"{THERE}/agent", "vsock", "7311"], "RunAtLoad": True, "KeepAlive": True, "ProcessType": "Interactive"}


class Mounted:
    """The data volume of a machine that is off, as a folder here"""

    def __init__(self, disk: Path, at: Path):
        self.disk, self.at, self.whole = disk, at, ""

    def __enter__(self) -> Path:
        try:
            parts = plistlib.loads(call("hdiutil", "attach", "-plist", "-nomount", "-imagekey", "diskimage-class=CRawDiskImage", self.disk).encode())["system-entities"]
            names = [one["dev-entry"] for one in parts]
            self.whole = next((one["dev-entry"] for one in parts if one.get("content-hint") == "GUID_partition_scheme"), names[0])
            containers = plistlib.loads(call("diskutil", "apfs", "list", "-plist").encode())["Containers"]
            volume = next((volume["DeviceIdentifier"] for one in containers for volume in one["Volumes"] if "Data" in volume.get("Roles", []) and f"/dev/{volume['DeviceIdentifier']}" in names), None)
            if not volume:
                raise ValueError("this disk has no data volume: macOS isn't installed on it")
            self.at.mkdir(parents=True, exist_ok=True)
            call("diskutil", "mount", "-mountPoint", self.at, volume)
        except BaseException:
            self.__exit__()
            raise
        return self.at

    def __exit__(self, *_) -> None:
        """Only when the disk is free again may the machine have it: two that write to one disk destroy it"""
        if not self.whole:
            return
        subprocess.run(["diskutil", "unmount", str(self.at)], capture_output=True)
        for force in ([], [], ["-force"]):
            if subprocess.run(["hdiutil", "detach", *force, self.whole], capture_output=True).returncode == 0:
                break
            time.sleep(2)
        else:
            raise ValueError(f"this Mac doesn't let go of the disk. Before anything else: hdiutil detach -force {self.whole}")
        self.whole = ""
        if self.at.is_dir():
            self.at.rmdir()


def plant(root: Path, program: bytes) -> None:
    """The agent and its description onto a data volume, and the word that the Setup Assistant is done. Also a second time."""
    place, job = root / THERE[1:], root / "Library/LaunchDaemons/parallax.root.plist"
    place.mkdir(parents=True, exist_ok=True)
    (place / "agent").write_bytes(program)
    (place / "agent").chmod(0o755)
    if not job.exists():
        spare = next((root / name for name in SPARE if (root / name).is_file() and not (root / name).is_symlink()), None)
        if not spare:
            raise ValueError(f"none of the files that could lend its owner is on this disk: {', '.join(SPARE)}")
        job.parent.mkdir(parents=True, exist_ok=True)
        spare.rename(job)
    with job.open("r+b") as file:  # written into and not replaced, or it would be ours
        file.truncate()
        file.write(plistlib.dumps(JOB))
    job.chmod(0o644)
    done = root / "private/var/db/.AppleSetupDone"
    done.parent.mkdir(parents=True, exist_ok=True)
    done.touch()


def recipe() -> str:
    """Which state of the steps made a machine: answers of two that were made otherwise shouldn't be mixed up"""
    return hashlib.sha256(b"".join((build.INSIDE / name).read_bytes() for name in ("prepare.sh", "agent.c"))).hexdigest()[:12]


def make(name: str, image: Image | None, file: Path | None = None, disk: int = DISK, cpus: int = CPUS, memory: int = MEMORY, keep: bool = False, rosetta: bool = False, say: Callable[[str], None] = print) -> Mac:
    """From nothing to an original. Stops and goes on at the last stage that was reached, because the first one takes the longest."""
    if not macs.NAME.fullmatch(name):
        raise ValueError("a name has small letters, digits, dots and dashes, 41 at most")
    if name in macs.known():
        raise ValueError(f"there is a Mac called {name} already")
    folder = macs.HOME / name / "making"
    notes = folder / "stage.json"
    state = json.loads(notes.read_text()) if notes.exists() else {"stage": "", "about": {}}
    here, about, word = Running(folder), state["about"], folder / "word"
    wanted = image.build if image else ""
    if wanted and about.get("build") and about["build"] != wanted:
        raise ValueError(f"{folder} holds the beginning of another macOS ({about['build']}): delete it, or make that one")

    def reached(stage: str) -> None:
        state["stage"] = stage
        notes.with_suffix(".new").write_text(json.dumps(state, indent=1))
        notes.with_suffix(".new").replace(notes)
        say(f"{name}: {stage}")

    def has(stage: str) -> bool:
        return bool(state["stage"]) and STAGES.index(state["stage"]) >= STAGES.index(stage)

    here.stop()
    size = (f"cpus={cpus}", f"memory={memory}")
    try:
        if not has("installed"):
            source = Path(file) if file else fetch(image, macs.HOME / "images", say)
            found = ask_tool("image", source)
            if image and (found["build"] != image.build):
                raise ValueError(f"the image holds {found['build']}, not {image.build}")
            shutil.rmtree(folder, ignore_errors=True)
            folder.mkdir(parents=True)
            word.touch(0o600)
            word.write_text(secrets.token_hex(24))  # shown nowhere, needed nowhere afterwards
            about |= {"version": found["version"].removesuffix(".0"), "build": found["build"], "image": image.url if image else source.name, "sha256": image.sha256 if image else "", "cpus": cpus, "memory": memory}
            say(f"{name}: installing macOS {about['version']} ({about['build']}), some 10 to 20 minutes")
            ask_tool("install", folder, source, f"disk={disk}", *size, seconds=3 * 3600)
            reached("installed")
            if image and not keep:
                source.unlink()
        if not has("started"):
            itself = order(about["version"])[0] >= 27 and ask_tool("check").get("provisioning") == "yes"
            here.start(*size, *([f"first={USER}"] if itself else []), word=word.read_text())
            settled(folder / "disk.img", 120, 1200, alive=lambda: here.pid is not None)
            here.stop()
            about["provisioned"] = itself
            reached("started")
        if not has("planted"):
            with Mounted(folder / "disk.img", folder / "mnt") as root:
                plant(root, agent().read_bytes())
            reached("planted")
        if not has("prepared"):
            script = (build.INSIDE / "prepare.sh").read_text()
            for _ in range(4):
                here.start(*size, *(["network=yes"] if rosetta else []))
                macs.wait(here.root, 300, lambda: here.pid is not None)
                said = here.root.run(f"sh -c {shlex.quote(script)} prepare {USER}", word.read_bytes(), 600).need("setting it up").strip().splitlines()[-1:]
                if said == ["ready"]:
                    break
                here.shut_down()
            else:
                raise ValueError("nobody is signed in by itself after four starts. parallax mac look shows its screen")
            macs.wait(here.user, 180, lambda: here.pid is not None)
            who = macs.ask_who(here.user)
            if who.kind != "virtual" or who.build != about["build"] or not who.desktop:
                raise ValueError(f"it isn't what it should be: {who}")
            if rosetta and not who.intel:
                # It isn't part of macOS, so this one start has a network. Without it there are only the answers of Apple's processor
                here.root.run("softwareupdate --install-rosetta --agree-to-license", seconds=900).need("fetching Rosetta")
                if not (who := macs.ask_who(here.user)).intel:
                    raise ValueError("Rosetta is there, and still no Intel program runs")
            about["recipe"], about["intel"] = recipe(), who.intel
            here.root.run(f"echo {about['recipe']} | tee {THERE}/prepared", seconds=30).need("noting how it was made")
            here.shut_down()
            reached("prepared")
    finally:
        here.stop()
    gold = folder.parent / "gold"
    shutil.rmtree(gold, ignore_errors=True)
    gold.mkdir()
    for part in PARTS:
        (folder / part).rename(gold / part)
    (gold / "disk.img").chmod(0o400)
    shutil.rmtree(folder)
    mac = Mac(name, "virtual", "made", spare=True, about=about)
    mac.save()
    return mac


def remove(name: str) -> None:
    mac = macs.get(name)
    if mac.how == "made":
        down(mac)
    shutil.rmtree(mac.folder)


def look(name: str) -> None:
    """Its screen in a window, for a person: of a copy, or of one that isn't finished"""
    folder = macs.HOME / name
    from_here = next((one for one in (folder / "gold", folder / "making") if (one / "disk.img").exists()), None)
    if not from_here:
        raise ValueError(f"there is no machine called {name}")
    here = Running(folder / "run")
    if here.pid or Running(from_here).pid:
        raise ValueError(f"{name} runs already")
    copy(from_here, here.folder)
    try:
        here.start("window=yes", "throwaway=yes")
        here.gone(float("inf"))
    finally:
        here.stop()
        shutil.rmtree(here.folder, ignore_errors=True)


# ---- is everything there ----

def doctor() -> list[tuple[bool | None, str, str]]:
    """(good, bad or only to be known; what; more about it)"""
    out: list[tuple[bool | None, str, str]] = []
    mac = sys.platform == "darwin"
    version = call("sw_vers", "-productVersion").strip() if mac else ""
    apple = mac and call("sysctl", "-n", "hw.optional.arm64").strip() == "1"
    out.append((mac and apple, "a Mac with an Apple processor", f"macOS {version}" if mac else "this is another computer: it can compare and judge, but macOS machines only run on a Mac"))
    if not mac:
        return out
    out.append((order(version) >= (13, 0, 0), "macOS 13 or newer", "" if order(version)[0] >= 27 else "before macOS 27, machines with macOS 27 can't be made without a click"))
    clang = subprocess.run(["xcrun", "--find", "clang"], capture_output=True, text=True)
    out.append((clang.returncode == 0, "Apple's command line tools", "" if clang.returncode == 0 else "xcode-select --install"))
    if clang.returncode == 0 and apple:
        try:
            said = ask_tool("check")
            out.append((said["supported"] == "yes", "the Virtualization framework answers", f"{said['cpus']} processors, {int(said['memory']) >> 10} GB at most"))
            agent()
            out.append((True, "the agent for the machines builds", ""))
        except ValueError as error:
            out.append((False, "our program for the machines builds and runs", str(error)))
    macs.HOME.mkdir(parents=True, exist_ok=True)
    free = shutil.disk_usage(macs.HOME).free >> 30
    out.append((free >= 70, f"room for a machine: {free} GB free", "about 35 GB for each, and 25 more while it is made"))
    try:
        probe = macs.HOME / "clone-probe"
        probe.write_text("x")
        call("cp", "-c", probe, macs.HOME / "clone-probe-2")
        out.append((True, "copies take no room (APFS)", ""))
    except ValueError as error:
        out.append((False, "copies take no room (APFS)", str(error)))
    finally:
        for one in macs.HOME.glob("clone-probe*"):
            one.unlink()
    out.append((len(str(macs.HOME)) <= 48, "the folder's path is short enough", str(macs.HOME)))
    rosetta = subprocess.run(["arch", "-x86_64", "/usr/bin/true"], capture_output=True).returncode == 0
    out.append((None, "Intel programs run here" if rosetta else "Intel programs don't run here", "" if rosetta else "softwareupdate --install-rosetta, if this Mac itself should answer as an Intel one, too"))
    return out
