"""vlc_route.py vlc|vlc-intel: which of two differences matters? Store-style open or direct start, plain or accented file name. A diagnosis."""
import shutil, subprocess, sys, time
import checks as c, mac
from desktop import OUT, Case, Desktop, save
app = sys.argv[1]
desk = Desktop(); case = Case(app + "-route", desk)
names = {"plain": OUT / "home/film.mp4", "accented": OUT / "home/Film é 日本 test.mp4"}
if len(sys.argv) > 2:  # only the direct route, and one kind of character at a time
    names = {"a space": OUT / "home/two words.mp4", "Japanese": OUT / "home/日本.mp4", "\u00e9 as one character (usual on Linux)": OUT / "home/caf\u00e9.mp4",
             "e + accent as two (usual on a Mac)": OUT / "home/cafe\u0301-2.mp4"}
    if sys.argv[2] in names:
        names = {sys.argv[2]: names[sys.argv[2]]}
for f in names.values():
    shutil.copy("/fixtures/film.mp4", f)
rec = mac.put(app, case)
from maclab_store import macapp


def attempt(route, film):
    if route == "open":
        subprocess.run(macapp.launch_command(rec, [str(film)]), capture_output=True, timeout=60)
    else:
        desk.start([str(mac.DARLING / "bin/darling"), "shell", rec["guest main"], mac.guest(film)], f"{route}.log", cwd="/")
    begin, shown, why = time.monotonic(), None, "no window"
    try:
        while time.monotonic() - begin < 9 and shown is None:
            for w in desk.windows():
                x, y, ww, h = w["area"]
                if ww < 700:
                    desk.do(f"move {int(x + ww * .38)} {int(y + h * .82)}", "sleep 200", "click")
                    time.sleep(1)
                else:
                    try:
                        shown = c.read(desk.picture(w["area"])[0])["number"]
                    except c.Wrong as e:
                        why = str(e)
                        save(desk.picture(w["area"])[0], "unreadable")
            time.sleep(0.5)
        loud = float(abs(desk.record(1)[0]).max())
    finally:
        for p in mac.processes():  # this run's own VLC only
            if any(rec["guest main"] in a for a in p["argv"][:3]):
                subprocess.run(["kill", "-9", str(p["pid"])], capture_output=True)
        time.sleep(1.5)
    if shown is None:
        raise c.Wrong(f"{why}, loudness {loud:.3f}")
    return {"frame": shown, "loudness": round(loud, 3), "after": round(time.monotonic() - begin, 1)}


for route in ("direct",) if len(sys.argv) > 2 else ("open", "direct"):
    for name, film in names.items():
        case.step(f"{route}, {name} name", lambda: attempt(route, film))
mac.stop(); desk.close()
