"""appcrash.py APP (APP_ENV="A=1 B=2" for its environment): open an app from apps/new on a desktop with a debugger on it, and show where it dies when it starts."""
import subprocess, sys, time
from pathlib import Path
import mac
from desktop import OUT, Desktop
desk = Desktop(); macapp = mac.setup(); subprocess.run([str(mac.DARLING / "bin/darling"), "shell", "/usr/bin/true"], cwd="/", stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
source = sorted(p for p in Path("/apps/new", sys.argv[1], "app").glob("**/*.app") if p.is_dir() and not any(q.suffix == ".app" for q in p.parents))[0]
target = mac.PREFIX / "Applications" / source.name; subprocess.run(["cp", "-r", "--reflink=auto", str(source), str(target)], check=True); subprocess.run(["chmod", "-R", "u+w", str(target)])
job = desk.start([*(["/usr/bin/env", *__import__("os").environ["APP_ENV"].split()] if __import__("os").environ.get("APP_ENV") else []), "bash", "/suite/crash.sh", f"/Applications/{source.name}/Contents/MacOS/{macapp._plist(target).get('CFBundleExecutable') or source.stem}"], "crash.log", cwd="/", stdin=subprocess.DEVNULL)
try: job.wait(50)
except subprocess.TimeoutExpired: pass
print((OUT / "crash.log").read_text(errors="replace")[-9000:]); mac.stop(); desk.close()
