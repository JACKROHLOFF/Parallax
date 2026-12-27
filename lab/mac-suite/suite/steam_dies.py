import os, subprocess, time
from pathlib import Path
import mac
from desktop import OUT, Desktop
desk = Desktop(); mac.setup(); D = os.environ["MACLAB_DARLING"] + "/bin/darling"
subprocess.run([D, "shell", "/usr/bin/true"], cwd="/", stderr=subprocess.DEVNULL)
box = Path(os.environ["DPREFIX"]); home = next(p for p in (box / "Users").iterdir() if p.name != "Shared")
S = home / "Library/Application Support/Steam"; S.parent.mkdir(parents=True, exist_ok=True); S.parent.chmod(0o755); (box / "Applications").chmod(0o755)
t = time.monotonic(); subprocess.run(["cp", "-r", "--reflink=auto", "/apps/steam-seed/support", str(S)], check=True); subprocess.run(["cp", "-r", "/apps/steam-seed/Steam.app", str(box / "Applications")], check=True)
print(f"copied in {time.monotonic() - t:.0f} s", flush=True)
for f in (S / "logs").glob("*"): f.unlink()
guest = "/" + str((S / "Steam.AppBundle/Steam/Contents/MacOS/steam_osx").relative_to(box))
job = subprocess.Popen([D, "shell", guest], stdout=(OUT / "steam.log").open("w"), stderr=subprocess.STDOUT, cwd="/")
pid = None; end = time.monotonic() + 20
while time.monotonic() < end and not pid:
    pid = next((p["pid"] for p in mac.processes() if "mldr" in p["exe"] and p["argv"] and p["argv"][0].endswith("steam_osx")), None); time.sleep(.02)
print("steam_osx is", pid, flush=True)
if pid:
    (OUT / "go.gdb").write_text("set pagination off\nhandle all nostop noprint pass\nhandle SIGSEGV SIGBUS SIGILL SIGTRAP SIGABRT SIGFPE SIGKILL SIGSYS stop print pass\ncatch syscall exit_group\ncontinue\n")
    try: out = subprocess.run(["gdb", "-q", "-batch", "-p", str(pid), "-x", str(OUT / "go.gdb"), "-x", "/suite/stacks.gdb.py"], capture_output=True, text=True, timeout=45).stdout
    except subprocess.TimeoutExpired as e: out = (e.stdout or b"").decode() + "\nstill running after 45 s"
    (OUT / "gdb.log").write_text(out)
    lines = [l for l in out.splitlines() if not l.startswith(("[New", "[Thread", "[LWP"))]
    print("\n".join(lines[:70]))
print("job", job.poll()); print("--- said"); print((OUT / "steam.log").read_text()[-1800:])
desk.photo("steam"); mac.stop(); desk.close()
