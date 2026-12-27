"""vlc_log.py vlc|vlc-intel [option...]: start VLC directly with its own log, to see how far it gets. A diagnosis, not a test."""
import collections, shutil, sys, time
from pathlib import Path
import checks as c, mac
from desktop import OUT, Case, Desktop
app, *more = sys.argv[1:]
desk = Desktop(); case = Case(app + "-log", desk)
film = OUT / ("home/日本.mp4" if "--accented" in more else "home/film.mp4"); shutil.copy("/fixtures/film.mp4", film)
rec = mac.put(app, case)
desk.start([str(mac.DARLING / "bin/darling"), "shell", rec["guest main"], "-vv", "--no-color", *[m for m in more if m != "--accented"], mac.guest(film)], "vlc.log", cwd="/")
end = time.monotonic() + 9
while time.monotonic() < end:
    for w in desk.windows():
        if w["area"][2] < 700:
            x, y, ww, h = w["area"]; desk.do(f"move {int(x + ww * .38)} {int(y + h * .82)}", "sleep 200", "click")
    time.sleep(2)
desk.photo("vlc-direct")
try:
    print("picture:", c.read(desk.picture(desk.windows()[0]["area"])[0]))
except c.Wrong as e:
    print("picture:", e)
print("loudest:", float(abs(desk.record(2)[0]).max()))
main = [p for p in mac.processes() if any("VLC.app" in a for a in p["argv"][:3])]
for p in main:
    print("page size", p["page size"], "threads:")
    states = collections.Counter()
    for t in Path(f"/proc/{p['pid']}/task").iterdir():
        try:
            states[((t / "comm").read_text().strip(), (t / "wchan").read_text(), (t / "stat").read_text().rsplit(")", 1)[1].split()[0])] += 1
        except OSError:
            pass
    for k, n in states.most_common(12):
        print("  ", n, *k)
    before = {t.name: sum(map(int, (t / "stat").read_text().rsplit(")", 1)[1].split()[11:13])) for t in Path(f"/proc/{p['pid']}/task").iterdir()}
    time.sleep(3)
    for t in Path(f"/proc/{p['pid']}/task").iterdir():
        used = sum(map(int, (t / "stat").read_text().rsplit(")", 1)[1].split()[11:13])) - before.get(t.name, 0)
        if used > 6:
            print(f"   thread {(t / 'comm').read_text().strip()} used {used / 3:.0f}% of a processor")
mac.stop(); desk.close()
