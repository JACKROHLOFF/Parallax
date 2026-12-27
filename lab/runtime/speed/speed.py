#!/usr/bin/env python3
"""speed.py run OUT.json [ROUNDS]        the price of the system's border: boundary.c in Darling and on Linux itself, turn and turn about (default 5 times), and the time
                                       until a program has started and ended; compat/speed/basics.m beside them. One round takes about 12 seconds.
   speed.py compare OLD.json NEW.json   what got slower: only what is outside the spread of both (every new round above every old one) and at least 1.3 times. Ends with 1 then.
   speed.py show FILE.json              the table, the dearest compared with Linux first
Only runs from the same computer can be compared; 'floor' (Linux in the same minute) says whether the computer itself had changed."""
import json, os, re, statistics, subprocess, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent; GUEST = HERE.parent / "guest.sh"; LAB = Path(os.environ.get("LAB", "/srv/lab")); PROBES = LAB / "probes"
LINE = re.compile(r"^(.+?)\s{1,}([0-9.]+)$")


def numbers(text): return {m[1].strip(): float(m[2]) for line in text.splitlines() if (m := LINE.match(line))}
def guest(program, *a, seconds=120): return subprocess.run(["bash", str(GUEST), "run", str(program), *a], capture_output=True, text=True, env={**os.environ, "TIME": str(seconds)})


def started(command, n=9):
    took = []
    for _ in range(n):
        t = time.perf_counter(); subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL); took.append((time.perf_counter() - t) * 1e9)
    return min(took)


def run(out, rounds):
    PROBES.mkdir(exist_ok=True)
    (PROBES / "hello.m").write_text('#import <Foundation/Foundation.h>\nint main(void) { @autoreleasepool { [[NSUserDefaults standardUserDefaults] objectForKey:@"x"]; puts([[NSString stringWithFormat:@"%@", [NSDate date]] UTF8String]); } return 0; }\n')
    for f in (HERE / "boundary.c", HERE.parent.parent / "compat/speed/basics.m", PROBES / "hello.m"): subprocess.run(["bash", str(GUEST), "build", str(f)], check=True)
    subprocess.run(["cc", "-O1", "-pthread", "-w", "-o", str(PROBES / "boundary-native"), str(HERE / "boundary.c")], check=True)
    guest(PROBES / "hello")  # the first program of all sets up the Mac folder
    sets = {"darling": {}, "floor": {}, "basics": {}}; load = []
    for i in range(rounds):
        load.append(os.getloadavg()[0])
        done = guest(PROBES / "boundary")
        if "END" not in done.stdout: sys.exit(f"boundary didn't end:\n{done.stdout[-500:]}{done.stderr[-500:]}")
        got = {"darling": numbers(done.stdout), "floor": numbers(subprocess.run([str(PROBES / "boundary-native")], capture_output=True, text=True).stdout), "basics": numbers(guest(PROBES / "basics").stdout)}
        got["darling"]["start: a Foundation program"] = started(["bash", str(GUEST), "run", str(PROBES / "hello")])
        got["floor"]["start: a Foundation program"] = started(["bash", "-c", "exec timeout 60 /bin/true"])
        for k, v in got.items():
            for name, ns in v.items(): sets[k].setdefault(name, []).append(ns)
        print(f"round {i + 1}: {len(got['darling'])} prices", flush=True)
    Path(out).write_text(json.dumps({"when": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "machine": f"{os.uname().machine}, {os.cpu_count()} processors, Linux {os.uname().release}", "build": os.environ.get("BUILD_ID", ""), "load": load, "unit": "ns, one entry a round", **sets}, indent=1) + "\n")
    show(out)


def show(f):
    d = json.loads(Path(f).read_text()); mid = statistics.median; rows = []
    for name, v in d["darling"].items(): rows.append((mid(v) / mid(d["floor"][name]) if name in d["floor"] else 0, name, mid(v), min(v), max(v), mid(d["floor"][name]) if name in d["floor"] else None))
    print(f"{d['when']}  {d['machine']}  {d['build']}  load {max(d['load']):.1f}\n{'':32}{'Darling us':>11}{'lowest':>10}{'highest':>10}{'Linux us':>10}{'times':>7}")
    for r, name, m, lo, hi, fl in sorted(rows, key=lambda x: -x[0]): print(f"{name:32}{m / 1000:11.2f}{lo / 1000:10.2f}{hi / 1000:10.2f}" + (f"{fl / 1000:10.2f}{r:7.1f}" if fl else ""))


def compare(a, b):
    old, new = (json.loads(Path(f).read_text()) for f in (a, b)); worse = 0
    if old["machine"] != new["machine"]: sys.exit("not the same computer: nothing to compare")
    for group in ("floor", "darling", "basics"):
        for name, v in old[group].items():
            w = new[group].get(name)
            if not w: print(f"GONE    {group}: {name}"); worse += group != "floor"; continue
            r = statistics.median(w) / statistics.median(v)
            if len(v) < 3 or len(w) < 3: sys.exit("fewer than three rounds: the spread isn't known")
            if min(w) > max(v) and r >= 1.3: print(f"{'computer' if group == 'floor' else 'SLOWER':8}{group}: {name}  {r:.2f} times"); worse += group != "floor"
            elif max(w) < min(v) and r <= 1 / 1.3: print(f"faster  {group}: {name}  {1 / r:.2f} times")
    print(f"{worse} slower or gone"); return worse


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["run"] and len(a) > 1: run(a[1], int(a[2]) if len(a) > 2 else 5)
    elif a[:1] == ["show"] and len(a) == 2: show(a[1])
    elif a[:1] == ["compare"] and len(a) == 3: sys.exit(bool(compare(a[1], a[2])))
    else: sys.exit(__doc__)
