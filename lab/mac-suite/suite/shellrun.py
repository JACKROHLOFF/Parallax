"""shellrun.py COMMAND...: run commands in Darling's shell, each within 20 s, and show what they say. A diagnosis."""
import subprocess, sys, time
import mac
subprocess.run([str(mac.DARLING / "bin/darling"), "shell", "/usr/bin/true"], cwd="/", stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
for c in sys.argv[1:]:
    try: r = mac.shell("/bin/sh", "-c", c, timeout=20, stdin=subprocess.DEVNULL); print("$", c, "->", r.returncode); print((r.stdout + r.stderr)[-3000:], flush=True)
    except subprocess.TimeoutExpired as e: print("$", c, "-> no end", e.stdout, flush=True)
mac.stop()
