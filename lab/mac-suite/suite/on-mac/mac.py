"""mac.py for the lab's genuine macOS machine: where things are (the machine is the Mac)."""
import subprocess
from pathlib import Path
PREFIX, DARLING = Path("/"), Path("/nonexistent")
guest = lambda path: str(Path(path).resolve())


def processes():
    out = []
    for line in subprocess.run(["ps", "-axww", "-o", "pid=,ppid=,command="], capture_output=True, text=True, errors="replace").stdout.splitlines():
        f = line.split(None, 2)
        if len(f) == 3: out.append({"pid": int(f[0]), "parent": int(f[1]), "argv": [f[2]]})
    return out


def stop(): pass
