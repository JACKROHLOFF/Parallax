#!/usr/bin/env python3
"""run.py CASES OUT: one attempt for each case, one after the other. Stops before a case when the allowance runs low, or when an attempt didn't get to its end."""
import glob, json, subprocess, sys, time
from pathlib import Path
here, out = Path(__file__).resolve().parent, Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
def used():
    """The highest share of each window that the last attempt was told"""
    logs = sorted(glob.glob("/srv/exam/logs/*.jsonl")); w = {}
    for line in open(logs[-1], errors="replace") if logs else []:
        if '"rate_limit_event"' in line: w = json.loads(line)["rate_limit_info"].get("unifiedWindows", w)
    return {k: v["utilization"] for k, v in w.items()}
for name in Path(sys.argv[1]).read_text().split():
    if list(out.glob(Path(name).stem + "-*.json")): print("done before", name); continue
    u = used(); print(time.strftime("%H:%M:%S"), name, "used so far", u, flush=True)
    if u.get("seven_day", 0) >= .88 or u.get("five_hour", 0) >= .8: print("PAUSED: the allowance runs low"); break
    before = set(glob.glob("/srv/exam/logs/*.jsonl")); subprocess.run([sys.executable, "-m", "parallax", "fast", "repair", name, "--out", str(out), "--agent", f"bash {here}/agent.sh"], cwd=here.parents[1])
    new = sorted(set(glob.glob("/srv/exam/logs/*.jsonl")) - before); last = [json.loads(l) for l in open(new[-1], errors="replace") if '"type":"result"' in l] if new else []
    if not last or last[-1].get("is_error"): print("STOPPED: this attempt didn't get to its end", new); break
print("over", used())
