"""Watching darlingserver's memory: shared by server_memory.py and channel_ends.py."""
import json, os, re, shutil, signal, subprocess
from pathlib import Path
D, OUT, SWOLLEN = os.environ["MACLAB_DARLING"] + "/bin/darling", Path("/run-folder"), int(os.environ.get("SWOLLEN_MB") or "400")
FILE = os.path.realpath(os.environ.get("REAL_DARLING", os.environ["MACLAB_DARLING"]) + "/opt/bin/darlingserver")  # for gdb: it can't read it by the name the server has
if (front := open(FILE, "rb").read(400)).startswith(b"#!"): FILE = re.search(r"exec (\S+)", front.decode())[1]  # the front that spy.sh makes
def read(path):
    try: return open(path).read()
    except OSError: return ""
def server(home):
    pid = read(home / ".init.pid").strip()
    return int(pid) if pid.isdigit() and read(f"/proc/{pid}/comm").startswith("darlingserver") else None
def size(pid):
    s = read(f"/proc/{pid}/status"); return sum(int(x) for x in re.findall(r"Vm(?:RSS|Swap):\s+(\d+)", s)) / 1024
def below(pid):  # every process under pid
    found, todo = [], [pid]
    while todo:
        p = todo.pop()
        for t in Path(f"/proc/{p}/task").glob("*") if os.path.isdir(f"/proc/{p}/task") else []: new = [int(c) for c in read(t / "children").split()]; found += new; todo += new
    return found
def parts(pid):
    f = dict(re.findall(r"(\w+):\s+(\d+)", read(f"/proc/{pid}/smaps_rollup"))); m = read(f"/proc/{pid}/maps")
    return {"rss MB": int(f.get("Rss", 0)) >> 10, "anonymous MB": int(f.get("Anonymous", 0)) >> 10, "heap MB": sum(int(b, 16) - int(a, 16) for a, b in re.findall(r"^(\w+)-(\w+) .*\[heap\]$", m, re.M)) >> 20,
            "maps": m.count("\n"), "threads": len(os.listdir(f"/proc/{pid}/task")), "open files": len(os.listdir(f"/proc/{pid}/fd"))}
def look(pid, say):
    os.kill(pid, signal.SIGSTOP); print("SWOLLEN", say, json.dumps(parts(pid)), flush=True); (OUT / "swollen-smaps.txt").write_text(read(f"/proc/{pid}/smaps"))
    (OUT / "swollen-left.txt").write_text("\n".join(f"{p} {read(f'/proc/{p}/comm').strip()} {read(f'/proc/{p}/stat').rsplit(')', 1)[-1][:12]}" for p in below(pid)))
    if (OUT / "spy.log").exists(): return  # it has said who asked for the memory
    if not shutil.which("gdb"): return
    got = subprocess.run(["gdb", "-q", "-batch", FILE, "-p", str(pid), "-ex", "set height 0", "-ex", "set print frame-arguments scalars", "-ex", "thread apply all bt 60", "-ex", "info registers"], capture_output=True, text=True, timeout=30)
    (OUT / "swollen-stacks.txt").write_text(got.stdout + got.stderr); print(got.stdout[-16000:], flush=True)
