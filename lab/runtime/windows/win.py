"""win.py SECONDS PROGRAM [ARG...]: a program under the Darling with windows (RT_LAY), on the repository's own hidden desktop. STEPS=file: python lines run once a window is there, with d (Desktop), w (its windows), shot(name), sleep. Pictures: /run-folder"""
import os, subprocess, sys, time, threading
sys.path.insert(0, "/suite"); sys.dont_write_bytecode = True
from desktop import Desktop
from time import sleep
d = Desktop(scale=int(os.environ.get("SCREEN_SCALE", "1")), sound=not os.environ.get("NO_SOUND")); print("renderer:", d.renderer, flush=True)
limit, words = float(sys.argv[1]), sys.argv[2:]
env = [f"{k}={v}" for k, v in (x.split("=", 1) for x in os.environ.get("GUEST_ENV", "").split())]
job = subprocess.Popen(["/srv/lab/rt/cli/bin/darling", "shell", "/usr/bin/env", *env, *words], cwd="/", stdin=subprocess.DEVNULL, stdout=open("/run-folder/said", "w"), stderr=subprocess.STDOUT)
def shot(name): d.photo(name)
begin = time.monotonic()
if os.environ.get("STEPS"):
    while time.monotonic() - begin < limit and job.poll() is None and not d.windows(): sleep(0.2)
    sleep(1); w = d.windows(); print("windows:", w, flush=True)
    try: exec(open(os.environ["STEPS"]).read())
    except Exception as e: print("STEPS failed:", repr(e))
try: code = job.wait(max(1, limit - (time.monotonic() - begin)))
except subprocess.TimeoutExpired: code = "no end"; shot("last"); print("windows at the end:", d.windows())
print("exit", code); subprocess.run(["/srv/lab/rt/cli/bin/darling", "shutdown"], capture_output=True, timeout=30); d.close()
