"""steam_plain.py: Steam from an already updated copy, no debugger: how long its main program lives, how it ends, and what is on the screen. About 55 seconds."""
import os, subprocess, time
from pathlib import Path
import mac
from desktop import OUT, Desktop
desk = Desktop(); mac.setup(); D = os.environ["MACLAB_DARLING"] + "/bin/darling"
subprocess.run([D, "shell", "/usr/bin/true"], cwd="/", stderr=subprocess.DEVNULL)
box = Path(os.environ["DPREFIX"]); home = next(p for p in (box / "Users").iterdir() if p.name != "Shared")
S = home / "Library/Application Support/Steam"; S.parent.chmod(0o755); (box / "Applications").chmod(0o755)
subprocess.run(["cp", "-r", "--reflink=auto", "/apps/steam-seed/support", str(S)], check=True); subprocess.run(["cp", "-r", "/apps/steam-seed/Steam.app", str(box / "Applications")], check=True)
for f in (S / "logs").glob("*"): f.unlink()
said = OUT / "steam.log"
program = os.environ.get("STEAM_START", "/Applications/Steam.app/Contents/MacOS/steam_osx")
watch = os.environ.get("WATCH"); keys = os.environ.get("STEAM_KEYS", "")  # WATCH as in drive.py; STEAM_KEYS="12 key cmd+q; 15 key a": a step of lab-input after so many seconds
if watch: (box / "private/var/tmp" / f"{watch}.dylib").write_bytes(Path(f"/probes/{watch}.dylib").read_bytes())
todo = [(float(k.split()[0]), k.split(None, 1)[1]) for k in keys.split(";") if k.strip()]
program = ["/usr/bin/env", f"DYLD_INSERT_LIBRARIES=/private/var/tmp/{watch}.dylib", program] if watch else [program]
start = time.monotonic(); job = subprocess.Popen([D, "shell", *program], stdout=said.open("w"), stderr=subprocess.STDOUT, cwd="/")
last, shots = None, 0
while (now := time.monotonic() - start) < float(os.environ.get("STEAM_SECONDS", "14")):
    alive = sorted({(p["pid"], p["argv"][0].split("/")[-1]) for p in mac.processes() if "mldr" in p["exe"] and p["argv"] and "team" in p["argv"][0]})
    names = [f"{n}:{i}" for i, n in alive if n in ("steam_osx", "ipcserver")] + [f"helpers {sum('Helper' in n for _, n in alive)}"]
    look = (names, [(w["title"], w["area"][2:]) for w in desk.windows()], job.poll())
    if look != last:
        print(f"{now:5.1f} s", *look, flush=True); last = look
        if shots < 8: desk.photo(f"steam-{shots}"); shots += 1
    while todo and now > todo[0][0]: print(f"{now:5.1f} s", todo[0][1], flush=True); desk.do(todo.pop(0)[1])
    time.sleep(.25)
desk.photo("steam-end")
dumps = [f for r in (box / "private/tmp", box / "tmp", S) if r.exists() for f in r.rglob("*") if f.suffix in (".dmp", ".mdmp") and f.is_file()]
(OUT / "dumps").mkdir()
for i, f in enumerate(dict.fromkeys(f.resolve() for f in dumps)): (OUT / f"dumps/{i}.dmp").write_bytes(f.read_bytes())
subprocess.run(["python3", "-B", "/suite/minidump.py", *map(str, sorted((OUT / "dumps").iterdir()))])
mac.stop(); desk.close()
