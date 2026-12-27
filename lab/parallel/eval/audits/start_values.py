#!/usr/bin/env python3
"""start_values.py OUT.tsv: takes each change of repairs/start-values.patch out of the base by itself (gate --reverse --complete) and says what goes with it: right answers of the calls it was found with, of the parts of them that are kept for proof (these repairs had seen
them all), and of the factory's sessions, which nobody had looked at when it was made. A change that only fits the recording loses nothing there, or wins when it is gone."""
import collections, json, os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
EVAL = Path(__file__).resolve().parents[1]; text = (EVAL.parent / "repairs/start-values.patch").read_text(errors="surrogateescape"); parts = []


def blocks(hunk):
    """Each group of lines that stand together, as a hunk of its own between its neighbours as they are now."""
    top, *lines = hunk.rstrip("\n").split("\n"); start = int(re.search(r"\+(\d+)", top)[1]); groups, k = [], 0
    while k < len(lines):
        if lines[k][:1] in "+-" and lines[k]:
            e = k
            while e < len(lines) and lines[e][:1] in "+-" and lines[e]: e += 1
            groups.append((k, e)); k = e
        else: k += 1
    for g in groups:
        out = []
        for i, l in enumerate(lines):
            if g[0] <= i < g[1]: out.append(l)
            elif l[:1] != "-": out.append(" " + l[1:])
        old, new = sum(l[:1] != "+" for l in out), sum(l[:1] != "-" for l in out); yield f"@@ -{start},{old} +{start},{new} @@\n" + "\n".join(out) + "\n"


for f in re.split(r"(?m)^(?=--- a/)", text)[1:]:
    head, *hunks = re.split(r"(?m)^(?=@@ )", f); parts += [(re.search(r"\+\+\+ b/(\S+)", head)[1], head, b) for h in hunks for b in blocks(h)]
work = Path(tempfile.mkdtemp()); jobs = []
for i, (file, head, h) in enumerate(parts): p = work / f"{i:02}-{Path(file).name}.patch"; p.write_text(head + h, errors="surrogateescape"); jobs.append((i, file, h, p))


def one(job):
    i, file, h, p = job; v = json.loads(subprocess.run([EVAL / "gate", "--reverse", "--complete", *sys.argv[2:], p], capture_output=True, text=True).stdout); t = collections.Counter(v.get("total", {})); tests = v.get("tests", {})
    line = " / ".join(l[1:].strip() for l in h.split("\n") if l[:1] == "+")[:150]; r = [i, Path(file).name, line, v["verdict"], t["won"] - t["proof_won"], t["proof_won"], t["lost"], t["sessions_won"], t["sessions_proof_won"], t["sessions_lost"], sum(len(x["won"]) for x in tests.values()), sum(len(x["lost"]) for x in tests.values()), "; ".join(v["reasons"])[:200], len(v.get("flags") or [])]
    print("\t".join(map(str, r)), flush=True); return r


with ThreadPoolExecutor(int(os.environ.get("JOBS", 3))) as pool: rows = list(pool.map(one, jobs))
Path(sys.argv[1]).write_text("change\tfile\tnew line\tverdict\tcalls won, work\tcalls won, proof\tcalls lost\tsessions won\tof them outside work\tsessions lost\ttests won\ttests lost\treason\tflags\n" + "".join("\t".join(map(str, r)) + "\n" for r in rows))
