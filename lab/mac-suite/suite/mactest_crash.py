"""mactest_crash.py FOLDER: see mactest_crash.sh. Starts a desktop first, so that a test with windows gets as far as it does elsewhere."""
import subprocess, sys
from pathlib import Path
import mac
from desktop import OUT, Desktop
desk = Desktop(); mac.setup()
program = sorted(Path(sys.argv[1]).iterdir())[0]
job = desk.start(["bash", "/suite/crash.sh", str(mac.guest(program))], "crash.log", cwd="/", stdin=subprocess.DEVNULL)
try: job.wait(60)
except subprocess.TimeoutExpired: pass
print((OUT / "crash.log").read_text(errors="replace")[-9000:]); mac.stop(); desk.close()
