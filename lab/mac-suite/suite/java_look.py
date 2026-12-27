"""java_look.py WORD...: a Java for the Mac (apps/java/jdk21, Temurin) in Darling, called with these words; photographs the desktop after LOOK_SECONDS if it is still there. @ in a word stands for the probes folder."""
import os, subprocess, sys, time
import mac
from desktop import OUT, Desktop
wait = float(os.environ.get("LOOK_SECONDS", "15")); desk = None if os.environ.get("NO_DESKTOP") else Desktop()
java = mac.guest("/apps/java/jdk21/Contents/Home/bin/" + os.environ.get("JAVA_TOOL", "java"))
command = [str(mac.DARLING / "bin/darling"), "shell", *(["/usr/bin/env", *os.environ["LOOK_ENV"].split()] if os.environ.get("LOOK_ENV") else []), java, *([] if os.environ.get("JAVA_TOOL") else ["-XX:ErrorFile=" + mac.guest(OUT / "hs.log")]), *[a.replace("@", mac.guest("/probes")) for a in sys.argv[1:]]]
if os.environ.get("DEBUG"): command = ["env", "LAST=1", "bash", "/suite/crash.sh", *command[2:]]
subprocess.run([str(mac.DARLING / "bin/darling"), "shell", "/usr/bin/true"], cwd="/", stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
begin = time.monotonic()
if desk: job = desk.start(command, "java.log", cwd="/", stdin=subprocess.DEVNULL)
else: job = subprocess.Popen(command, cwd="/", stdin=subprocess.DEVNULL, stdout=open(OUT / "java.log", "w"), stderr=subprocess.STDOUT)
while time.monotonic() - begin < wait and job.poll() is None: time.sleep(.1)
print(f"after {time.monotonic() - begin:.1f} s: {'running' if job.poll() is None else job.returncode}", flush=True)
if desk and job.poll() is None: print([(w["title"], [round(v) for v in w["area"]]) for w in desk.windows()]); desk.photo("java")
lines = (OUT / "java.log").read_text(errors="replace").splitlines(); print(*[l[:400] for l in lines[:int(os.environ.get("LINES", "40"))]], sep="\n", flush=True)
crash = OUT / "hs.log"
if crash.exists(): print("\n".join(l[:220] for l in crash.read_text(errors="replace").splitlines()[4:110]))
mac.stop()
if desk: desk.close()
