"""See vlc_stacks.sh."""
import shutil, subprocess, time
import mac
from desktop import OUT, Case, Desktop
desk = Desktop(); case = Case("vlc-stacks", desk)
film = OUT / "home/日本.mp4"; shutil.copy("/fixtures/film.mp4", film)
rec = mac.put("vlc", case)
desk.start([str(mac.DARLING / "bin/darling"), "shell", rec["guest main"], "-vv", "--no-color", mac.guest(film)], "vlc.log", cwd="/")
end = time.monotonic() + 9
while time.monotonic() < end:  # its first-run question
    for w in desk.windows():
        if w["area"][2] < 700:
            x, y, ww, h = w["area"]; desk.do(f"move {int(x + ww * .38)} {int(y + h * .82)}", "sleep 200", "click")
    time.sleep(2)
time.sleep(4); desk.photo("vlc")
p = [p for p in mac.processes() if any("VLC.app" in a for a in p["argv"][:3]) and "mldr" in p["exe"]]
print([(q["pid"], q["argv"]) for q in p])
print(subprocess.run(["gdb", "-q", "-batch", "-p", str(p[0]["pid"]), "-x", "/suite/stacks.gdb.py"], capture_output=True, text=True, timeout=120).stdout)
mac.stop(); desk.close()
