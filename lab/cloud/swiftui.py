#!/usr/bin/env python3
"""swiftui.py [PARTS]: SwiftUI with only the changed files compiled again, laid into PARTS (or $LAB/parts-dev): about a minute instead of five.

The proper build (dev.sh sw src/external/swift/SwiftUI.framework/Versions/A/SwiftUI) compiles all of its 1,400 files for every change. This takes that build's own two commands from ninja's file, and changes three things: the
files lie in a folder of their own where only what changed is touched, Swift keeps a record of what depends on what (-incremental), and nothing is optimised. What it makes is for trying things out: SwiftUI has to come from the
proper build before it is measured, packed or given away. Run that once first, and again after a change of CMake's files or of the libraries below SwiftUI."""
import fcntl, hashlib, json, os, re, shlex, subprocess, sys, time
from pathlib import Path

LAB = Path(os.environ.get("LAB", "/srv/lab"))
BUILD, OWN = LAB / "devbuild", LAB / "swiftui-dev"
PARTS = Path(sys.argv[1] if len(sys.argv) > 1 else LAB / "parts-dev")
SOURCES = LAB / "src/darling-work/src/external"
TARGET = "src/external/swift/SwiftUI.framework/Versions/A/SwiftUI"
ARCH = os.environ.get("ARCH") or {"aarch64": "arm64"}.get(os.uname().machine, "x86_64")
begin = time.time()

if "SWIFTUI_HELD" not in os.environ:
    # A SwiftUI that asks its engines for something new needs the new engines beside it
    laid = LAB / "scratch/engines-laid"
    since = laid.stat().st_mtime if laid.exists() else 0
    if any(p.stat().st_mtime > since for e in ("OpenAttributeGraph", "OpenRenderBox") for p in (SOURCES / e / "Sources").rglob("*") if p.is_file()):
        if subprocess.run(["bash", str(Path(__file__).resolve().parent / "orb.sh")], env=os.environ | {"PARTS": str(PARTS)}).returncode:
            sys.exit("an engine under SwiftUI doesn't build: scratch/dev-orb.log")
    # One build at a time, and held to so much memory: like dev.sh
    os.environ |= {"SWIFTUI_HELD": "1"} | ({} if Path("/run/systemd/system").exists() else {"PATH": f"{Path(__file__).resolve().parent}/bin:{os.environ['PATH']}"})
    lock = open(LAB / "scratch/dev.lock", "w")
    fcntl.flock(lock, fcntl.LOCK_EX)
    sys.exit(subprocess.run(["systemd-run", "--user", "--scope", "--quiet", "-p", "MemoryMax=11G", "-p", "MemorySwapMax=512M", sys.executable, *sys.argv]).returncode)


def say(*words):
    print(f"{time.time() - begin:4.0f} s", *words, flush=True)


def run(command, log, **more):
    with open(OWN / log, "w") as out:
        code = subprocess.run(command, stdout=out, stderr=subprocess.STDOUT, **more).returncode
    if code:
        text = (OWN / log).read_text(errors="replace")
        errors = re.findall(r"^\S+:\d+:\d+: error: .*(?:\n(?!\S+:\d+:\d+: (?:warning|note)).*){0,6}", text, re.M)
        print("\n".join(errors[:12]) or text[-3000:])
        say("failed, all of it in", OWN / log)
        sys.exit(1)


OWN.mkdir(exist_ok=True)
(OWN / "objects").mkdir(exist_ok=True)

# The sources, as the build puts them together; only what changed gets a new time
stage = SOURCES / "swift/overlays/OpenSwiftUI/stage/stage-as-swiftui.py"
run([sys.executable, str(stage), str(SOURCES / "OpenSwiftUI/Sources"), str(OWN / "fresh")], "stage.log")
tree = OWN / "Sources"
fresh = {p.relative_to(OWN / "fresh"): p for p in (OWN / "fresh").rglob("*") if p.is_file()}
changed = []
for name, path in fresh.items():
    there = tree / name
    if not there.exists() or there.read_bytes() != path.read_bytes():
        there.parent.mkdir(parents=True, exist_ok=True)
        there.write_bytes(path.read_bytes())
        changed.append(name)
for path in list(tree.rglob("*")):
    if path.is_file() and path.relative_to(tree) not in fresh:
        path.unlink()
say(len(changed), "changed:", *(p.name for p in changed[:8]), "..." if len(changed) > 8 else "")

