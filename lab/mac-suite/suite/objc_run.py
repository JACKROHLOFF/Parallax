"""See objc.sh: FOLDER has probe, drive.py and NAME.questions of one or more frameworks; the answers go to NAME.answers in the run folder, as soon as each is through. A hidden desktop is there, for classes that want a screen."""
import os, subprocess, sys, time
from pathlib import Path
import mac
from desktop import Desktop
folder = Path(sys.argv[1])
desk = Desktop(scale=1)
darling = [str(mac.DARLING / "bin/darling"), "shell"]
subprocess.run([*darling, "/usr/bin/true"], cwd="/", stdin=subprocess.DEVNULL, capture_output=True, timeout=60); time.sleep(1)
subprocess.run([sys.executable, "-B", str(folder / "drive.py"), mac.guest(folder / "probe"), str(folder), "/run-folder", *darling], env=os.environ | {"GUEST_FILE": mac.guest(folder)})
mac.stop(); desk.close()
