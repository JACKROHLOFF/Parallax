#!/usr/bin/env python3
"""lay_built.py BUILD DEST [NEWER_THAN]: lay everything that the build folder BUILD holds finished into DEST, each file where the package installs it
(libexec/darling/...), as hard links. DEST then goes over a package: as MACLAB_PARTS for tests, or as OVER for compat/demand/demand.py.
Only programs and libraries of the Mac side that are newer than the file NEWER_THAN count, if one is given. A folder with files of its own is left as it is, but for those.
PACKAGE=the package that DEST goes over: also Darling's programs of the Linux side (server, loader), as copies that look for their libraries where the package's do as well,
and what frameworks need beside them (Info.plist). What was laid here before and is the same in the build still is left as it is, with
what others have joined to it since (DEST/.laid.json knows; ALL=1: everything anew). Libraries and server have to be of one age: a new libsystem_kernel hangs with an old server."""
import hashlib, json, os, re, shutil, subprocess, sys
from pathlib import Path

build, dest = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
since = os.stat(sys.argv[3]).st_mtime if len(sys.argv) > 3 else 0
MACHO = (b"\xca\xfe\xba\xbe", b"\xcf\xfa\xed\xfe", b"\xce\xfa\xed\xfe")
# The lab's build leaves the web engine out (component "webkit"), and builds a small stand-in for it. The package has the real one.
STAND_INS = ("System/Library/Frameworks/WebKit.framework/",)
laid = 0; package = Path(os.environ["PACKAGE"]).resolve() / "opt" if os.environ.get("PACKAGE") else None
patchelf = package and str(next(Path("/nix/store").glob("*patchelf-0*/bin/patchelf")))
searches = lambda f: subprocess.run([patchelf, "--print-rpath", f], check=True, capture_output=True, text=True).stdout.strip()
# Open-source engines that frameworks open by name and that the package doesn't have yet: LAB/builds/engines, made by cloud/engines.sh.
engines = "".join(f":{lib}" for lib in [Path(os.environ.get("LAB", "/nowhere"), "builds/engines").resolve() / "lib"] if lib.is_dir())
before = json.loads(memory.read_text()) if (memory := dest / ".laid.json").exists() and not os.environ.get("ALL") else {}
now = {}


def same(built, to):
    """Is this what was laid at this place the last time? By its content: a link more or less changes the file's entry, and tools/stable.py keeps its date"""
    key, at = str(to.relative_to(dest)), built.stat(); old = before.get(key); quick = [str(built), at.st_ino, at.st_size, at.st_ctime_ns]
    if old and old[:4] == quick: now[key] = old
    else: now[key] = quick + [hashlib.blake2b(built.read_bytes()).hexdigest()]
    return bool(old) and old[0] == str(built) and old[4] == now[key][4] and to.is_file()


for script in build.rglob("cmake_install.cmake"):
    for m in re.finditer(r'file\(INSTALL DESTINATION "([^"]+)" TYPE (\w+)((?: [A-Z_]+)*)(?: RENAME "([^"]+)")? FILES((?:\s+"[^"]+")+)', script.read_text()):
        folder = m[1].replace("${CMAKE_INSTALL_PREFIX}/", "")
        for name in re.findall(r'"([^"]+)"', m[5]):
            built = Path(name)
            if not name.startswith(str(build)) or not built.is_file() or built.is_symlink() or built.stat().st_ctime < since:  # not mtime: tools/stable.py keeps that when a library's names stay the same
                continue
            with built.open("rb") as f:
                kind = f.read(4)
            to = dest / folder / (m[4] or built.name)
            if (kind in MACHO or kind == b"\x7fELF") and same(built, to): continue
            old = package / to.relative_to(dest) if package else None
            if kind == b"\x7fELF" and old and old.is_file():
                to.parent.mkdir(parents=True, exist_ok=True)
                to.unlink(missing_ok=True)
                shutil.copy2(built, to)
                subprocess.run([patchelf, "--set-rpath", f"{searches(built)}:{searches(old)}{engines}", to], check=True)
                laid += 1
            if kind not in MACHO or any(stand_in in str(to) for stand_in in STAND_INS):
                continue
            to.parent.mkdir(parents=True, exist_ok=True)
            new = to.with_name(to.name + ".new")
            new.unlink(missing_ok=True)
            try:
                os.link(built, new)
            except OSError:  # BUILD is another folder that is only mounted there (cloud/world.sh)
                shutil.copy2(built, new)
            new.replace(to)
            new.unlink(missing_ok=True)  # where TO was the same file already, nothing happened: whoever writes to this name later would write into the build
            laid += 1
            if old and old.is_file() and to.stat().st_size * 10 < old.stat().st_size:
                print("much smaller than the package's, a stand-in?", to.relative_to(dest))
# Data files too (key lists, property lists, pictures): those that the build installs from the source and that are not what the package has. Without them a repaired list of
# keys was in the source and the tests still ran with the old one.
if package:
    for script in build.rglob("cmake_install.cmake"):
        for m in re.finditer(r'file\(INSTALL DESTINATION "\$\{CMAKE_INSTALL_PREFIX\}/([^"]*)" TYPE FILE(?: RENAME "([^"]*)")? FILES((?:\s+"[^"]*")+)\)', script.read_text(errors="replace")):
            for source in map(Path, re.findall(r'"([^"]*)"', m[3])):
                to = dest / m[1] / (m[2] or source.name); old = package / m[1] / to.name
                if not m[1].startswith("libexec/darling/") or any(stand_in in str(to) for stand_in in STAND_INS): continue  # the Linux side's have paths of the package in them
                if not source.exists() and not str(source).startswith(str(build)): print("NO SUCH FILE in the source, but the build installs it:", source)
                if not source.is_file() or not old.parent.is_dir() or source.read_bytes()[:4] in MACHO: continue
                if old.is_file() and old.read_bytes() == source.read_bytes() and not to.exists(): continue
                if to.is_file() and to.read_bytes() == source.read_bytes(): continue
                to.parent.mkdir(parents=True, exist_ok=True); to.unlink(missing_ok=True); shutil.copyfile(source, to); laid += 1; print("data", to.relative_to(dest))
if package:
    nixos = Path(__file__).resolve().parents[3] / "nixos/darling"
    new = dest.with_name(dest.name + ".new")
    subprocess.run([sys.executable, "-I", nixos / "framework-plists.py", build, new], check=True, stdout=subprocess.DEVNULL, env=os.environ | {"MACLAB_DARLING_TREE": os.environ.get("MACLAB_DARLING_TREE", str(build.parent / "src/darling-work"))})
    if new.is_dir():  # not when the source has every framework's Info.plist itself
        subprocess.run(["bash", nixos / "add-files.sh", new, dest], check=True, env=os.environ | {"OVER": str(package)})
        shutil.rmtree(new)
# Second paths for Mac Catalyst, and what ready-made libraries hand on.
sys.path.insert(0, str(Path(__file__).resolve().parent)); import ready_made
laid += len(ready_made.lay(dest, package, os.environ.get("MACLAB_DARLING_TREE", str(build.parent / "src/darling-work")))) if package else 0
for key, what in now.items():
    at = os.stat(what[0]); what[3] = at.st_ctime_ns  # the link that was just made changed it
memory.write_text(json.dumps(before | now)); print(laid, "files laid")
