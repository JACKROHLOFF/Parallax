"""What people and testers found when they looked at a lead: verdicts.tsv, one line each, and what follows from it for every detector.

yes  the claim is true: the source does what the detector says, and macOS doesn't     no  a false alarm     unsure  can't be told by reading
A round is a sample drawn by lot after a correction: only the newest one counts, for a detector fits what corrected it.
A bug file that names its detector ("Detector: `name`, `key`") counts by its status: confirmed is yes, not reproduced is no."""
import collections, math, re
from pathlib import Path

FILE = Path(__file__).resolve().parent / "verdicts.tsv"


def read(path=FILE):
    out = {}
    for line in path.read_text().splitlines() if path.exists() else ():
        p = line.split("\t")
        if len(p) >= 5 and not line.startswith("#"): out[p[0], p[1]] = {"verdict": p[2], "by": p[3], "why": p[4], "round": int(p[5]) if len(p) > 5 else 1}
    return out


def from_bugs(folder):
    out = {}
    for f in sorted(Path(folder).glob("*.md")):
        t = f.read_text(); m = re.search(r"^Detector: `([^`]+)`, `([^`]+)`", t, re.M); s = re.search(r"^status: *(.*)$", t, re.M)
        if m and s and (v := "yes" if s[1].startswith(("confirmed", "repaired")) else "no" if s[1].startswith("not reproduced") else None): out[m[1], m[2]] = {"verdict": v, "by": "the tester", "why": f.stem}
    return out


def add(rows, path=FILE, turn=1):
    have = read(path)
    with path.open("a") as f:
        for d, k, v, by, why in rows:
            if (d, k) not in have: f.write("\t".join([d, k, v, by, re.sub(r"\s+", " ", why)[:300], str(turn)]) + "\n")


def rate(verdicts, name):
    """(share that was right, lowest and highest share that fits the sample, yes, no, unsure): Wilson's interval, 95 %"""
    mine = [v for (d, _), v in verdicts.items() if d == name]; last = max((v.get("round", 0) for v in mine), default=0)  # a detector that was corrected by its false alarms has to be judged on others
    n = collections.Counter(v["verdict"] for v in mine if v.get("round", 0) == last or v["by"] == "the tester"); yes, no = n["yes"], n["no"]; all_ = yes + no
    if not all_: return None, 0.0, 1.0, 0, 0, n["unsure"]
    z, p = 1.96, yes / all_; mid, half, low = p + z * z / (2 * all_), z * math.sqrt(p * (1 - p) / all_ + z * z / (4 * all_ * all_)), 1 + z * z / all_
    return p, max(0.0, (mid - half) / low), min(1.0, (mid + half) / low), yes, no, n["unsure"]
