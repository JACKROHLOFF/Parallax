"""versus.py 'LOGS' BASE.tsv [LINES]: while a full run (alltests.py) is still going, or after it was cut off: the tests that failed in its logs so far and passed in an
earlier run's scratch/all-TAG.tsv, with what they said. Those whose pass was a "second try" only count on the other kind of screen: ask them with SCREEN_SCALE=1 t.sh.
Example: versus.py "$LAB/runs/all-a6-*-?.log" $LAB/scratch/all-a5.tsv 3"""
import glob
import re
import sys

base = {line.split("\t")[0].replace("-x86_64", ""): line.rstrip("\n").split("\t") for line in open(sys.argv[2], errors="replace")}
show = int(sys.argv[3]) if len(sys.argv) > 3 else 4
now, said, name = {}, {}, None
for log in glob.glob(sys.argv[1]):
    for line in open(log, errors="replace"):
        found = re.match(r"^(ok|FAIL|SKIP)\s+(\S+?)-x86_64 (.*)", line)
        if found:
            name = found[2]
            now[name], said[name] = found[1], [found[3]]
        elif name and line.startswith("     "):
            said[name].append(line.strip())
worse = 0
for name, state in sorted(now.items()):
    before = base.get(name)
    if state == "FAIL" and before and before[1] == "ok":
        worse += 1
        print(name + ("  (second try before)" if "second try" in "".join(before[2:]) else ""))
        for line in said[name][:show]:
            print("   ", line[:190])
print(len(now), "so far,", worse, "worse than the base")
