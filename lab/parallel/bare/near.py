"""near.py foundation|appkit: how near this way of running is to Darling itself: of the calls that Darling answered like macOS when that was last written down (compat/calls/agree), which don't here, grouped. After calls.sh. TOP=40"""
import collections, os, sys
from pathlib import Path
group, WORK = sys.argv[1], os.environ.get("WORK", os.path.expanduser("~/bare-work")); C = Path(__file__).resolve().parents[2] / "compat/calls"; cases, ours = f"{WORK}/calls/{group}.cases", f"{WORK}/calls/{group}.tsv"
g = {"__file__": str(C / "against.py"), "__name__": "against"}; sys.path.insert(0, str(C)); sys.argv = ["against.py", group, ours, cases]; exec(compile((C / "against.py").read_text().split("count, differs, asked, agree")[0], "against", "exec"), g)
agree = set()
for w in (C / "agree" / f"{group}-x86_64.txt").read_text().split("\n", 1)[1].split(): a, _, b = w.partition("-"); agree.update(range(int(a), int(b or a) + 1))
last = dict(l.rstrip("\n").split("\t", 1) for l in open(ours + ".said", errors="replace") if "\t" in l) if os.path.exists(ours + ".said") else {}
found = collections.defaultdict(list)
for n in map(str, sorted(agree)):
    mac, here = g["clean"](g["mac"].get(n)), g["clean"](g["dar"].get(n))
    if mac != here: c = g["cases"][n]; found[f"{c[0]} {c[1]}{c[2]}" if not here or "ends" not in here else "ENDS " + " < ".join(x.strip().split(" + ")[0] for x in last.get(n, "").split(" | ")[:3])].append((n, c, mac, here))
print(f"{sum(map(len, found.values()))} of {len(agree)} calls that Darling answers like macOS don't here")
for k, v in sorted(found.items(), key=lambda x: -len(x[1]))[:int(os.environ.get("TOP", 40))]: n, c, mac, here = v[0]; print(len(v), k[:150], "| e.g.", n, c[0], c[2][:50], "| macOS", (mac or "")[:70], "| here", (here or "")[:70])
