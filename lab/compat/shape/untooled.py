#!/usr/bin/env python3
"""untooled.py APPS SYSTEM...: which programs of the system the apps in the folder APPS start by path, and which of them no SYSTEM (libexec/darling of the package, of parts) has. An app that starts a program that isn't
there mostly says nothing, and a button of it does nothing. Reads the texts of every program in the apps; 20 seconds for 50 apps. APPS=1 names the apps."""
import collections, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

apps, systems = Path(sys.argv[1]), [Path(p) for p in sys.argv[2:]]
TOOL = re.compile(rb"(?<![\w.~}/-])(/(?:usr/)?(?:s?bin|libexec)/[A-Za-z][\w.+-]*|/System/Library/(?:CoreServices|PrivateFrameworks|Frameworks)/[\w ./-]+?/(?:MacOS|Resources|Support)/[A-Za-z][\w.+-]*)")
MAGIC = (b"\xcf\xfa\xed\xfe", b"\xca\xfe\xba\xbe", b"#!/b", b"#!/u")

def read(app):
    found = set()
    for folder, _, files in os.walk(app):
        for name in files:
            p = Path(folder) / name
            try:
                if p.is_symlink() or p.stat().st_size > 200 << 20: continue
                with p.open("rb") as f:
                    if f.read(4) not in MAGIC: continue
                    f.seek(0); found |= set(TOOL.findall(f.read()))
            except OSError: pass
    return app.name, {t.decode() for t in found}

with ThreadPoolExecutor(4) as pool: each = dict(pool.map(read, sorted(p for p in apps.iterdir() if p.is_dir())))
who = collections.defaultdict(set)
for app, tools in each.items():
    for t in tools: who[t].add(app)
missing = {t: a for t, a in who.items() if not any(os.path.lexists(str(s) + t) for s in systems)}
for t, a in sorted(missing.items(), key=lambda x: (-len(x[1]), x[0])): print(f"{len(a):4} {t}" + ("  " + " ".join(sorted(a)) if os.environ.get("APPS") else ""))
print(f"{len(each)} apps name {len(who)} programs, {len(missing)} of them aren't there", file=sys.stderr)