# The build's command
line = next(l for l in open(BUILD / "lab-build.ninja") if l.startswith("  COMMAND = ") and f"swift-SwiftUI.{ARCH}-output-file-map" in l)
words = shlex.split(line.split("COMMAND = ", 1)[1].replace("$$", "$").split(" && ", 1)[1].split(" && ")[0])
listed = [shlex.split(l)[0] for l in (BUILD / f"src/external/swift/swift-SwiftUI.{ARCH}-sources.rsp").read_text().splitlines() if l.strip()]
staged = str(BUILD / "src/external/swift/openswiftui-stage/Sources")
left_out = {str(p) for p in Path(staged).rglob("*.swift")} - set(listed)
files = [f for f in listed if not f.startswith(staged)] + sorted(str(p) for part in ("OpenSwiftUICore", "OpenSwiftUI") for p in (tree / part).rglob("*.swift") if f"{staged}/{p.relative_to(tree)}" not in left_out)
objects = {f: OWN / "objects" / f"{Path(f).stem}-{hashlib.sha256(f.encode()).hexdigest()[:8]}" for f in files}
(OWN / "sources.rsp").write_text("".join(shlex.quote(f) + "\n" for f in files))
mapped = {f: {"object": f"{o}.o", "swift-dependencies": f"{o}.swiftdeps"} for f, o in objects.items()} | {"": {"swift-dependencies": str(OWN / "objects/all.swiftdeps")}}
(OWN / "map.json").write_text(json.dumps(mapped))
command, skip = [], False
for w in words:
    if skip:
        skip = False
    elif w in ("-output-file-map", "-j", "-emit-module-path", "-emit-module-interface-path", "-emit-private-module-interface-path"):
        skip = True
    elif w in ("-emit-module", "-O") or w.startswith("@"):
        pass
    else:
        command.append(w.replace(staged, str(tree)))
command += ["-Onone", "-incremental", "-j", str(os.cpu_count()), "-output-file-map", str(OWN / "map.json"), "@" + str(OWN / "sources.rsp")]
# The time of a file's compiled form tells what was compiled again
before = {o: Path(f"{o}.o").stat().st_mtime_ns if Path(f"{o}.o").exists() else 0 for o in objects.values()}
run(command, "compile.log", cwd=OWN)
again = [f for f, o in objects.items() if Path(f"{o}.o").stat().st_mtime_ns != before[o]]
say(len(again), "of", len(files), "compiled")

# Linked by the build's own command, with these objects
ninja = next(iter(sorted(Path("/nix/store").glob("*-ninja-*/bin/ninja"))))
link = subprocess.run([str(ninja), "-C", str(BUILD), "-f", "lab.ninja", "-t", "commands", "-s", TARGET], capture_output=True, text=True, check=True).stdout.strip().splitlines()[-1]
link = next(p for p in link.split(" && ") if "-dylib_install_name" in p)
out = OWN / "SwiftUI"
link = shlex.split(link)
link[link.index("-o") + 1] = str(out)
rsp = next((i for i, w in enumerate(link) if w.startswith("@") and "swiftSwiftUI" in w), None)
made = [f"{o}.o" for o in objects.values()]
if rsp is not None:
    # The file with the objects and libraries is gone after a build: its text is in ninja's file
    lines = open(BUILD / "lab-build.ninja")
    for l in lines:
        if l.startswith(f"build {TARGET}:"):
            others = [w for w in l.split(":", 1)[1].split("|")[0].split()[1:] if f"swift-objects/SwiftUI.{ARCH}/" not in w]
            libraries = next(m.split("=", 1)[1] for m in lines if m.strip().startswith("LINK_LIBRARIES"))
            break
    (OWN / "link.rsp").write_text(" ".join(shlex.quote(w) for w in made + others) + " " + libraries.replace("$$", "$"))
    link[rsp] = "@" + str(OWN / "link.rsp")
else:
    link = [w for w in link if f"swift-objects/SwiftUI.{ARCH}/" not in w] + made
run(link, "link.log", cwd=BUILD)
subprocess.run([str(BUILD / "src/buildtools/adhoc-sign"), "--identifier=", str(out)], check=True)
place = PARTS / "libexec/darling/System/Library/Frameworks/SwiftUI.framework/Versions/A/SwiftUI"
place.parent.mkdir(parents=True, exist_ok=True)
new = place.with_name("SwiftUI.new")
new.write_bytes(out.read_bytes())
new.chmod(0o755)
new.replace(place)  # not written over: other folders of parts may be hard links to the old one
subprocess.run(["chown", "lab", str(place)], check=False)
say("laid into", PARTS)
