#!/usr/bin/env python3
"""recorder.py [FILE] [SECONDS], or --sum FILE: a flight recorder for the computer itself. Every two seconds one line, forced onto the disk, so that it survives a crash:
time, load, free memory, hottest part of the processor, fans, power, sandboxes running, requests that the graphics driver refused. Only reads. Made after the crash
of 22 December 2026, whose cause the system's log didn't show. Ends after SECONDS (1 hour), or when stopped."""
import glob, os, subprocess, sys, time
from pathlib import Path
if sys.argv[1:2] == ["--sum"]:  # what the last recording in a file saw
    lines = [l.split() for l in Path(sys.argv[2]).read_text().split("---")[-1].splitlines() if " load " in l]; n = lambda i: [float(l[i].strip("GBCW") or 0) for l in lines if l[i] != "?"]
    sys.exit(print(f"{len(lines) * 2} s: hottest {max(n(6)):.0f} C, least free memory {min(n(4)):.1f} GB, most power {max(n(10)):.0f} W, most sandboxes {max(n(12)):.0f}, load {max(n(2)):.1f}, refused {lines[-1][14]}, unanswered sensors {sum(l[6] == '?' for l in lines)}"))
out = Path(sys.argv[1] if len(sys.argv) > 1 else Path(os.environ["S"]) / "recorder.txt"); end = time.monotonic() + float(sys.argv[2] if len(sys.argv) > 2 else 3600)

def read(p):
    try: return Path(p).read_text().strip()
    except OSError: return ""  # the sensors sometimes don't answer; that is worth knowing too

sensors = {(read(p[:-5] + "label") or os.path.basename(p)): p for p in glob.glob("/sys/class/hwmon/hwmon*/*_input")}
def one(word, scale, unit):
    p = next((sensors[n] for n in sensors if word in n), None); v = read(p) if p else ""
    return f"{int(v) / scale:.0f}{unit}" if v.lstrip("-").isdigit() else "?"

with out.open("a") as f:
    f.write(f"--- {time.strftime('%F %T')}: started\n")
    while time.monotonic() < end:
        free = next(int(l.split()[1]) for l in read("/proc/meminfo").splitlines() if l.startswith("MemAvailable")) / 2**20
        boxes = sum(1 for p in glob.glob("/proc/[0-9]*/comm") if read(p) == "bwrap") // 2
        refused = subprocess.run("journalctl -b 0 -k --no-pager -q -g 'capacity refusal' | tail -1 | grep -o 'count=[0-9]*'", shell=True, capture_output=True, text=True).stdout.strip() or "none"
        f.write(f"{time.strftime('%T')} load {os.getloadavg()[0]:.1f} free {free:.1f}GB cpu {one('CPU Die Max', 1000, 'C')} fans {one('Fan 1', 1, '')}/{one('Fan 2', 1, '')} "
                f"power {one('Total System Power', 1e6, 'W')} boxes {boxes} refused {refused}\n")
        f.flush(); os.fsync(f.fileno()); time.sleep(2)
