"""vlc.py vlc|vlc-intel smoke|deep: one Mac VLC, proven to be that one, playing the numbered film."""
import shutil, subprocess, sys, time
import av, checks as c, mac
from desktop import OUT, Case, Desktop, save, until

APP, DEPTH = sys.argv[1], sys.argv[2]
desk = Desktop()
case = Case(APP, desk)
case.facts["compositor renderer"] = desk.renderer
film, accented = OUT / "home/two words.mp4", OUT / "home/Film é 日本 test.mp4"
for f in (film, accented):
    shutil.copy("/fixtures/film.mp4", f)
state = {}


def window():
    every = desk.windows()  # nothing else runs on this desktop; whether the Dock would know it is a step of its own
    found = [w for w in every if w["app"] == state["rec"]["startup"]] or every
    return found[0] if found else None


def area():
    w = window()
    if not w:
        raise c.Wrong("the window is gone")
    x, y, ww, h = w["area"]
    if x < 0 or y < 0 or x + ww > 1728 or y + h > 1117:  # part of it is off the screen, where nothing can be captured
        case.facts.setdefault("window hung off the screen at", w["area"])
        desk.msg(f'[con_id={w["id"]}]', "move", "position", "0", "0")
        time.sleep(0.5)
        w = window() or w
    return w["area"]


def seen(count=6, gap=0.1):
    """Readable frames with their times. A few unreadable ones are left to the torn-frame step, which counts them."""
    out, bad = [], []
    while len(out) < count:
        a, at = desk.picture(area())
        try:
            out.append((at, c.read(a)["number"]))
        except c.Wrong as e:
            bad.append(str(e))
            if len(bad) > count:
                raise c.Wrong(f"{len(bad)} of {len(bad) + len(out)} pictures unreadable: {bad[-1]}") from None
        time.sleep(gap)
    return out


def torn(count=60):
    bad = {}
    for i in range(count):
        a, _ = desk.picture(area())
        try:
            c.read(a)
        except c.Wrong as e:
            if not bad:
                save(a, f"{APP}-unreadable")
            bad[str(e)] = bad.get(str(e), 0) + 1
    if bad:
        raise c.Wrong(f"{sum(bad.values())} of {count} pictures: {bad}")
    return {"pictures": count, "unreadable": 0}


def store_launch(film=film):
    """The way a double-click on the film in Files does it."""
    from maclab_store import macapp
    state["launched"] = time.monotonic()
    got = subprocess.run(macapp.launch_command(state["rec"], [str(film)]), capture_output=True, text=True, timeout=120)
    (OUT / "open.log").write_text(f"exit {got.returncode}\n{got.stdout}\n{got.stderr}")
    try:
        until("", window, 90)
    except c.Invalid:
        raise c.Wrong(f"no window came up (open exited {got.returncode}: {got.stderr.strip()[-160:]})") from None
    return {"window": window(), "after": round(time.monotonic() - state["launched"], 1)}


def first_frame():
    """VLC asks about artwork first, in a small window; "No, Thanks" answers. Then the film must be readable."""
    end, answered, last = time.monotonic() + 30, 0, "nothing"
    while time.monotonic() < end:
        try:
            a, at = desk.picture(area())
            n = c.read(a)["number"]
            return {"frame": n, "after launch": round(at - state["launched"], 1), "questions answered": answered}
        except c.Wrong as e:
            last = str(e)
        x, y, w, h = area()
        if w < 700 and answered < 3:
            desk.photo(f"{APP}-question-{answered}")
            desk.do(f"move {int(x + w * .38)} {int(y + h * .82)}", "sleep 200", "click")
            answered += 1
            time.sleep(1.5)
        time.sleep(0.5)
    raise c.Wrong(f"the film never became readable: {last}")


def focus():
    desk.msg(f'[con_id={window()["id"]}]', "focus")


def key(k, wait=0.8):
    focus()
    desk.do(f"key {k}")
    time.sleep(wait)


def jump():
    before = seen(1)[0]
    key("cmd+alt+right", 1.5)
    after = seen(1)[0]
    moved = (after[1] - before[1]) / 30 - (after[0] - before[0])
    if moved < 3:
        raise c.Wrong(f"the film moved {moved:.1f} s beyond ordinary playing")
    return {"jumped s": round(moved, 1), "then": c.playing(seen(6))}


def big():
    old = area()
    key("cmd+f", 3)
    new = area()
    if new[2] * new[3] <= old[2] * old[3]:
        raise c.Wrong(f"the window stayed {old[2]}x{old[3]}")
    got = c.playing(seen(6))
    key("cmd+f", 3)
    return {"from": old, "to": new, "playing": got, "back": area(), "playing after": c.playing(seen(6))}


