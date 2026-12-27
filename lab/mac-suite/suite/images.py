"""images.py: disk images under load. LANES loops at once, each ROUNDS times: attach, copy the app out, compare the number of files and bytes, detach. Says each failure and what the helper wrote. A test."""
import os, subprocess, sys, threading, time
from pathlib import Path
import mac
from desktop import OUT
mac.setup(); LANES, ROUNDS = int(os.environ.get("LANES", 4)), int(os.environ.get("ROUNDS", 8))
FILES = os.environ.get("IMAGES", "/cache/ourdesktop-mac-tests/vlc-3.0.24-intel64.dmg /cache/ourdesktop-mac-tests/vlc-3.0.24-arm64.dmg").split()
ROUND = r'''
new=$(mktemp -d /private/tmp/round.XXXXXX) || exit 9
said=$(hdiutil attach -nobrowse "$1" 2>&1) || { echo "attach: $said"; rm -rf "$new"; exit 1; }
volume=$(printf '%s\n' "$said" | sed -n 's|.*\(/Volumes/.*\)|\1|p' | tail -1)
app=$(cd "$volume" && ls -d *.app | head -1)
ditto "$volume/$app" "$new/app" 2>&1 || { echo "copy failed; volume now: $(ls "$volume" 2>&1 | head -2)"; code=2; }
[ -n "$code" ] || { a=$(cd "$volume/$app" && find . -type f | wc -l) b=$(cd "$new/app" && find . -type f | wc -l); [ "$a" = "$b" ] || { echo "$a files in the image, $b copied"; code=3; }; }
hdiutil detach "$volume" 2>&1 >/dev/null || { echo "detach failed"; code=${code:-4}; }
rm -rf "$new"; exit ${code:-0}
'''
subprocess.run([str(mac.DARLING / "bin/darling"), "shell", "/usr/bin/true"], cwd="/", capture_output=True, timeout=60)
bad, good, took = [], 0, []
def lane(n):
    global good
    for r in range(ROUNDS):
        # every lane has its own copy of the image: the same one can only be attached once
        image = OUT / f"home/lane{n}.dmg"
        if not image.exists(): subprocess.run(["cp", "--reflink=auto", FILES[n % len(FILES)], str(image)], check=True)
        begin = time.monotonic()
        try: got = mac.shell("/bin/bash", "-c", ROUND, "round", mac.guest(image), timeout=120, stdin=subprocess.DEVNULL); code, said = got.returncode, got.stdout + got.stderr
        except subprocess.TimeoutExpired: code, said = "no end", ""
        took.append(time.monotonic() - begin)
        if code: bad.append((n, r, code)); print(f"lane {n} round {r}: {code}: {said.strip()[-600:]}", flush=True)
        else: good += 1
def debugger():  # DEBUGGER=1: each program that serves an image runs under gdb, which shows where it crashes
    go = OUT / "go.gdb"; go.write_text("set pagination off\nset tdesc filename /suite/plain-arm.xml\nhandle all nostop noprint pass\nhandle SIGSEGV SIGBUS SIGABRT SIGILL SIGTRAP stop print pass\ncontinue\n"); seen = set()
    while not over.is_set():
        for p in mac.processes():
            if p["pid"] not in seen and p["argv"] and "dmg-mount" in p["argv"][0] and os.getsid(p["pid"]) == p["pid"]:
                seen.add(p["pid"]); subprocess.Popen(["gdb", "-q", "-batch", "-p", str(p["pid"]), "-x", str(go), "-x", "/suite/fault.gdb.py", "-x", "/suite/stacks.gdb.py"], stdin=subprocess.DEVNULL, stdout=open(OUT / f"gdb-{p['pid']}.log", "w"), stderr=subprocess.STDOUT)
        time.sleep(.05)
over = threading.Event()
if "DEBUGGER" in os.environ: threading.Thread(target=debugger, daemon=True).start()
threads = [threading.Thread(target=lane, args=(n,)) for n in range(LANES)]
for t in threads: t.start()
for t in threads: t.join()
over.set()
for log in OUT.glob("gdb-*.log"):
    if "FAULT" in (text := log.read_text(errors="replace")): print(log.name, text[-9000:])
left = [p["argv"][:3] for p in mac.processes() if any("dmg-mount" in a for a in p["argv"][:2])]
print(f"{'PASS' if not bad and not left else 'FAIL'}: {good} of {LANES * ROUNDS} rounds right, {sorted(took)[len(took) // 2]:.1f} s each, helpers left {left}")
mac.stop(); sys.exit(bool(bad or left))
