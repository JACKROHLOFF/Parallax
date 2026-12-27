"""See mactest.sh: run every program of a folder under Darling, with a desktop. TEST_ARGS: arguments for each; TEST_LIMIT: seconds for each; TEST_LINES: how much of a failed one's output to show (FULL=1: of every one's); SCREEN_SCALE: 1 for an ordinary screen (2); SCREEN=x11: an X server (a window of the desktop) for Darling instead of Wayland; PLAIN_FONTS=1: only Liberation and DejaVu; WATCH=NAME loads probes/NAME.dylib into each (crashes: where it crashed)."""
import lzma, os, re, shutil, subprocess, sys, threading, time
from pathlib import Path
import mac, recipe
from desktop import Desktop
os.environ.update(w.split("=", 1) for w in os.environ.get("TEST_ENV", "").split())
if os.environ.get("PLAIN_FONTS"): # what Darling's own tests were measured with: Liberation and DejaVu, not our Linux desktop's Inter, in which a 1 is narrower than a 2
    plain = Path(os.environ["HOME"]) / "fonts.conf"; os.environ["FONTCONFIG_FILE"] = str(plain)
    plain.write_text("<?xml version='1.0'?><!DOCTYPE fontconfig SYSTEM 'fonts.dtd'><fontconfig>" + "".join(f"<dir>{d.parent}</dir>" for d in {f.parent: f for n in ("LiberationSans-Regular.ttf", "DejaVuSans.ttf") for r in ("/usr/share/fonts", "/run/current-system/sw/share/X11/fonts") for f in Path(r).rglob(n)}.values())
                     + "<cachedir>/cache/plain-fonts</cachedir><include ignore_missing='yes'>/etc/fonts/conf.d</include></fontconfig>")