def quit_app():
    key("cmd+q", 0)
    try:
        until("", lambda: not window(), 30)
    except c.Invalid:
        raise c.Wrong("the window stayed after Command-Q") from None
    time.sleep(2)
    left = [p["argv"][0] for p in mac.processes() if p["argv"] and any("VLC.app" in a for a in p["argv"][:3])]
    if left:
        raise c.Wrong(f"still running after quitting: {left}")
    return "no process left"


try:
    if rec := mac.put(APP, case):
        state["rec"] = rec
        opened = case.step("opens the film (name with a space)", store_launch)
        if opened:
            case.step(f"really is the {mac.APPS[APP]['machine']} program", lambda: case.facts.setdefault("what ran", c.ran(mac.proof(rec, mac.APPS[APP]["machine"], state["launched"]), mac.APPS[APP]["machine"])))
            def known():
                if window()["app"] != state["rec"]["startup"]:
                    raise c.Wrong(f"its window calls itself {window()['app']!r}, not {state['rec']['startup']!r}")
            case.step("the Dock would recognise its window", known)
            shown = case.step("first readable frame", first_frame)
            need = ("first readable frame",)

            def pulses():
                a = desk.record(3)[0]
                loud = float(abs(a).max())
                if loud < 0.01:
                    raise c.Wrong(f"silence (peak {loud:.4f})")
                return {"peak": round(loud, 3)}
            case.step("makes sound", pulses)
            if DEPTH == "quick":  # enough to say whether a film plays at all
                case.step("plays", lambda: c.playing(seen(6)), need)
                raise SystemExit(case.state != "PASS")
            case.step("plays, with pulses in time", lambda: av.measure(desk, area(), 6), need)
            case.step("every picture is whole", torn, need)
            case.step("pauses with space", lambda: (key("space"), c.paused(seen(6)))[1], need)
            case.step("resumes with space", lambda: (key("space"), c.playing(seen(8)))[1], need)
            case.step("full screen and back", big, need)
            case.step("jumps forward", jump, need)
            case.step("still plays", lambda: c.playing(seen(6)), need)
            def to_tone():  # the steady tone starts at 20 s
                for _ in range(4):
                    if seen(1)[0][1] >= 21 * 30:
                        return "past 20 s"
                    key("cmd+alt+right")
                raise c.Wrong("couldn't get past 20 s")
            case.step("moves on to the steady tone", to_tone, need)
            case.step("440 Hz tone", lambda: c.tone(desk.record(2)[0], 440), need)

            def loudness(seconds):  # one value for each half second
                a = desk.record(seconds)[0]
                return [round(float((h ** 2).mean() ** .5), 4) for h in a[:len(a) // 24000 * 24000].reshape(-1, 24000)]

            def mute():
                key("cmd+alt+down", 0)
                muted = loudness(3)
                desk.photo(f"{APP}-muted")
                key("cmd+alt+down", 0)
                back = loudness(3)
                if min(muted) > 0.003:
                    raise c.Wrong(f"never silent in 3 s after the mute key: {muted}")
                if back[-1] < 0.01:
                    raise c.Wrong(f"stays silent after unmuting: {back}")
                return {"after the mute key": muted, "after pressing it again": back}

            case.step("mutes and comes back", mute, need)
            case.step("quits with Command-Q", quit_app)
            case.step("opens a film with an accented and Japanese name", lambda: store_launch(accented))
            case.step("that film plays", first_frame)

            def updates():
                """On its second start VLC asks whether to look for updates, and like on a Mac takes no shortcut before the answer."""
                small = lambda: next((w for w in desk.windows() if w["area"][2] < 700), None)
                try:
                    until("", small, 12)
                except c.Invalid:
                    raise c.Wrong("the question about updates never came") from None
                desk.photo(f"{APP}-updates")
                x, y, w, h = small()["area"]
                desk.do(f"move {int(x + w * .46)} {int(y + h * .81)}", "sleep 200", "click")  # Don't Check
                try:
                    until("", lambda: not small(), 10)
                except c.Invalid:
                    raise c.Wrong("the question stayed after the click") from None
                return "asked, and answered with Don't Check"
            case.step("asks about updates, takes the answer", updates)
            case.step("quits again", quit_app)

            def direct():
                state["launched"] = time.monotonic()
                desk.start([str(mac.DARLING / "bin/darling"), "shell", rec["guest main"], mac.guest(film)], "direct.log", cwd="/")
                try:
                    until("", window, 60)
                except c.Invalid:
                    raise c.Wrong("no window came up") from None
                return {**first_frame(), "playing": c.playing(seen(6))}
            case.step("launched directly: plays", direct, ("quits again",))
finally:
    case.save()
    desk.photo(f"{APP}-last")
    mac.stop()
    desk.close()
print(f"{case.name}: {case.state}")
sys.exit(case.state != "PASS")
