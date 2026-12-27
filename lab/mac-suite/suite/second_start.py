"""second_start.py: which window is in front when VLC starts a second time, before anything touches it? About 45 seconds."""
import shutil, time
import mac
from desktop import OUT, Case, Desktop
desk = Desktop(); case = Case("second-start", desk)
one, other = OUT / "home/film.mp4", OUT / "home/Film é 日本 test.mp4"
for f in (one, other): shutil.copy("/fixtures/film.mp4", f)
rec = mac.put("vlc", case)
def start(film, seconds, click=False):
    desk.start([str(mac.DARLING / "bin/darling"), "shell", rec["guest main"], mac.guest(film)], "app.log", cwd="/")
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        for w in desk.windows() if click else []:
            if w["area"][2] < 700:
                x, y, ww, h = w["area"]; desk.do(f"move {int(x + ww * .38)} {int(y + h * .82)}", "sleep 200", "click")
        time.sleep(1)
def show(name): desk.photo(name); print(name, [(w["id"], w["title"], w["area"]) for w in desk.windows()], flush=True)
def small(): return next((w for w in desk.windows() if w["area"][2] < 700), None)
def quit_key(name):
    desk.do("key cmd+q"); time.sleep(3); show(name)
start(one, 11, True); show("1-first"); quit_key("2-quit")
start(other, 7); show("3-other-film")
if small(): desk.msg(f'[con_id={small()["id"]}]', "focus"); time.sleep(.5); show("4-question-in-front")
quit_key("5-quit-with-question")
if small():
    x, y, w, h = small()["area"]; desk.do(f"move {int(x + w * .8)} {int(y + h * .82)}", "sleep 200", "click"); time.sleep(2); show("6-answered"); quit_key("7-quit")
mac.stop(); desk.close()
