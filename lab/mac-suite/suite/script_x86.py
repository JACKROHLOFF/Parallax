"""script_x86.py: what does the Intel JavaScript program do while it hangs? A diagnosis, about 40 seconds."""
import collections, os, subprocess, time
from pathlib import Path
import mac
from desktop import OUT
mac.setup(); D = str(mac.DARLING / "bin/darling")
def go(name, seconds, **env):
    log = OUT / f"{name}.log"
    job = subprocess.Popen([D, "shell", "/usr/bin/env", *[f"{k}={v}" for k, v in env.items()], mac.guest("/probes/script-x86_64")], stdout=log.open("w"), stderr=subprocess.STDOUT, cwd="/")
    t = time.monotonic()
    while job.poll() is None and time.monotonic() - t < seconds: time.sleep(.2)
    print(f"== {name}: {'HANG' if job.poll() is None else 'exit ' + str(job.returncode)} after {time.monotonic() - t:.1f} s; said: {log.read_text()[-300:]!r}", flush=True)
    if job.poll() is None:
        p = next((p for p in mac.processes() if any(a.endswith("script-x86_64") for a in p["argv"][:3]) and "mldr" in p["exe"]), None)
        if p:
            tasks = lambda: {t.name: (t / "stat").read_text().rsplit(")", 1)[1].split() for t in Path(f"/proc/{p['pid']}/task").iterdir()}
            a = tasks(); time.sleep(1); b = tasks()
            for k, v in b.items():
                sc = Path(f"/proc/{p['pid']}/task/{k}/syscall").read_text().split()
                if v[0] != "S" or k == min(b) or sc[2] != "0x89": print("  thread", k, "state", v[0], "cpu in 1 s", int(v[11]) + int(v[12]) - int(a.get(k, v)[11]) - int(a.get(k, v)[12]), "faults", int(v[7]) - int(a.get(k, v)[7]), "call", sc[:4], "pc", sc[-1])
            os.kill(p["pid"], 9)
        job.kill()
go("concurrent GC off", 9, JSC_useConcurrentGC="0")
go("one marker", 9, JSC_numberOfGCMarkers="1")
go("concurrent JIT off", 9, JSC_useConcurrentJIT="0")
go("GC off and one marker", 9, JSC_useConcurrentGC="0", JSC_numberOfGCMarkers="1")
go("no GC at all", 9, JSC_useGC="0")
mac.stop()
