"""where.py APP [SECONDS]: open an app from apps/new and, when it has had that long, show what each of its threads waits for. A diagnosis."""
import os, subprocess, sys, time
from pathlib import Path
import mac
from desktop import OUT, Desktop
name, seconds = (sys.argv[1:] + ["8"])[:2]; desk = Desktop(); macapp = mac.setup()
subprocess.run([str(mac.DARLING / "bin/darling"), "shell", "/usr/bin/true"], cwd="/", stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
source = sorted(p for p in Path("/apps/new", name, "app").glob("**/*.app") if p.is_dir() and not any(q.suffix == ".app" for q in p.parents))[0]
target = mac.PREFIX / "Applications" / source.name; subprocess.run(["cp", "-r", "--reflink=auto", str(source), str(target)], check=True); subprocess.run(["chmod", "-R", "u+w", str(target)])
main = f"/Applications/{source.name}/Contents/MacOS/{macapp._plist(target).get('CFBundleExecutable') or source.stem}"
job = desk.start([str(mac.DARLING / "bin/darling"), "shell", main, *sys.argv[3:]], "app.log", cwd="/", stdin=subprocess.DEVNULL); time.sleep(float(seconds)); print("shell", job.poll(), "windows", [w["title"] for w in desk.windows()])
for p in mac.processes():
    print(p["pid"], p["argv"][:3])
    if any(w in a for a in p["argv"][:3] for w in [source.name, *os.environ.get("WHERE_ALSO", "").split()]) and "mldr" in p["exe"]:
        print(subprocess.run(["gdb", "-q", "-batch", "-p", str(p["pid"]), "-x", "/suite/stacks.gdb.py"], capture_output=True, text=True, timeout=60).stdout, flush=True)
print((OUT / "app.log").read_text(errors="replace")[-3000:]); mac.stop(); desk.close()
