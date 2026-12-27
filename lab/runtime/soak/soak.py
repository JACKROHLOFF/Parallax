#!/usr/bin/env python3
"""soak.py run OUT.json [OPERATION...]   each operation of soak.m some thousand times in a process of its own; what is left behind, per 1,000 rounds, in the program and in darlingserver
   soak.py compare OLD.json NEW.json      leaks that are new or twice as large (ends with 1)
   ROUNDS (default 3000; those that start programs: a tenth). BUILT=1: the program is there already (for two runs at once)
A leak is only called one if it is there at both lengths: the operation runs with ROUNDS and again with three times as many, and what stays must grow with them; what does is asked a third time, with six times as many. One-time costs don't."""
import json, os, re, subprocess, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent; GUEST = HERE.parent / "guest.sh"; LAB = Path(os.environ.get("LAB", "/srv/lab")); PROGRAM = LAB / "probes/soak"; PREFIX = os.environ.setdefault("PREFIX", str(LAB / "prefix"))
SLOW = {"fork", "spawn", "nstask"}
# what one round may leave without being called a leak: a mapping, port, descriptor or thread for 100 rounds, 20 bytes of memory
FLOOR = {"mappings": 10, "resident-KB": 20, "port-names": 10, "descriptors": 5, "threads": 5, "server-KB": 60, "server-descriptors": 5, "server-threads": 5, "server-KB-after-its-end": 60}


def server():
    for p in Path("/proc").iterdir():
        if p.name.isdigit():
            try:
                line = (p / "cmdline").read_bytes().split(b"\0")
                if line[0].endswith(b"darlingserver") and PREFIX.encode() in line: return p
            except OSError: pass
    sys.exit(f"no darlingserver for {PREFIX}")


def look():
    p = server(); s = (p / "status").read_text()
    # not RssAnon: Linux adds that up late
    return {"server-KB": int(re.search(r"^Anonymous:\s+(\d+)", (p / "smaps_rollup").read_text(), re.M)[1]), "server-descriptors": len(os.listdir(p / "fd")), "server-threads": int(re.search(r"Threads:\s+(\d+)", s)[1])}


def once(name, rounds):
    job = subprocess.Popen(["bash", str(GUEST), "run", str(PROGRAM), name, str(rounds)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env={**os.environ, "KEEP_INPUT": "1", "TIME": "100", "GUEST_ENV": "SECONDS_EACH=" + os.environ.get("SECONDS_EACH", "12")})
    got, before, said = {}, None, []
    for line in job.stdout:
        line = line.strip(); said.append(line)
        if line == "BEFORE": before = look(); job.stdin.write("\n"); job.stdin.flush()
        elif line == "AFTER":
            after = look(); got.update({k: after[k] - before[k] for k in after}); job.stdin.write("\n"); job.stdin.flush()
        elif m := re.match(r"note left (\S+) (-?\d+)", line): got[m[1]] = int(m[2])
        elif m := re.match(r"note (rounds|microseconds-each) ([0-9.]+)", line): got[m[1]] = float(m[2])
    job.wait()
    if "END" not in said or before is None: return {"trouble": f"ended with {job.returncode}: " + " / ".join(said[-4:])[:400]}
    time.sleep(0.5); got["server-KB-after-its-end"] = look()["server-KB"] - before["server-KB"]; return got


def run(out, only):
    if not os.environ.get("BUILT"): subprocess.run(["bash", str(GUEST), "build", str(HERE / "soak.m")], check=True)
    names = [n for n in subprocess.run(["bash", str(GUEST), "run", str(PROGRAM)], capture_output=True, text=True).stdout.split() if re.fullmatch(r"[a-z-]+", n)]
    result = {}; many = int(os.environ.get("ROUNDS", "3000"))
    for name in only or names:
        n = many // 10 if name in SLOW else many; short, long = once(name, n), once(name, 3 * n)
        if "trouble" in short or "trouble" in long: result[name] = {"trouble": short.get("trouble") or long["trouble"]}; print(f"{name:18} TROUBLE {result[name]['trouble'][:160]}", flush=True); continue
        leaks = {}
        more = long["rounds"] - short["rounds"]
        if more < short["rounds"] * 0.5: result[name] = {"trouble": f"too slow to tell: {short['rounds']:.0f} and {long['rounds']:.0f} rounds"}; print(name, result[name]["trouble"]); continue
        for k, least in FLOOR.items():
            slope = (long[k] - short[k]) * 1000 / more; per = long[k] * 1000 / long["rounds"]
            if slope >= least and per >= least / 2: leaks[k] = round(per, 1)
        if leaks:  # and again, twice as long: memory comes in steps, and one step in a short run looks like a slope
            longer = once(name, 6 * n); extra = longer.get("rounds", 0) - long["rounds"]
            if extra >= long["rounds"] * 0.5: leaks = {k: v for k, v in leaks.items() if (longer[k] - long[k]) * 1000 / extra >= max(FLOOR[k], v / 3)}
        result[name] = {"left per 1000 rounds": leaks, "short": short, "long": long}
        print(f"{name:18} {long['microseconds-each']:9.1f} us  " + (", ".join(f"{k} {v:g}" for k, v in leaks.items()) or "nothing left"), flush=True)
    if only and Path(out).exists(): result = json.loads(Path(out).read_text())["operations"] | result  # some asked again: the others stay
    Path(out).write_text(json.dumps({"when": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "build": os.environ.get("BUILD_ID", ""), "floor": FLOOR, "operations": result}, indent=1) + "\n")


def compare(a, b):
    old, new = (json.loads(Path(f).read_text())["operations"] for f in (a, b)); worse = 0
    for name, was in old.items():
        now = new.get(name, {"trouble": "not run"})
        if "trouble" in now:
            if "trouble" not in was: print("LOST", name, now["trouble"]); worse += 1
            continue
        for k, v in now["left per 1000 rounds"].items():
            had = was.get("left per 1000 rounds", {}).get(k, 0)
            if v > 2 * had: print(f"LEAK {name}: {k} {v:g} per 1000 (before {had:g})"); worse += 1
        for k in was.get("left per 1000 rounds", {}).keys() - now["left per 1000 rounds"].keys(): print(f"gone {name}: {k}")
    print(f"{worse} worse"); return worse


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["run"] and len(a) > 1: run(a[1], a[2:])
    elif a[:1] == ["compare"] and len(a) == 3: sys.exit(bool(compare(a[1], a[2])))
    else: sys.exit(__doc__)
