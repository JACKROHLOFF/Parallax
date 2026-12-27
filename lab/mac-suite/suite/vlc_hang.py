"""See vlc_hang.sh."""
import os, shutil, signal, subprocess, sys, time
import checks as c, mac
from desktop import OUT, Case, Desktop
app, starts, load = (sys.argv[1:] + ["vlc", "20", "0"][len(sys.argv) - 1:])[:3]
desk = Desktop(); case = Case("vlc-hang", desk); film = OUT / "home/film.mp4"; shutil.copy("/fixtures/film.mp4", film)
rec = mac.put(app, case); good = 0; limit = time.monotonic() + float(os.environ.get("HANG_SECONDS", "85"))
busy = [subprocess.Popen(["python3", "-c", "while True: pass"]) for _ in range(int(load))]
def ours(): return [p for p in mac.processes() if any("VLC.app" in a for a in p["argv"][:3]) and "mldr" in p["exe"]]
def shown():
    for w in desk.windows():
        if w["area"][2] < 700:
            x, y, ww, h = w["area"]; desk.do(f"move {int(x + ww * .38)} {int(y + h * .82)}", "sleep 200", "click"); time.sleep(.5); return False
        if w["area"][0] + w["area"][2] > 1728 or w["area"][1] + w["area"][3] > 1117: desk.msg(f'[con_id={w["id"]}]', "move", "position", "0", "0"); time.sleep(.3); return False
        try: return c.read(desk.picture(w["area"])[0])["number"] >= 0
        except c.Wrong: return False
    return False
for i in range(int(starts)):
    if time.monotonic() > limit: break
    begin = time.monotonic(); desk.start([str(mac.DARLING / "bin/darling"), "shell", rec["guest main"], "-vv", "--no-color", mac.guest(film)], f"start-{i}.log", cwd="/")
    while not (ok := shown()) and time.monotonic() - begin < (14 if i == 0 else 7): time.sleep(.2)
    contexts = [sum(open(f"/proc/{p['pid']}/task/{t}/comm").read().strip().endswith("gdrv0") for t in os.listdir(f"/proc/{p['pid']}/task")) for p in ours()]
    print(f"start {i}: {'film after %.1f s' % (time.monotonic() - begin) if ok else 'STUCK'}; graphics contexts {contexts}", flush=True)
    if not ok:
        desk.photo(f"stuck-{i}")
        for p in ours() * 3:  # three looks: does it stand still?
            time.sleep(1); print(p["pid"], p["argv"][:2]); print(subprocess.run(["gdb", "-q", "-batch", "-p", str(p["pid"]), "-x", "/suite/stacks.gdb.py"], capture_output=True, text=True, timeout=60).stdout, flush=True)
        break
    said = [l for l in (OUT / f"start-{i}.log").read_text(errors="replace").splitlines() if "Decoder wait done" in l or "invalid context" in l]; print("   ", *[l.split("debug: ")[-1] for l in said], flush=True)
    for p in ours(): os.kill(p["pid"], signal.SIGKILL)
    end = time.monotonic() + 5
    while (ours() or desk.windows()) and time.monotonic() < end: time.sleep(.1)
for b in busy: b.kill()
mac.stop(); desk.close()
