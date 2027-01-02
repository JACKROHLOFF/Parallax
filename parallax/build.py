"""Build the explorer, and small programs like it, for macOS on any computer with a stock clang and lld.

No SDK is needed: ``inside/cocoa.h`` declares what is used, the libraries below are named by stubs without content,
and every name is looked up when the program runs. On a Mac the installed clang does the same.
"""

from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

INSIDE = Path(__file__).parent / "inside"
ARCHS = ("x86_64", "arm64")
FRAMEWORK = "/System/Library/Frameworks/{0}.framework/Versions/{1}/{0}"
SYSTEM = {"System": "/usr/lib/libSystem.B.dylib", "objc": "/usr/lib/libobjc.A.dylib", "CoreFoundation": FRAMEWORK.format("CoreFoundation", "A"), "Foundation": FRAMEWORK.format("Foundation", "C")}
APPLICATION = {**SYSTEM, "AppKit": FRAMEWORK.format("AppKit", "C")}


def _tool(*names: str) -> str | None:
    """The first of these programs that is installed, also under the names of Debian's versioned packages."""
    for name in names:
        for known in (name, *(f"{name}-{version}" for version in range(30, 13, -1))):
            if found := shutil.which(known):
                return found
    return None


def _linker(clang: str) -> str:
    """lld's Mach-O linker. Debian's plain ``lld`` package keeps it beside clang's real program."""
    places = [Path(clang).resolve().parent, *(Path(f"/usr/lib/llvm-{version}/bin") for version in range(30, 13, -1))]
    found = next((str(place / "ld64.lld") for place in places if (place / "ld64.lld").exists()), None) or _tool("ld64.lld")
    if not found:
        raise FileNotFoundError("lld's Mach-O linker (ld64.lld) not found: install the package lld")
    return found


def build(source: Path, out: Path, arch: str = "x86_64", frameworks: tuple[str, ...] = (), sdk: str = "11.0") -> Path:
    """Compile one Objective-C file: a library if it has no ``main``, otherwise a program. ``frameworks``: more that it needs.
    ``sdk``: the version that it says it was built with, by which macOS decides how new its behaviour may be."""
    if arch not in ARCHS:
        raise ValueError(f"no such processor: {arch}")
    clang = _tool("clang")
    if not clang:
        raise FileNotFoundError("clang not found: install the packages clang and lld")
    program = "int main(" in Path(source).read_text()
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        stubs = []
        for name, path in {**(APPLICATION if program else SYSTEM), **{name: FRAMEWORK.format(name, "A") for name in frameworks}}.items():
            stub = Path(folder, f"{name}.tbd")
            stub.write_text(f"--- !tapi-tbd\ntbd-version: 4\ntargets: [ x86_64-macos, arm64-macos ]\ninstall-name: '{path}'\n...\n")
            stubs.append(str(stub))
        part = Path(folder, "part.o")
        new = Path(folder, "new")
        compile_it = [clang, f"--target={arch}-apple-macos11", "-x", "objective-c", "-nostdinc", "-I", str(INSIDE), "-fno-objc-arc", "-fblocks", "-O1", "-Wall", "-Werror", "-c", str(source), "-o", str(part)]
        kind = ["-e", "_main"] if program else ["-dylib", "-install_name", f"@rpath/{out.name}"]
        link_it = [_linker(clang) if os.uname().sysname != "Darwin" else "ld", "-arch", arch, "-platform_version", "macos", "11.0", sdk, "-undefined", "dynamic_lookup", *kind, str(part), *stubs, "-o", str(new)]
        for command in (compile_it, link_it):
            done = subprocess.run(command, capture_output=True, text=True)
            if done.returncode:
                raise ValueError(f"{Path(command[0]).name} failed:\n{(done.stdout + done.stderr).strip()}")
        shutil.copyfile(new, out)
    out.chmod(0o755)
    return out


def explorer(arch: str = "x86_64") -> Path:
    """The explorer's library, built once for each state of its source."""
    state = hashlib.sha256(b"".join((INSIDE / name).read_bytes() for name in ("explore.m", "cocoa.h")) + Path(__file__).read_bytes()).hexdigest()[:12]
    cache = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "parallax"
    out = cache / f"explore-{arch}-{state}.dylib"
    return out if out.exists() else build(INSIDE / "explore.m", out, arch)
