"""Stands in for macOS and for the Virtualization framework, so that everything around them runs on Linux, too.

The agent in these machines is the real one (parallax/inside/agent.c). What is played is what it meets: sw_vers, sysctl and the like say what a test
wants them to say, and the helper that holds a machine (parallax/inside/machine.m) is the file that this one writes: it starts agents instead of a
computer. None of this says anything about macOS, and what it answers is kept as "simulated" unless a test plays a Mac on purpose.
"""

from __future__ import annotations

import atexit
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from parallax import build, machines, macs

HERE = Path(__file__).resolve().parent
NATIVE = {"system": "Darwin", "machine": "arm64", "version": "27.3.1", "build": "26C91", "model": "Mac16,7", "guest": "0", "user": "jo", "console": "jo"}
VIRTUAL = {**NATIVE, "model": "VirtualMac2,1", "guest": "1", "user": "parallax", "console": "parallax"}

_agent: Path | None = None
_kept = None


def agent() -> Path:
    """The real one, built here, once for all tests"""
    global _agent, _kept
    if not _agent:
        _kept = tempfile.TemporaryDirectory(prefix="parallax-agent-")
        atexit.register(_kept.cleanup)
        _agent = Path(_kept.name, "agent")
        subprocess.run([shutil.which("gcc") or shutil.which("clang") or "cc", "-Wall", "-Wextra", "-Werror", "-O1", "-o", str(_agent), str(build.INSIDE / "agent.c")], check=True)
    return _agent


