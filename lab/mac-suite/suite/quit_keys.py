"""quit_keys.py: VLC started a second time, never clicked: which keys does it take? A diagnosis, about 45 seconds."""
import shutil, subprocess, time
import checks as c, mac
from desktop import OUT, Case, Desktop
desk = Desktop(); case = Case("quit-keys", desk)
film = OUT / "home/film.mp4"; shutil.copy("/fixtures/film.mp4", film)
rec = mac.put("vlc", case)
def start(click):
    desk.start([str(mac.DARLING / "bin/darling"), "shell", rec["guest main"], mac.guest(film)], "app.log", cwd="/")
    end = time.monotonic() + (11 if click else 7)
    while time.monotonic() < end:
        for w in desk.windows() if click else []:
            if w["area"][2] < 700:
                x, y, ww, h = w["area"]; desk.do(f"move {int(x + ww * .38)} {int(y + h * .82)}", "sleep 200", "click")
        time.sleep(1)
def number():
    try: return c.read(desk.picture(desk.windows()[0]["area"])[0])["number"]
    except (c.Wrong, c.Invalid, IndexError) as e: return str(e)[:50]
def moving():
    a = number(); time.sleep(0.6); return (a, number())
def state(what): print(f"{what}: windows {[(w['title'], w['area'], w['app']) for w in desk.windows()]}, pictures {moving() if desk.windows() else None}", flush=True)
def key(k, wait=1.5): desk.do(f"key {k}"); time.sleep(wait)
start(True); state("first start, clicked"); key("cmd+q", 4); state("after cmd+q")
start(False); state("second start, not clicked")
desk.msg(f'[con_id={desk.windows()[0]["id"]}]', "focus"); time.sleep(.5)
key("space"); state("after space"); key("space"); state("after space again")
key("cmd+q", 4); state("after cmd+q")
if desk.windows():
    key("cmd+q", 4); state("after another cmd+q")
if desk.windows():
    x, y, w, h = desk.windows()[0]["area"]; desk.do(f"move {x + w // 2} {y + h // 2}", "sleep 200", "click"); time.sleep(1); state("after a click in the picture"); key("cmd+q", 4); state("after cmd+q")
desk.photo("last"); mac.stop(); desk.close()
