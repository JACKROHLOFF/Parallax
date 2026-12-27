#!/usr/bin/env python3
"""leftover.py VERSION [lay]: parts of a version that Darling's build makes otherwise today. VERSION: a folder in LAB/exp/parts.

`hand.py whole` had laid the whole build under a version and left alone what was there already, even if that was older: OpenScripting was last week's shell ("STUB: OSACompile called"), so no AppleScript ran in
the "complete" Darling, and nobody was told. Compared are the names that a library exports, the functions that it has in name only, and, where the factory added nothing, the bytes.
With "lay": the build's own are laid down and the factory puts its parts to them again."""
import collections, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent)); import hand

LAB, BUILD = hand.LAB, hand.BUILD; T = LAB / "swift-compiler/usr/bin"; parts = LAB / "exp/parts" / sys.argv[1]; top = parts / "libexec/darling"; base = Path(os.path.realpath(LAB / "builds/all95-lab/darling")) / "opt/libexec/darling"
SHELL = re.compile(rb"(?:STUB: |Stub called: )([A-Za-z_0-9]+)(?: called)?\0")


TOUCHED = {json.loads(f.read_text())["install"] for f in (LAB / "factory/halves").glob("*.json")}  # what the factory put something into


def names(p):
    out = subprocess.run([T / "llvm-nm", "-gU", "-arch", "x86_64", p], capture_output=True, text=True, errors="replace").stdout
    return {f[-1] for l in out.split("\n") if len(f := l.split()) >= 3}


def look(item):
    o, to = item; a, r = BUILD / o, to.split("libexec/darling/", 1)[1] if "libexec/darling/" in to else None
    if not r or not a.is_file(): return None
    t = top / r if (top / r).is_file() else base / r
    if not t.is_file(): return r, o, "isn't there", 0
    x, y = a.read_bytes(), t.read_bytes()
    if x == y or x[:4] not in (b"\xca\xfe\xba\xbe", b"\xcf\xfa\xed\xfe"): return None
    hollow = {n for n in SHELL.findall(y)} - {n for n in SHELL.findall(x)}; own = names(a); there = names(t); lost = own - there
    was = {n.decode() for n in hollow if b"_" + n in {m.encode() for m in own}}
    if "/" + r not in TOUCHED and x != y and not was | lost: return r, o, "other bytes, and the factory has added nothing", 0
    if was or lost: return r, o, f"{len(was)} functions are empty in it and not in the build, {len(lost)} names are missing", len(was) + len(lost)
    return None


where = hand.plan()["where"]
with ThreadPoolExecutor(4) as pool: found = [f for f in pool.map(look, where.items()) if f]
found = [f for f in found if "WebKit.framework" not in f[0] and "usr/lib/native/" not in f[0]]  # those wrap the Linux libraries of the package that runs them
print(f"{len(where)} parts are built; {len(found)} of them are older or missing in {sys.argv[1]}")
for r, o, why, n in sorted(found, key=lambda f: -f[3])[:60]: print(f"  {r[-90:]:90} {why}")
(LAB / "scratch/leftover.json").write_text(json.dumps([[r, o, why] for r, o, why, _ in found], indent=1))
if sys.argv[2:] == ["lay"]:
    for r, o, *_ in found: t = top / r; t.parent.mkdir(parents=True, exist_ok=True); n = t.with_name(t.name + ".new"); subprocess.run(["cp", "-p", str(BUILD / o), str(n)], check=True); hand.linux_paths(n, hand.states()[-1]); n.rename(t)
    subprocess.run([str(hand.PY), "-B", str(hand.DEV / "factory/objc/assemble.py"), "again", *{Path(o).name for _, o, *_ in found}], env={**os.environ, "PARTS": str(parts), "AT_ONCE": "1", "JOBS": "2", "ASK": "0"}, capture_output=True); subprocess.run(["chown", "-R", "lab", str(parts)])
    print("laid down")