desk = Desktop(scale=int(os.environ.get("SCREEN_SCALE") or 2)); bad = 0
# Darling's tests of what is really on the screen ask a program outside Darling for the colour of a pixel
grab = Path(os.environ["HOME"]) / "pixelgrab.sh"
grab.write_text("#!/bin/sh\n" + "".join(f"export {k}='{os.environ[k]}'\n" for k in ("PATH", "SWAYSOCK", "XDG_RUNTIME_DIR", "WAYLAND_DISPLAY") if k in os.environ) + f'unset DYLD_LIBRARY_PATH DYLD_INSERT_LIBRARIES LD_PRELOAD\nexec {os.path.realpath(sys.executable)} -I /suite/pixelgrab.py "$@"\n'); grab.chmod(0o755)
eyes = [f"{n}=/Volumes/SystemRoot{subprocess.run(['sh', '-c', 'command -v sh'], capture_output=True, text=True).stdout.strip()} {grab}" for n in ("PIXEL_GRAB", "PLANE_GRAB")]
if os.environ.get("SCREEN") == "x11":
    server = subprocess.Popen([next(iter(sorted(Path("/nix/store").glob("*-xwayland-[0-9]*/bin/Xwayland"))), "Xwayland"), ":77", "-ac", "-geometry", "1600x1000"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); desk.jobs.append(server)
    for _ in range(100):
        if Path("/tmp/.X11-unix/X77").exists(): break
        time.sleep(0.05)
    else: sys.exit("the X server didn't start")
    os.environ["DISPLAY"] = ":77"; os.environ.pop("WAYLAND_DISPLAY", None); os.environ["XDG_SESSION_TYPE"] = "x11"
subprocess.run([str(mac.DARLING / "bin/darling"), "shell", "/usr/bin/true"], cwd="/", stdin=subprocess.DEVNULL, capture_output=True, timeout=60); time.sleep(float(os.environ.get("SETTLE", "2")))
# WATCH=NAME,NAME: libraries that ride along (insert_build.sh); TOUCHED=TAG: which Objective-C methods each test uses, into the lab's cache/touched/TAG/TEST.xz (touched.c)
riders, tag = [w for w in os.environ.get("WATCH", "").split(",") if w], os.environ.get("TOUCHED")
if tag: riders.append("touched"); touched = mac.PREFIX / "private/var/tmp/touched"; touched.mkdir(parents=True, exist_ok=True); eyes.append("TOUCHED=/private/var/tmp/touched")
for w in riders: shutil.copy(f"/probes/{w}.dylib", mac.PREFIX / "private/var/tmp")
if riders: eyes.append("DYLD_INSERT_LIBRARIES=" + ":".join(f"/private/var/tmp/{w}.dylib" for w in riders))

def keep_touched(name):
    """What the processes of one test used, each method once"""
    used = set()
    for f in touched.iterdir(): used |= set(f.read_bytes().rstrip(b"\0").split(b"\n")); f.unlink()
    to = Path(f"/cache/touched/{tag}/{name}.xz"); to.parent.mkdir(parents=True, exist_ok=True); to.write_bytes(lzma.compress(b"\n".join(sorted(u for u in used if u[:1] in b"+-" and u)), preset=1))

def pointer_over_window(done):
    """Under Wayland a program may only place the pointer while it is over one of its windows; on a desk it always is somewhere. Puts it on the first window that comes."""
    while not done.wait(0.1):
        if w := desk.windows():
            x, y, width, height = w[0]["area"]; desk.do(f"move {x + width // 2 + 1} {y + height // 2 + 1}"); return

for p in sorted(Path(sys.argv[1]).iterdir()):
    if p.suffix == ".env": continue
    begin = time.monotonic(); own = p.with_name(p.name + ".env"); own = own.read_text().split() if own.is_file() else []  # NAME.env: settings (A=B) for this one alone, see alltests.py trial
    # "cocotron--NAME-ARCH" from alltests.py, "NAME-ARCH" from mactest.sh. TEST_ARGS goes before what alltests-args.txt says.
    part, _, stem = p.name.rpartition("-")[0].rpartition("--"); stem = re.sub(r"-\d+\.\d+$", "", stem)
    part = part or next((x for x in ("cocotron", "foundation", "corefoundation") if any(Path(f"/darling-src/src/external/{x}/tests/{stem}{e}").exists() for e in (".m", ".c"))), "")
    scratch = Path(os.environ["HOME"]) / "scratch" / p.name; scratch.mkdir(parents=True, exist_ok=True)
    source = next((f for e in (".m", ".c") for f in (Path(f"/darling-src/src/external/{part}/tests/{stem}{e}"), Path(f"/darling-src/tests/src/{stem}{e}")) if f.is_file()), None)
    lines_of = [os.environ["TEST_ARGS"].split()] if os.environ.get("TEST_ARGS") else recipe.arguments(stem, mac.guest(f"/darling-src/src/external/{part}/tests"), mac.guest(scratch), source)
    if lines_of is None: print("SKIP", p.name, "(needs, 0.0 s) see alltests-args.txt", flush=True); continue
    done = threading.Event()
    if desk.input and source and "CGWarpMouse" in source.read_text(errors="replace"): threading.Thread(target=pointer_over_window, args=(done,), daemon=True).start()
    said = Path(os.environ["HOME"]) / (p.name + ".said")
    with open(said, "w") as out:
        for words in lines_of:
            try: code = subprocess.run([str(mac.DARLING / "bin/darling"), "shell", "/usr/bin/env", *eyes, *own, mac.guest(p), *words], cwd="/", timeout=float(os.environ.get("TEST_LIMIT") or 25), stdin=subprocess.DEVNULL, stdout=out, stderr=out).returncode
            except subprocess.TimeoutExpired: code = "no end"
            if code != 0: break
    if tag: keep_touched(p.name)
    done.set(); said = said.read_text(errors="replace").strip()
    # A test that only says SKIP proved nothing; 77 is the other way of saying so
    lines = said.splitlines(); skipped = code == 77 or code == 0 and bool(lines) and all(l.startswith("SKIP") for l in lines if l.strip())
    bad += code != 0 and not skipped; print("SKIP" if skipped else "ok  " if code == 0 else "FAIL", p.name, f"({code}, {time.monotonic() - begin:.1f} s)", "\n     ".join(lines[-1:] if code == 0 and not os.environ.get("FULL") else lines[-int(os.environ.get("TEST_LINES") or (12 if not os.environ.get("FULL") else 10**6)):]), flush=True)
mac.stop(); desk.close(); sys.exit(bool(bad))
