"""order_x86.py: the Intel JavaScript program with and without the chip's own Intel memory order, alternating. About a minute."""
import os, subprocess, time
import mac
from desktop import OUT
mac.setup(); D = str(mac.DARLING / "bin/darling")
subprocess.run([D, "shell", "/usr/bin/true"], cwd="/", stderr=subprocess.DEVNULL)
got = {"with": [], "without": []}; start = time.monotonic(); hint = ""
for i in range(20):
    if time.monotonic() - start > 80: break
    kind = "with" if i % 2 else "without"
    env = ["MACLAB_TRY_TSO=1"] if kind == "with" else []
    t = time.monotonic(); log = OUT / "one.log"
    job = subprocess.Popen([D, "shell", "/usr/bin/env", *env, mac.guest("/probes/script-x86_64")], stdout=log.open("w"), stderr=subprocess.STDOUT, cwd="/")
    while job.poll() is None and time.monotonic() - t < 6: time.sleep(.1)
    said = log.read_text()
    got[kind].append(f"{time.monotonic() - t:.1f}s" if "5 of 5 right" in said else "HANG" if job.poll() is None else f"exit {job.returncode}")
    if kind == "with": hint = said[-120:]
    for p in mac.processes():
        if any(a.endswith("script-x86_64") for a in p["argv"][:3]) and "mldr" in p["exe"]: os.kill(p["pid"], 9)
    job.kill()
for k, v in got.items(): print(k, len(v), v)
print(repr(hint)); mac.stop()
