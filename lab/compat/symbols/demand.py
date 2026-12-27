#!/usr/bin/env python3
"""demand.py NAMES OUT.json [APP...]: which system symbols do the downloaded farm apps name? NAMES: all names, one a line.

Long names stand in the programs as text; Swift keeps names of up to 15 letters inside its instructions, as two numbers. Unpacks one app after another."""
import collections
import json
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "farm"))
names = Path(sys.argv[1]).read_text().split("\n")
long_ = {n.encode() for n in names if len(n) >= 4}
short = {}
for n in names:
    b = n.encode()
    if 4 <= len(b) <= 15: short.setdefault(b[:8].ljust(8, b"\0") if len(b) >= 8 else b.ljust(8, b"\0"), []).append(b)
tokens = re.compile(rb"[a-z0-9]+(?:\.[a-z0-9]+)*")
starts = re.compile(b"|".join(re.escape(k) for k in sorted(short)))
def look(app):
    found = set()
    for f in app.rglob("*"):
        try:
            if f.is_symlink() or not f.is_file() or f.stat().st_size < 4096: continue
            with f.open("rb") as h: magic = h.read(4)
            nib = f.suffix in (".nib",)
            if magic not in (b"\xca\xfe\xba\xbe", b"\xcf\xfa\xed\xfe") and not nib: continue
            data = f.read_bytes()
        except OSError: continue
        for part in re.findall(rb"\0([a-z0-9][a-z0-9.]{3,60})(?=\0)", data):
            if part in long_ and (b"." in part or len(part) > 6): found.add(part.decode())
        if nib: continue
        for m in starts.finditer(data):
            for b in short[m.group()]:
                rest = b[8:]
                if not rest:
                    if b"." in b or len(b) == 8 or data[m.start() - 2:m.start()] and data[m.start() - 2] in (0x48, 0x49): found.add(b.decode())
                    continue
                near = data[m.end():m.end() + 24]
                tag = bytes([0xE0 | len(b)])
                if rest.ljust(7, b"\0") + tag in near: found.add(b.decode())
    return app.name, sorted(found)
def one(token):
    import farm
    base = farm.LAB / "apps/new/symbols"
    try:
        farm.fetch(token, SPECS[token], base)
        return token, look(base / token)[1]
    except Exception as e:
        return token, f"not read: {e}"
    finally:
        shutil.rmtree(base / token, ignore_errors=True)


if __name__ == "__main__":
    import farm
    os.environ.setdefault("SEVENZIP", subprocess.run(["nix", "build", "--impure", "--no-link", "--print-out-paths", "--expr", f"(import {os.environ['MACLAB_NIXPKGS']} {{}})._7zz"], capture_output=True, text=True).stdout.strip() + "/bin/7zz")
    SPECS = json.loads((farm.FARM / "list.json").read_text())
    have = {p.name.split(".")[0] for p in (farm.LAB / "farm/downloads").iterdir()}
    todo = sys.argv[3:] or sorted(have & set(SPECS))
    with ProcessPoolExecutor(2) as pool:
        out = dict(pool.map(one, todo))
    Path(sys.argv[2]).write_text(json.dumps(out, indent=0, sort_keys=True))
    read = {a: v for a, v in out.items() if isinstance(v, list)}
    count = collections.Counter(n for v in read.values() for n in v)
    print(len(read), "apps read,", sum(bool(v) for v in read.values()), "name symbols;", len(count), "names;", sum(count.values()), "uses")
    print(" ".join(f"{n}:{c}" for n, c in count.most_common(80)))
