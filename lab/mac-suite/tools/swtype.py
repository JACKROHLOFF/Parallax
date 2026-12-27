#!/usr/bin/env python3
"""swtype.py FILE...: checks some of SwiftUI's sources (paths under OpenSwiftUI/Sources, new ones too) against all the others in the checkout upstream-watch/with-authors, without writing anything.
SRC=folder: another checkout. LINK=1: compiles them too and says whether they would link. EMIT=1: compiles to an object in scratch/swtype.o, to look at its names."""
import os, re, shlex, subprocess, sys
from pathlib import Path
L = Path(os.environ["LAB"]); D = L / "devbuild"; TREE = D / "src/external/swift/openswiftui-stage/Sources"
CHECKOUT = Path(os.environ.get("SRC", L / "upstream-watch/with-authors/Sources")); SRC = L / "scratch/osui-stage/Sources"
r = subprocess.run([sys.executable, str(L / "src/darling-work/src/external/swift/overlays/OpenSwiftUI/stage/stage-as-swiftui.py"), str(CHECKOUT), str(SRC)], capture_output=True, text=True)
if r.returncode: sys.exit(r.stderr[-2000:])
cmd = next(l for l in subprocess.run(["ninja", "-C", str(D), "-t", "commands", "src/external/swift/SwiftUI.framework/Versions/A/SwiftUI"], capture_output=True, text=True).stdout.splitlines() if "-module-name SwiftUI " in l and "swiftc" in l and "x86_64-apple" in l)
cmd = cmd.split("&&", 1)[1].split(" && ")[0]
a = shlex.split(cmd); i = a.index("-output-file-map"); del a[i:i + 2]
rsp = next(x for x in a if x.startswith("@")); a.remove(rsp); a.remove("-c")
files = [f for l in Path(rsp[1:]).read_text().split("\n") if l for f in shlex.split(l)]
rel = [Path(f).relative_to(TREE) if f.startswith(str(TREE)) else f for f in files]
known = {str(r) for r in rel}
have = {str(p.relative_to(SRC)) for top in ("OpenSwiftUI", "OpenSwiftUICore") for p in (SRC / top).rglob("*.swift")}
used = [SRC / r if not str(r).startswith("/") else Path(r) for r in rel if str(r).startswith("/") or str(r) in have]
tree = {str(p.relative_to(TREE)) for top in ("OpenSwiftUI", "OpenSwiftUICore") for p in (TREE / top).rglob("*.swift")}
used += [SRC / r for r in sorted(have - known - (tree - known))]
a = [x.replace(str(TREE), str(SRC)) for x in a]
for flag in ("-no-whole-module-optimization", "-enable-batch-mode"):
    if flag in a: a.remove(flag)
while "-j" in a: i = a.index("-j"); del a[i:i + 2]
jobs = subprocess.run([*a, "-typecheck", "-driver-print-jobs", *map(str, used)], capture_output=True, text=True, cwd=D / "src/external/swift")
line = next((l for l in jobs.stdout.splitlines() if "-frontend" in l), None)
if not line: sys.exit(jobs.stderr[-3000:])
f = shlex.split(line)
listed = None
out = []
skip = False
for x in f:
    if x == "-primary-file": continue
    if x in ("-typecheck", "-emit-module", "-experimental-skip-non-inlinable-function-bodies-without-types"): continue
    if x.endswith(".swift") and x.startswith("/"): continue
    if x in ("-filelist", "-primary-filelist"): skip = True; continue
    if skip: skip = False; continue
    out.append(x)
print([x for x in out if re.search("emit|output|-o$|diagnos|depend", x)][:20], file=sys.stderr) if os.environ.get("SHOW") else None
for flag in [x for x in out if re.match(r"-(emit-.*-path|serialize-diagnostics-path|supplementary-output-file-map|index-.*|o)$", x)]:
    i = out.index(flag); del out[i:i + 2]
want = [str(SRC / p) if not p.startswith("/") else p for p in sys.argv[1:]]
Path(L / "scratch/swtype.files").write_text("\n".join(map(str, used + [Path(w) for w in want if Path(w) not in used])) + "\n")
Path(L / "scratch/swtype.primary").write_text("\n".join(want) + "\n")
if os.environ.get("EMIT") or os.environ.get("LINK"):
    objs = [str(L / f"scratch/swtype-{n}.o") for n in range(len(want))]
    out += ["-c"] + [y for o in objs for y in ("-o", o)]
elif os.environ.get("TBD"):
    # All public names of the module as it would be built, compared with those that apps want.
    tbd = L / "scratch/swtype.tbd"
    out = [x for x in out if x != "-primary-filelist"]
    r = subprocess.run([*out, "-typecheck", "-emit-tbd-path", str(tbd), "-tbd-install_name", "/System/Library/Frameworks/SwiftUI.framework/SwiftUI", "-filelist", str(L / "scratch/swtype.files")], capture_output=True, text=True, cwd=D / "src/external/swift")
    print("\n".join(l for l in (r.stderr + r.stdout).splitlines() if "error:" in l)[:3000])
    names = set(re.findall(r"_\$s[A-Za-z0-9_]+", tbd.read_text()))
    lost = [l for l in (L / "scratch/swiftui-missing.txt").read_text().split() if l not in names]
    (L / "scratch/swiftui-still.txt").write_text("\n".join(lost) + "\n")
    print(f"{len(names)} names, {len(lost)} still missing")
    subprocess.run([sys.executable, str(Path(__file__).resolve().parents[2] / "compat/ledger.py"), "add", "SwiftUI names that apps ask for and we lack: names", str(len(lost)), "swtype.py TBD=1"]); sys.exit()
else:
    out += ["-typecheck"]
r = subprocess.run([*out, "-filelist", str(L / "scratch/swtype.files"), "-primary-filelist", str(L / "scratch/swtype.primary")], capture_output=True, text=True, cwd=D / "src/external/swift")
text = r.stderr + r.stdout
bad = [m for m in re.finditer(r"^(\S+?):(\d+):(\d+): error: (.*)$", text, re.M)]
shown = set()
for m in bad:
    k = m[0].replace(str(SRC) + "/", "")
    if k not in shown: shown.add(k); print(k)
if not bad and r.returncode: print(text[-3000:])
print(f"{len(shown)} errors in {len(want)} files; {len(used)} sources")
if os.environ.get("LINK") and not bad:
    # Which descriptions of opaque results do the new objects ask for, and does any object of the last quick build (swbuild.py), or a new one, have them? (See OPAQUE in stage-as-swiftui.py.)
    nm = next(iter(sorted(Path("/nix/store").glob("*-llvm-2*/bin/llvm-nm"))), "nm")
    def names(files, flag): return set(re.findall(r"\S+QOMQ\b", subprocess.run([str(nm), flag, *map(str, files)], capture_output=True, text=True).stdout))
    objs = [L / f"scratch/swtype-{n}.o" for n in range(len(want))]
    asked = names(objs, "-u"); here = names(objs, "--defined-only")
    if asked - here: here |= names((L / "scratch/swbuild-x86_64/o").glob("*.o"), "--defined-only")
    demangle = next(iter(Path("/nix/store").glob("*-swift-toolchain-*/usr/bin/swift-demangle")), "cat")
    lost = sorted(asked - here)
    print(f"{len(lost)} results of functions that exist only as text (@_alwaysEmitIntoClient): these do not link" if lost else "links")
    if lost: print(subprocess.run([str(demangle), "-simplified"], input="\n".join(lost), capture_output=True, text=True).stdout[:3000])
if os.environ.get("NOTES"): print(text[:6000].replace(str(SRC) + "/", ""))
