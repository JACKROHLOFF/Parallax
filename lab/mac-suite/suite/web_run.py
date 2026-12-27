"""See webtests/webtests.py: run its program over a list of tests, again from the next test when it ends too early."""
import os, subprocess, sys, threading, time
from pathlib import Path
import mac
from desktop import Desktop

work, name = Path("/apps/webtests/work"), sys.argv[1]
desk = Desktop(scale=int(os.environ.get("SCREEN_SCALE") or 2))
subprocess.run([str(mac.DARLING / "bin/darling"), "shell", "/usr/bin/true"], cwd="/", stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
time.sleep(2)
run = Path("/run-folder")
out = run / "pictures"
out.mkdir(exist_ok=True)


def photographer():
    """Writes the pixels of the test program's window, from outside of it, each time that it asks: out/wanted names the file, which begins with width and height."""
    wanted, place = out / "wanted", None
    while True:
        time.sleep(0.01)
        try:
            name = wanted.read_text().strip()
            wanted.unlink()
        except OSError:
            continue
        try:
            before = None
            for _ in range(12):  # until it has come to rest
                if place is None:
                    x, y, w, h = next(w["area"] for w in desk.windows() if w["title"] == "web tests")
                    place = (x + (w - 800) // 2, y + h - 600, 800, 600)  # below the title bar
                ppm = subprocess.run(["grim", "-t", "ppm", "-s", str(desk.scale), "-g", "%d,%d %dx%d" % place, "-"], capture_output=True, timeout=20).stdout
                if ppm == before:
                    break
                before = ppm
                time.sleep(0.04)
            head = ppm.split(b"\n", 3)
            size = [int(n) for n in head[1].split()]
            pixels = bytes(size[0].to_bytes(4, "little") + size[1].to_bytes(4, "little")) + head[3]
        except (StopIteration, IndexError, ValueError, subprocess.SubprocessError):
            place, pixels = None, b""
        (out / (name + ".part")).write_bytes(pixels)
        (out / (name + ".part")).chmod(0o666)
        (out / (name + ".part")).rename(out / name)


threading.Thread(target=photographer, daemon=True).start()
left = [line for line in (work / name).read_text().splitlines() if line]
said = open(run / "said.txt", "ab")
for again in range(60):
    if not left:
        break
    todo = run / "home" / "todo.txt"
    todo.write_text("\n".join(left) + "\n")
    before = said.tell()
    for old in (*out.glob("wanted"), *out.glob("photo*")):
        old.unlink()
    program = subprocess.Popen([str(mac.DARLING / "bin/darling"), "shell", mac.guest(work / "webrunner"), mac.guest("/apps/webtests/webkit/LayoutTests"), mac.guest(todo), mac.guest(out)],
                               cwd="/", stdin=subprocess.DEVNULL, stdout=said, stderr=open(run / "errors.txt", "ab"))
    size, since = -1, time.monotonic()
    while program.poll() is None:
        time.sleep(1)
        now = (run / "said.txt").stat().st_size
        if now != size:
            size, since = now, time.monotonic()
        elif time.monotonic() - since > 40:  # each test ends after 12 s at most, so the program itself is stuck
            subprocess.run([str(mac.DARLING / "bin/darling"), "shell", "/usr/bin/killall", "-9", "webrunner"], cwd="/", stdin=subprocess.DEVNULL, capture_output=True, timeout=20)
            program.kill()
            break
    program.wait()
    said.seek(0, 2)
    new = (run / "said.txt").read_bytes()[before:].decode(errors="replace").splitlines()
    if "ALL DONE" in new:
        break
    begun = [line[5:] for line in new if line.startswith("TEST ")]
    ended = sum(line.startswith(("END ", "LOST ")) for line in new)
    if len(begun) > ended:
        said.write(b"LOST the program ended\n")
        said.flush()
    left = left[max(len(begun), 1):]
mac.stop()
desk.close()
