"""swiftgap.py ROOT APP...: which Swift names of the system's frameworks some apps bind that this Darling lacks, where another of its libraries has them, and how many apps want each.
ARCH as in missing.py. DETAIL=SwiftUI lists the names of one framework, most wanted first."""
import os, re, subprocess, sys
from collections import defaultdict
from pathlib import Path
sys.argv, args = [sys.argv[0], sys.argv[1]], sys.argv[2:]
exec(open(Path(__file__).parent / "missing.py").read() if (Path(__file__).parent / "missing.py").exists() else open(os.environ["MISSING"]).read())
have = defaultdict(set)
for d in (Path(ROOT) / "usr/lib/swift").glob("*.dylib"):
    for s in exports("/usr/lib/swift/" + d.name) or (): have[s].add(d.name)
want = defaultdict(lambda: defaultdict(set)); weakly = defaultdict(lambda: defaultdict(set)); bound = defaultdict(lambda: defaultdict(set))
for app in args:
    name = Path(app).stem
    for f in machos(app):
        h = run("llvm-otool", "-arch", ARCH, "-l", f); deps = {m[2]: m[1] for m in re.finditer(r"cmd LC_(LOAD|LOAD_WEAK|REEXPORT)_DYLIB\n.*?name (\S+)", h, re.S)}
        short = {os.path.basename(d).rsplit(".dylib", 1)[0]: d for d in deps}
        for line in run("llvm-nm", "-arch", ARCH, "-u", "-m", f).splitlines():
            m = re.match(r"\s*\(undefined\) (weak )?external (\S+) \(from (\S+)\)", line)
            if not m: continue
            d = short.get(m[3]) or next((v for k, v in short.items() if k.split(".")[0] == m[3].split(".")[0]), None)
            if not d or not d.startswith(("/System", "/usr")): continue
            e, lib = exports(d), os.path.basename(d); bound[lib][m[2]].add(name)
            if e is None or m[2] in e: continue
            (weakly if m[1] or deps[d] == "LOAD_WEAK" else want)[lib][m[2]].add(name)
if only := os.environ.get("DETAIL"):
    names = sorted(want[only].items(), key=lambda x: (-len(x[1]), x[0]))
    plain = subprocess.run([os.environ.get("DEMANGLE", "swift-demangle"), "--simplified"], input="\n".join(n for n, _ in names), capture_output=True, text=True).stdout.splitlines()
    for (n, apps), p in zip(names, plain): print(len(apps), n if os.environ.get("RAW") else "", p, "" if len(apps) > 3 else "<- " + ", ".join(sorted(apps)))
else:
    for lib, names in sorted(want.items(), key=lambda x: -len(x[1])):
        else_where = [n for n in names if n in have]
        print(f"{lib}: {len(bound[lib])} bound, {len(names)} missing ({len(weakly[lib])} more only weakly), {len(else_where)} of them are in {sorted({x for n in else_where for x in have[n]})}")
