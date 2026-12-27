#!/usr/bin/env python3
"""swbuild.py [PARTS]: builds SwiftUI from the checkout upstream-watch/with-authors for the processor the lab runs on, compiling only the files that a change reaches, and puts it into PARTS.
The full build (dev.sh) compiles all 1,400 files for two processors each time, which takes ten minutes; this is for the steps between.
SRC=folder: another checkout. ARCH=arm64: checks the other processor. FAST=1: without optimization."""
import json, os, re, shlex, shutil, subprocess, sys, time
from pathlib import Path
L = Path(os.environ["LAB"]); D = L / "devbuild"; S = D / "src/external/swift"; TREE = S / "openswiftui-stage/Sources"
ARCH = os.environ.get("ARCH", "x86_64"); FAST = bool(os.environ.get("FAST"))
B = L / f"scratch/swbuild-{ARCH}{'-fast' if FAST else ''}"; SRC = L / "scratch/swbuild-stage/Sources"
start = time.time()
stage = L / "src/darling-work/src/external/swift/overlays/OpenSwiftUI/stage/stage-as-swiftui.py"
new = L / "scratch/swbuild-new/Sources"
r = subprocess.run([sys.executable, str(stage), os.environ.get("SRC", str(L / "upstream-watch/with-authors/Sources")), str(new)], capture_output=True, text=True)
if r.returncode: sys.exit(r.stderr[-2000:])
# Only what differs is written, so that the compiler sees which files are newer.
changed = 0
fresh = {p.relative_to(new) for p in new.rglob("*") if p.is_file()}
for p in sorted(fresh):
    a, b = new / p, SRC / p
    if not b.exists() or a.read_bytes() != b.read_bytes():
        b.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(a, b); changed += 1
for p in SRC.rglob("*.swift"):
    if p.relative_to(SRC) not in fresh: p.unlink()

commands = subprocess.run(["ninja", "-C", str(D), "-t", "commands", "src/external/swift/SwiftUI.framework/Versions/A/SwiftUI"], capture_output=True, text=True).stdout.splitlines()
a = shlex.split(next(l for l in commands if "-module-name SwiftUI " in l and "swiftc" in l and f"{ARCH}-apple" in l).split("&&", 1)[1].split(" && ")[0])
i = a.index("-output-file-map"); del a[i:i + 2]
rsp = next(x for x in a if x.startswith("@")); a.remove(rsp)
files = [f for l in Path(rsp[1:]).read_text().split("\n") if l for f in shlex.split(l)]
other = [f for f in files if not f.startswith(str(TREE))]
was = {str(Path(f).relative_to(TREE)) for f in files if f.startswith(str(TREE))}
tree = {str(p.relative_to(TREE)) for top in ("OpenSwiftUI", "OpenSwiftUICore") for p in (TREE / top).rglob("*.swift")}
have = {str(p) for p in fresh if str(p).endswith(".swift") and str(p).split("/")[0] in ("OpenSwiftUI", "OpenSwiftUICore")}
used = other + [str(SRC / r) for r in sorted(have - (tree - was))]
(B / "o").mkdir(parents=True, exist_ok=True)
numbers = B / "numbers.json"
known = json.loads(numbers.read_text()) if numbers.exists() else {}
for f in used: known.setdefault(f, len(known))
numbers.write_text(json.dumps(known))
table = {f: {"object": str(B / f"o/{known[f]}.o"), "swift-dependencies": str(B / f"o/{known[f]}.swiftdeps"), "dependencies": str(B / f"o/{known[f]}.d")} for f in used}
table[""] = {"swift-dependencies": str(B / "module.swiftdeps")}
(B / "map.json").write_text(json.dumps(table)); (B / "sources.rsp").write_text("\n".join(shlex.quote(f) for f in used) + "\n")
a = [x.replace(str(TREE), str(SRC)) for x in a]
while "-j" in a: i = a.index("-j"); a[i + 1] = os.environ.get("JOBS", "4"); break
for flag in ("-emit-module-path", "-emit-module-interface-path", "-emit-module-interface"):
    if flag in a: i = a.index(flag); del a[i:i + (1 if flag.endswith("face") else 2)]
