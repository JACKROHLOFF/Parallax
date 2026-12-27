"""cycles.py APP COUNT: start the app with the film, see it play, quit it, again and again. Looks for hangs, leftovers and growth."""
import shutil, subprocess, sys, time
import checks as c, mac
from desktop import OUT, Case, Desktop, until
app, count = sys.argv[1], int(sys.argv[2])
desk = Desktop(); case = Case("cycles", desk)
film = OUT / "home/film.mp4"; shutil.copy("/fixtures/film.mp4", film)
rec = mac.put(app, case)
from maclab_store import macapp
case.facts["rounds"] = rounds = []


def ours():
    return [p for p in mac.processes() if any(rec["guest main"] in a for a in p["argv"][:3])]


def server():
    """Darling's own processes: how many, their memory and open files."""
    from pathlib import Path
    total = files = n = 0
    for p in mac.processes():
        if "darling" in p["exe"]:
            try:
                total += int((Path("/proc") / str(p["pid"]) / "statm").read_text().split()[1]) * 16
                files += len(list((Path("/proc") / str(p["pid"]) / "fd").iterdir())); n += 1
            except OSError:
                pass
    return {"processes": n, "MB": total // 1024, "open files": files}


def once(i):
    begin = time.monotonic()
    subprocess.run(macapp.launch_command(rec, [str(film)]), capture_output=True, timeout=60)
    first, seen, why = None, [], "no window"
    while time.monotonic() - begin < 25 and len(seen) < 4:
        for w in sorted(desk.windows(), key=lambda w: w["area"][2])[:1]:  # a question (updates, at the second start) is answered before the film is read
            x, y, ww, h = w["area"]
            if ww < 700:
                desk.do(f"move {int(x + ww * .38)} {int(y + h * .82)}", "sleep 200", "click"); time.sleep(1); continue
            if x + ww > 1728:
                desk.msg(f'[con_id={w["id"]}]', "move", "position", "0", "0"); time.sleep(0.3); continue
            try:
                a, at = desk.picture(w["area"]); seen.append((at, c.read(a)["number"])); first = first or at - begin
            except c.Wrong as e:
                why = str(e)
        time.sleep(0.2)
    if len(seen) < 4:
        raise c.Wrong(f"didn't play: {why}")
    c.playing(seen, need=4)
    most = sum(p["pid"] > 0 for p in ours())
    for w in desk.windows()[:1]:
        desk.msg(f'[con_id={w["id"]}]', "focus")
    desk.do("key cmd+q"); quit_at = time.monotonic()
    try:
        until("", lambda: not ours(), 15)
    except c.Invalid:
        raise c.Wrong(f"{len(ours())} processes left 15 s after Command-Q") from None
    row = {"first frame s": round(first, 1), "quit s": round(time.monotonic() - quit_at, 1), "app processes": most, **server()}
    rounds.append(row)
    return row


for i in range(count):
    case.step(f"round {i + 1}", lambda: once(i))
    for p in ours():  # one bad round must not spoil the next
        subprocess.run(["kill", "-9", str(p["pid"])], capture_output=True)
if len(rounds) > 3:
    t = sorted(r["first frame s"] for r in rounds[1:])
    case.facts["warm start s"] = {"median": t[len(t) // 2], "range": [t[0], t[-1]]}
mac.stop(); desk.close(); case.save()
sys.exit(case.state != "PASS")
