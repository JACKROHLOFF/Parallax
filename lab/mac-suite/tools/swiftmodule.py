#!/usr/bin/env python3
"""swiftmodule.py MODULE [SOURCE...]: how much of a Swift framework of macOS does Darling's own version offer to real apps? Compiles the module's sources (src/external/swift/overlays/MODULE/*.swift, or SOURCE)
as the build would and compares every name it exports with the names that the surveyed apps (compat/demand) bind. Seconds instead of a build, so a missing framework can be written in a loop.

  WANT=1    only lists what apps want of MODULE, readable, with the number of apps: the interface to write
  LIKE=X    the module whose build command is taken (default GroupActivities); FLAGS: more compiler flags; MAPS: folders with a module.modulemap to import from
Runs on the main tree; for another world: cloud/world.sh in NAME python3 swiftmodule.py MODULE. The names are what the ABI consists of: with -enable-library-evolution they carry the full types, so a name that
fits means a signature that fits. What a function does is another matter: that takes a test."""
import collections, json, os, re, shlex, subprocess, sys, tarfile
from pathlib import Path

LAB, HERE = Path(os.environ["LAB"]), Path(__file__).resolve().parents[2]
TREE, BUILD, module = LAB / "src/darling-work", LAB / "devbuild", sys.argv[1]
SWIFT = LAB / "swift-compiler/usr/bin"


def wanted():
    count = collections.defaultdict(set)
    with tarfile.open(sorted((HERE / "compat/demand").glob("needs-*.tar.xz"))[-1]) as archive:
        for member in archive:
            if member.name.endswith(".json"):
                app = json.load(archive.extractfile(member))
                for part in ("hard", "weak"):
                    for library, names in app.get(part, {}).items():
                        if library.rsplit("/", 1)[-1] in (module, f"libswift{module}.dylib"):
                            for name in names:
                                count[name].add(Path(member.name).stem)
    return count


def readable(names):
    names = list(names)
    text = subprocess.run([str(SWIFT / "swift-demangle"), "--compact"], input="\n".join(names), capture_output=True, text=True).stdout.splitlines()
    return dict(zip(names, (re.sub(rf"\(extension in {module}\):|\b(?:{module}|Foundation|Swift)\.", "", t) for t in text)))


want = wanted()
if os.environ.get("WANT"):
    text = readable(want)
    for name in sorted(want, key=lambda n: text[n]):
        print(len(want[name]), text[name], sep="\t")
    sys.exit()

like = os.environ.get("LIKE", "GroupActivities")
ninja = (BUILD / "build.ninja").read_text()
line = next(l for l in ninja.splitlines() if l.startswith("  COMMAND = ") and f"-module-name {like} " in l)
command = shlex.split(line.split(" && ")[1])
sources = [str(Path(s).resolve()) for s in sys.argv[2:]] or sorted(map(str, (TREE / f"src/external/swift/overlays/{module}").rglob("*.swift")))
flags, skip = [], 0
for word in command[1:]:
    if skip:
        skip -= 1
    elif word in ("-emit-module-path", "-o", "-emit-dependencies-path", "-module-name", "-module-link-name"):
        skip = 1
    elif not word.endswith(".swift") and word not in ("-c", "-track-system-dependencies", "-autolink-force-load"):
        flags.append(word)
tbd = LAB / f"scratch/{module}.tbd"
for folder in os.environ.get("MAPS", "").split():
    flags += ["-Xcc", f"-fmodule-map-file={folder}/module.modulemap"]
r = subprocess.run([command[0], *flags, *shlex.split(os.environ.get("FLAGS", "")), "-typecheck", "-module-name", module, "-emit-tbd-path", str(tbd), "-tbd-install_name", module, *sources], capture_output=True, text=True)
errors = [l for l in (r.stdout + r.stderr).splitlines() if "error:" in l]
print("\n".join(l.replace(str(TREE), "").split("overlays/")[-1][:300] for l in errors[:40]))
if r.returncode:
    sys.exit(f"{len(errors)} errors")
names = set(re.findall(r"_?\$s[A-Za-z0-9_]+", tbd.read_text()))
names |= {"_" + n.lstrip("_") for n in names}
lost = [n for n in want if n.startswith("_$s") and n not in names]
text = readable(lost)
apps = set().union(*want.values()) if want else set()
whole = [a for a in apps if not any(a in want[n] for n in lost)]
for name in sorted(lost, key=lambda n: (-len(want[n]), text[n])):
    print(len(want[name]), text[name][:int(os.environ.get("WIDTH", "260"))], name if os.environ.get("NAMES") else "", sep="\t")
print(f"{module}: {len(want) - len(lost)} of {len(want)} names that {len(apps)} apps want are there; {len(whole)} apps get all they want")