# The module that test programs are compiled with (suite/swiftbuild_one.sh takes it before the full build's one).
(B / "modules").mkdir(exist_ok=True); table[""]["swiftmodule"] = str(B / "modules/SwiftUI.swiftmodule"); (B / "map.json").write_text(json.dumps(table))
a = [x for x in a if x != "-emit-module" and not (FAST and x == "-O")] + ["-emit-module", "-emit-module-path", str(B / "modules/SwiftUI.swiftmodule")] + (["-Onone"] if FAST else [])
r = subprocess.run([*a, "-incremental", "-driver-show-incremental", "-output-file-map", str(B / "map.json"), f"@{B / 'sources.rsp'}"], capture_output=True, text=True, cwd=S)
text = r.stderr + r.stdout
(B / "log.txt").write_text(text)
compiled = len(set(re.findall(r"Queuing[^:]*: *\{compile: ([^}]+)\}", text)))
bad = sorted({m[0].replace(str(SRC) + "/", "") for m in re.finditer(r"^\S+?:\d+:\d+: error: .*$", text, re.M)})
print("\n".join(bad))
if r.returncode: sys.exit(f"compile failed ({r.returncode}), see {B}/log.txt")
middle = time.time()
link = shlex.split(commands[-1].replace("$ORIGIN", "\\$ORIGIN"))[2:]
end = link.index("&&") if "&&" in link else len(link)
link = link[:end]
at = next(i for i, x in enumerate(link) if x.startswith("@")); listed = D / link[at][1:]
keep = B / "link.rsp"
# Ninja takes its list away after a build that worked, so it is kept here. What is not compiled from Swift stays in it.
if listed.exists(): keep.write_text("\n".join(shlex.quote(x) for x in shlex.split(listed.read_text()) if not re.search(r"swift-objects/(swiftSwiftUI\.fat|SwiftUI\.(arm64|x86_64))/", x)) + "\n")
if not keep.exists(): sys.exit(f"no list of what is linked: {listed} (it stands there after a build that failed, or with ninja -d keeprsp)")
(B / "objects.rsp").write_text("\n".join(shlex.quote(table[f]["object"]) for f in used) + "\n" + keep.read_text())
link[at] = f"@{B / 'objects.rsp'}"
i = link.index("-o"); out = B / "SwiftUI"; link[i + 1] = str(out)
other_arch = "arm64" if ARCH == "x86_64" else "x86_64"
for i in range(len(link) - 1):
    if link[i] == "-arch" and link[i + 1] == other_arch: del link[i:i + 2]; break
while "-Xarch_arm64" in link and ARCH != "arm64": i = link.index("-Xarch_arm64"); del link[i:i + 2]
r = subprocess.run(link, capture_output=True, text=True, cwd=D)
if r.returncode: sys.exit("link failed: " + "\n".join(l for l in r.stderr.splitlines() if "warning" not in l)[:3000])
if len(sys.argv) > 1:
    target = L / sys.argv[1] / "libexec/darling/System/Library/Frameworks/SwiftUI.framework/Versions/A/SwiftUI"
    shutil.copyfile(out, str(target) + ".new"); os.chmod(str(target) + ".new", 0o755); shutil.chown(str(target) + ".new", "lab"); os.replace(str(target) + ".new", target)
print(f"{changed} files changed, {compiled or '?'} compiled, compile {middle - start:.0f} s, link {time.time() - middle:.0f} s")
if changed and not FAST: subprocess.run([sys.executable, str(Path(__file__).resolve().parents[2] / "compat/ledger.py"), "add", "SwiftUI: from a change to a test: seconds", f"{time.time() - start:.0f}", f"{compiled or '?'} of {len(used)} files reached"])
