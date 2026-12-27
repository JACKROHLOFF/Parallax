"""Stand-in for the desktop lab: the real mactest_run.py with a Darling that has no windows"""
import os, subprocess
from pathlib import Path
DARLING = Path("/srv/lab/rt/cli"); PREFIX = Path(os.environ["DPREFIX"])
def guest(path): return "/Volumes/SystemRoot" + str(Path(path).resolve())
def stop(): subprocess.run([str(DARLING / "bin/darling"), "shutdown"], capture_output=True, timeout=30)