def program(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    path.chmod(0o755)
    return path


def commands(folder: Path, **says: str) -> Path:
    """A folder for PATH in which macOS's commands say this. Commands that a Linux computer has as well (sh, tar, perl) are its own"""
    its = {**VIRTUAL, **says}
    program(folder / "uname", f'#!/bin/sh\ncase "$1" in -s) echo {its["system"]};; -m) echo {its["machine"]};; *) echo 26.3.0;; esac\n')
    program(folder / "sw_vers", f'#!/bin/sh\ncase "$1" in -productVersion) echo "{its["version"]}";; -buildVersion) echo "{its["build"]}";; *) echo "{its.get("extra", "")}";; esac\n')
    program(folder / "sysctl", f'#!/bin/sh\ncase "$2" in hw.model) echo "{its["model"]}";; kern.hv_vmm_present) echo {its["guest"]};; machdep.cpu.brand_string) echo Apple M4 Pro;; *) exit 1;; esac\n')
    program(folder / "id", f'#!/bin/sh\necho {its["user"]}\n')
    program(folder / "stat", f'#!/bin/sh\necho {its["console"]}\n')
    program(folder / "arch", f'#!/bin/sh\nexit {0 if its.get("intel") else 1}\n')
    program(folder / "defaults", "#!/bin/sh\necho en_US\n")
    # Programs that are asked run with nothing of their surroundings, so what "version" they are on they find beside them
    real = shutil.which("mktemp")
    program(folder / "mktemp", f'#!/bin/sh\nat=$({real} "$@") && echo "{its["version"]}" > "$at/version" && echo "$at"\n')
    return folder


def mac(folder: Path, name: str, kind: str = "virtual", spare: bool = True, **says: str) -> macs.Mac:
    """One that is there already, behind a command line"""
    at = commands(folder / f"{name}-commands", **says)
    return macs.Mac(name, kind, "command", ["env", f"PATH={at}:{os.environ['PATH']}", "/bin/sh", "-c", "{script}"], spare=spare)


def compiles(source: Path, out: Path, processor: str, extra: list[str]) -> str:
    """In place of clang: a "program" here is a shell script behind //sh. $version is the macOS that the stand-in plays, $processor what it was built for"""
    text = source.read_text()
    if "//broken" in text:
        return "there is a mistake in it"
    body = "\n".join(line.removeprefix("//sh ") for line in text.splitlines() if line.startswith("//sh "))
    program(out, f'#!/bin/sh\nprocessor={processor}\nversion=$(cat "${{0%/*/*}}/version")\n{body}\n')
    return ""


def how() -> dict:
    return {"compiler": "a stand-in", "sdk": "0", "oldest": "11.0"}


HELPER = r'''#!{python}
import json, os, signal, subprocess, sys, time
from pathlib import Path
what, *words = sys.argv[1:]
settings = dict(word.split("=", 1) for word in words if "=" in word)
state = Path({state!r})
def says(*lines):
    print(*lines, sep="\n", flush=True)
with (state / "calls").open("a") as file:
    file.write(" ".join(sys.argv[1:]) + "\n")
plan = json.loads((state / "plan.json").read_text())
if what == "check":
    says("supported yes", "cpus 14", "memory 24576", f"provisioning {{plan['provisioning']}}", "done")
elif what == "image":
    its = json.loads(Path(words[0]).read_text())
    says(f"version {{its['version']}}", f"build {{its['build']}}", "done")
elif what == "install":
    if plan.get("install fails"):
        says("failed " + plan["install fails"])
        sys.exit(1)
    for part in ("disk.img", "auxiliary", "identity", "model"):
        Path(words[0], part).write_text(part)
    (state / "disk").mkdir(exist_ok=True)
    says("progress 50", "progress 100", "done")
elif what == "run":
    folder = Path(words[0])
    if plan.get("run fails"):
        says("failed " + plan["run fails"])
        sys.exit(1)
    (state / "power").unlink(missing_ok=True)
    jobs = []
    path = f"{{state}}/commands:" + os.environ["PATH"]
    planted = (state / "disk/usr/local/parallax/agent").exists()
    boots = state / "boots"
    boots.write_text(str(int(boots.read_text() if boots.exists() else 0) + 1))
    for name, there in (("root", planted), ("user", planted and (state / "disk/signed-in").exists())):
        if there and not plan.get("silent"):
            jobs.append(subprocess.Popen([{agent!r}, "unix", str(folder / f"{{name}}.sock")], env={{**os.environ, "PATH": path, "HELPER": str(os.getpid())}}, start_new_session=True))
    def off(*_):
        for job in jobs:
            os.killpg(job.pid, signal.SIGKILL)
        says("stopped", "done")
        os._exit(0)
    signal.signal(signal.SIGTERM, off)
    says("running")
    while True:
        time.sleep(0.02)
        if (state / "power").exists():
            off()
'''


class Workshop:
    """What machines.py needs to make a machine, all played but the agent. As a context: everything is as before afterwards"""

    def __init__(self, folder: Path, **says: str):
        self.folder, self.says = folder, {"version": "27.3.1", "build": "26C91", **says}
        self.state = folder / "state"
        self.state.mkdir(parents=True)
        self.plan = {"provisioning": "no"}

    def set(self, **plan) -> None:
        self.plan |= plan
        import json
        (self.state / "plan.json").write_text(json.dumps(self.plan))

    @property
    def calls(self) -> list[str]:
        return (self.state / "calls").read_text().splitlines() if (self.state / "calls").exists() else []

    def image(self, **its) -> Path:
        import json
        at = self.folder / "image.ipsw"
        at.write_text(json.dumps({"version": "27.3.1", "build": "26C91", **its}))
        return at

    def __enter__(self) -> Workshop:
        from unittest import mock
        self.set()
        disk = self.state / "disk"
        (disk / "private/etc").mkdir(parents=True)
        (disk / "private/etc/rtadvd.conf").write_text("# a file of root's\n")
        helper = program(self.folder / "machine", HELPER.format(python=sys.executable, state=str(self.state), agent=str(agent())))
        inside = commands(self.state / "commands", **self.says)
        program(inside / "shutdown", f"#!/bin/sh\ntouch {self.state}/power\n")  # found before the real one, or this computer would go
        program(inside / "tee", f'#!/bin/sh\ncat > "{disk}$1"\n')
        program(inside / "softwareupdate", f"#!/bin/sh\necho rosetta >> {self.state}/calls\nprintf '#!/bin/sh\\nexit 0\\n' > {inside}/arch\n")
        # And the commands on the Mac around it. The image of a disk is a folder here
        outside = self.folder / "outside"
        cp = shutil.which("cp")
        program(outside / "cp", f'#!/bin/sh\n[ "$1" = -c ] && shift\nexec {cp} "$@"\n')
        import plistlib
        (self.folder / "attached.plist").write_bytes(plistlib.dumps({"system-entities": [{"dev-entry": "/dev/disk8s2"}, {"dev-entry": "/dev/disk8", "content-hint": "GUID_partition_scheme"}, {"dev-entry": "/dev/disk9"}, {"dev-entry": "/dev/disk9s1"}, {"dev-entry": "/dev/disk9s5"}]}))
        volumes = lambda n: [{"DeviceIdentifier": f"disk{n}s1", "Roles": ["System"]}, {"DeviceIdentifier": f"disk{n}s5", "Roles": ["Data"]}]
        (self.folder / "apfs.plist").write_bytes(plistlib.dumps({"Containers": [{"Volumes": volumes(3)}, {"Volumes": volumes(9)}]}))  # the first one is this Mac's own
        program(outside / "hdiutil", f'#!/bin/sh\necho "hdiutil $*" >> {self.state}/calls\n[ "$1" = attach ] && cat {self.folder}/attached.plist\nexit 0\n')
        program(outside / "diskutil", f'''#!/bin/sh
echo "diskutil $*" >> {self.state}/calls
case "$1" in
apfs) cat {self.folder}/apfs.plist;;
mount) [ "$4" = disk9s5 ] || exit 1; rmdir "$3" && ln -s {disk} "$3";;
unmount) rm "$2" && mkdir "$2";;
esac
''')
        prepare = program(self.folder / "inside/prepare.sh", f'#!/bin/sh\nIFS= read -r word || [ -n "$word" ] || exit 2\n[ -e {disk}/signed-in ] && echo ready && exit\ntouch {disk}/signed-in\necho again\n')
        (prepare.parent / "agent.c").write_bytes((build.INSIDE / "agent.c").read_bytes())
        (prepare.parent / "images.json").write_bytes((build.INSIDE / "images.json").read_bytes())
        home = self.folder / "m"
        self.patches = [mock.patch.object(macs, "HOME", home), mock.patch.object(machines, "tool", lambda: helper), mock.patch.object(machines, "agent", agent),
                        mock.patch.object(machines.build, "INSIDE", prepare.parent), mock.patch.dict(os.environ, {"PATH": f"{outside}:{os.environ['PATH']}"}),
                        mock.patch.object(machines, "settled", lambda *_, **__: None)]
        for one in self.patches:
            one.start()
        return self

    def __exit__(self, *_) -> None:
        for path in macs.HOME.glob("*/*/pid"):
            machines.Running(path.parent).stop()
        for one in reversed(self.patches):
            one.stop()


def toolchain(folder: Path) -> Path:
    """A folder for PATH with an xcrun that "compiles" as compiles() does"""
    program(folder / "xcrun", f'''#!/bin/sh
case "$*" in
"clang --version") echo "stand-in clang 1";;
"--show-sdk-version") echo 0;;
*) cd {HERE.parent} && exec {sys.executable} -c 'import sys
from pathlib import Path
from tests.standin_mac import compiles
words = sys.argv[1:]
wrong = compiles(Path(words[-1]), Path(words[words.index("-o") + 1]), words[words.index("-arch") + 1], [])
sys.exit("x.m:1: error: " + wrong if wrong else 0)' "$@";;
esac
''')
    return folder
