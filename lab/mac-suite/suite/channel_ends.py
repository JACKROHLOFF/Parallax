"""Does darlingserver outlive programs that end while they wait for messages?

    channel_ends.py ENDING[,ENDING...] [SECONDS] [LANES]     ENDING: finish, exit, term, kill (see probes/channels.c), or `stopped`

Each lane has its own Mac folder and server, in which the small program /probes/channels starts 12 of itself at a time and ends them that way, over and over.
`stopped` leaves nothing to chance: the server waits at the moment it is about to take a message that has arrived on an event channel, every Mac program is ended with
SIGKILL, and the server goes on (server_spy.c does this inside the server). With the listener, who asks for the server's memory is printed as well.
A server that grows over SWOLLEN_MB (400; 120 with the listener) is frozen: what every thread does and what its memory consists of is printed. Run it under the sandbox's
memory limit only. Prints a JSON summary for each ending, and leaves case-server-ends.json for maclab.py.
"""
import bisect, json, os, re, signal, subprocess, sys, threading, time
from pathlib import Path
from server_look import D, FILE, OUT, SWOLLEN, below, look, server, size
endings, seconds, lanes = (sys.argv[1:] + ["kill", "30", "2"][len(sys.argv) - 1:])[:3]
PROGRAM, SPY, HALTED, lock = "/Volumes/SystemRoot/probes/channels-arm64", OUT / "spy.log", OUT / "spy.log.halted", threading.Lock()
def lane(n, ending, results, found):
    home = OUT / f"mac-{n}-{ending}"; env = {**os.environ, "DPREFIX": str(home), "DARLING_NOOVERLAYFS": "1"}
    if ending == "stopped": env |= {"SPY_HALT": str(OUT / "halt"), "SPY_MB": "100", "SPY_LOG": str(SPY)}
    subprocess.run([D, "shell", "/usr/bin/true"], env=env, cwd="/", stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
    s = server(home); assert s, "Darling didn't start"
    many, how = ("4", "finish") if ending == "stopped" else ("12", ending)
    job = subprocess.Popen([D, "shell", PROGRAM, how, many, seconds], env=env, cwd="/", stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if ending == "stopped": time.sleep(1); (OUT / "halt").touch()
    begin, first, top, sizes = time.monotonic(), size(s), 0, []
    while (t := time.monotonic() - begin) < float(seconds) + (8 if ending != "stopped" else 0) and not found:
        now = size(s); top = max(top, now)
        if not sizes or t - sizes[-1][0] > .25: sizes.append((round(t, 2), round(now)))
        if now > SWOLLEN:
            with lock:
                if not found: found.append(n); sizes.append((round(t, 2), round(now))); look(s, f"{ending}, {t:.2f} s after the start, {now:.0f} MB, {len(below(s))} programs left; seconds and MB: {sizes[-8:]}")
            break
        if job.poll() is not None and ending != "stopped": break
        time.sleep(.01)
    late = ending != "stopped" and not found and job.poll() is None; left = below(s) if late else []
    if late:  # which program doesn't end?
        print("LATE", json.dumps([[p, open(f"/proc/{p}/cmdline").read().replace("\0", " ")[-60:], open(f"/proc/{p}/stat").read().rsplit(")", 1)[1][1:2]] for p in left if os.path.exists(f"/proc/{p}/cmdline")]), flush=True)
    said = job.communicate()[0].strip()[-200:] if job.poll() is not None else ""
    results.append({"lane": n, "said": said, "late": late, "MB at first": round(first, 1), "most MB": round(top, 1), "server gone": server(home) is None})
    if not found and not late: subprocess.run([D, "shutdown"], env=env, capture_output=True, timeout=30)
    if p := server(home): os.kill(p, signal.SIGKILL)
    job.kill()
steps = []
for ending in endings.split(","):
    results, found = [], []; workers = [threading.Thread(target=lane, args=(n, ending, results, found)) for n in range(int(lanes))]
    for w in workers: w.start()
    for w in workers: w.join()
    if SPY.exists():
        names = sorted((int(a, 16), n) for a, k, n in (l.split(None, 2) for l in subprocess.run(["nm", "-C", "--defined-only", FILE], capture_output=True, text=True).stdout.splitlines() if l.count(" ") > 1) if k in "tTwW")
        def named(m):
            at = int(m[1], 16); i = bisect.bisect(names, (at, "~")) - 1
            return f"{names[i][1][:150]} +{at - names[i][0]:#x}" if i >= 0 else m[0]
        for l in SPY.read_text().splitlines(): print("SPY", re.sub(r"darlingserver\S*\(\+(0x\w+)\) \[\w+\]", named, l))
    swollen, ended = bool(found) or SPY.exists(), sum(int(m[1]) for r in results if (m := re.search(r"(\d+) programs ended", r["said"])))
    failed = sum(int(m[1]) for r in results if (m := re.search(r"(\d+) failed", r["said"])))
    summary = {"build": os.environ.get("SERVER_MEMORY_BUILD", "?"), "ending": ending, "swollen": swollen, "programs ended": ended, "failed": failed, "late": sum(r["late"] for r in results), "most MB": max((r["most MB"] for r in results), default=0), "lanes": results}
    if HALTED.exists(): summary["programs ended at the critical moment"] = int(HALTED.read_text())
    print(json.dumps(summary), flush=True)
    happened = HALTED.exists() if ending == "stopped" else ended > 100
    why = f"the server grew to {summary['most MB']} MB and went on" if swollen else "" if happened and len(results) == int(lanes) and not summary["late"] and not failed else \
        f"{len(results)} of {lanes} lanes, {ended} programs ended, {failed} failed, {summary['late']} late"
    steps.append({"step": f"programs that end by {ending}", "state": "FAIL" if swollen or why else "PASS", "why": why})
    if swollen: break
good = [s["step"] for s in steps if s["state"] == "PASS"]
(OUT / "case-server-ends.json").write_text(json.dumps({"steps": steps, "facts": {}, "last good step": good[-1] if good else ""}, indent=1)); sys.exit(any(s["why"] for s in steps))
