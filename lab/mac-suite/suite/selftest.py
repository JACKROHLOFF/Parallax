"""Can the checkers reject false success? Every injected failure goes to the checkout's own checker and to the strict one.
Writes selftest.json. Exit 0 when the strict checker gets every case right (the original's mistakes are evidence, not failures)."""
import contextlib, io, json, os, sys, tempfile, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
import checks as c, original
from checks import Invalid, Wrong

cases = []


def verdict(run):
    try:
        run()
        return "pass", ""
    except Invalid as e:
        return "invalid", str(e)
    except Wrong as e:
        return "wrong", str(e)


def case(name, want, strict, old=None, because=""):
    """want: pass, wrong or invalid. old: runs the original check and returns whether it accepted."""
    got, why = verdict(strict)
    right = got == want and because in why  # the right answer for the right reason
    accepted = None
    if old:
        try:
            accepted = bool(old())
        except Exception as e:  # noqa: BLE001 - a crash is a rejection
            accepted = False
            why += f" [original raised {type(e).__name__}]"
    cases.append({"case": name, "expected": want, "strict": got, "ok": right, "why": why, "original accepts": accepted})
    print(("ok   " if right else "FAIL ") + f"{name}: strict {got} ({why})" +
          ("" if accepted is None else f"; original {'ACCEPTS' if accepted else 'rejects'}" + (" (false success)" if accepted and want != 'pass' else "")))


# 1. A lab that stops half way

APPS = {"vlc": "VLC", "steam": "Steam", "vlc-intel": "VLC (Intel)"}
good = {"id": "vlc", "ok": True, "checks": [{"name": "plays video", "ok": True, "seconds": 1}]}


def lab_case(name, want, text, code=0, wanted=("vlc", "steam"), age=0):
    folder = Path(tempfile.mkdtemp())
    if text is not None:
        (folder / "results.json").write_text(text if isinstance(text, str) else json.dumps(text))
        if age:
            os.utime(folder / "results.json", (time.time() - age,) * 2)

    def old():  # cmd_test with a stand-in for the lab that leaves these results and this exit code
        t = original.tool
        t.STATE = folder / "state"
        path = folder / "abcdefghijkl-darling"
        (path / "bin").mkdir(parents=True)
        fake = folder / "lab/bin/ourdesktop-darling-lab"
        fake.parent.mkdir(parents=True)
        body = "" if text is None else f"cat > \"$2/results.json\" <<'E'\n{text if isinstance(text, str) else json.dumps(text)}\nE\n"
        fake.write_text(f"#!/bin/bash\n{body}exit {code}\n")
        fake.chmod(0o755)
        t.nix_build = lambda *a, **k: ([str(folder / "lab")], "")
        t.link = lambda name: path
        with contextlib.redirect_stdout(io.StringIO()):
            return t.cmd_test(type("A", (), {"apps": list(wanted)})) == 0
    case(name, want, lambda: c.lab_results(folder, list(wanted), APPS, code, time.time()), None if age else old)


lab_case("lab exits 1 after saving only VLC, VLC + Steam asked", "invalid", {"VLC": good}, code=1)
lab_case("lab exits 0 with Steam missing", "invalid", {"VLC": good})
lab_case("empty results", "invalid", {})
lab_case("an app with no checks", "invalid", {"VLC": {**good, "checks": []}}, wanted=("vlc",))
lab_case("results from an earlier run", "invalid", {"VLC": good}, wanted=("vlc",), age=3600)
lab_case("a duplicated app", "invalid", '{"VLC": %s, "VLC": %s}' % ((json.dumps(good),) * 2), wanted=("vlc",))
lab_case("an app nobody asked for", "invalid", {"VLC": good, "X": {**good, "id": "x"}}, wanted=("vlc",))
lab_case("an unknown app is asked for", "invalid", {}, wanted=("vlcc",))
lab_case("no results file", "invalid", None, code=1)
lab_case("half-written results", "invalid", '{"VLC": {"id": "vlc", "ok"', wanted=("vlc",))
lab_case("a real failure stays a failure", "wrong", {"VLC": {"id": "vlc", "ok": False, "checks": [{"name": "plays sound", "ok": False, "why": "0 Hz"}]}}, wanted=("vlc",))
lab_case("a complete good run", "pass", {"VLC": good, "Steam": {**good, "id": "steam"}})


# 2 and 3. Captures and movies

def ppm(a):
    return b"P6\n%d %d\n255\n" % (a.shape[1], a.shape[0]) + a.tobytes()


class Screen:
    """A stand-in desktop that hands the original's motion check a list of captures, the last one repeating."""
    def __init__(self, shots):
        self.shots, self.i = shots, 0

    def picture(self, _area):
        data = self.shots[min(self.i, len(self.shots) - 1)]
        self.i += 1
        return data.split(b"\n", 3)[-1]

    def do(self, *_):
        pass


def original_step(shots, expect):
    test = original.lab.Test(Screen(shots), {"id": "x", "name": "x"}, Path("/tmp"))
    test.window, test.focus = lambda: (0, 0, 640, 480), lambda: None
    real, original.lab.time.sleep = original.lab.time.sleep, lambda s: None
    clock, now = original.lab.time.monotonic, [0.0]
    original.lab.time.monotonic = lambda: now.__setitem__(0, now[0] + 0.5) or now[0]
    try:
        test.step({"expect": expect})
        return True
    except original.lab.Failed:
        return False
    finally:
        original.lab.time.sleep, original.lab.time.monotonic = real, clock


def movie(shots, check=c.playing, codes=None, size=(640, 480), step=0.2, rows=400):
    def run():
        samples = []
        for i, s in enumerate(shots):
            samples.append((i * step, c.read(c.frame(s, codes[i] if codes else 0, size)[:rows])["number"]))
        return check(samples)
    return run


def window(number, controls=0):
    """A player: the film on top, a control bar with a moving slider and spinner below."""
    a = np.full((480, 640, 3), 30, np.uint8)
    a[10:390, 20:620] = c.draw(number, 600, 380)
    a[420:470, 20 + controls * 37 % 560:60 + controls * 37 % 560] = 250
    a[400:480, 500:640] = np.random.default_rng(controls).integers(0, 255, (80, 140, 3))
    return ppm(a)


moving = [window(100 + 6 * i, i) for i in range(60)]
frozen = [window(100, i) for i in range(60)]
still = [window(100)] * 60
case("empty screenshots are not motion", "invalid", movie([b""] * 6), lambda: original_step([b""], "motion"))
case("a failing screenshot command", "invalid", movie(moving[:6], codes=[1] * 6))
case("a truncated screenshot", "invalid", movie([m[:-1000 * i] if i else m for i, m in enumerate(moving[:6])]),
     lambda: original_step([moving[0][:-1000 * (i % 7 + 1)] for i in range(60)], "motion"))
case("a screenshot that changes size", "invalid", movie([ppm(c.draw(5, 640, 480 - i)) for i in range(6)], rows=480),
     lambda: original_step([ppm(c.draw(5, 640, 480 - i % 9)) for i in range(60)], "motion"))
case("a damaged header", "invalid", movie([b"P5" + moving[0][2:]] * 6))
case("a frozen film with moving controls", "wrong", movie(frozen[:6]), lambda: original_step(frozen, "motion"), "stands still")
case("a playing film", "pass", movie(moving[:6]), lambda: original_step(moving, "motion"))
case("a paused film", "pass", movie(still[:6], c.paused), lambda: original_step(moving[:3] + [moving[2]] * 50, "still"))
case("a paused film whose controls still move", "pass", movie(frozen[:6], c.paused))
case("a playing film isn't paused", "wrong", movie(moving[:6], c.paused))
case("empty screenshots are not a pause", "invalid", movie([b""] * 6, c.paused), lambda: original_step([b""], "still"))

# 4. A colourful splash, then a black window
splash = ppm(np.random.default_rng(1).integers(0, 255, (480, 640, 3), np.uint8))
black = ppm(np.zeros((480, 640, 3), np.uint8))


def original_draws():
    test = original.lab.Test(Screen([splash, black]), {"id": "x", "name": "x"}, Path("/tmp"))
    test.window = lambda: (0, 0, 640, 480)
    try:
        test.draws()
        return True
    except original.lab.Failed:
        return False


def sustained(shots):
    """After the transition: content now, after an action, and at 10 and 60 seconds."""
    def run():
        for when, s in zip(("after the splash", "after an action", "at 10 s", "at 60 s"), shots, strict=True):
            try:
                c.read(c.frame(s))
            except Wrong as e:
                raise Wrong(f"{when}: {e}") from None
    return run


case("a colourful splash, then a black window", "wrong", sustained([black] * 4), original_draws)
case("a window that goes black by 60 s", "wrong", sustained([moving[0]] * 3 + [black]), because="at 60 s: black")
case("a window that stays", "pass", sustained([moving[0]] * 4))

# 5. What the page read back against what the screen shows
cover = c.draw(9, 640, 480)
cover[:] = (90, 90, 90)
case("right readback, covered canvas", "wrong", lambda: c.read(cover))
partly = c.draw(9, 640, 480)
partly[150:330, 200:500] = (90, 90, 90)
case("a partly covered canvas", "wrong", lambda: c.read(partly))
case("upside down", "wrong", lambda: c.read(c.draw(9, 640, 480)[::-1]))
case("a film that hangs a little off the screen", "wrong", lambda: c.read(c.draw(700, 1280, 714)[:, :1222]), because="clipped")
case("clipped on the right", "wrong", lambda: c.read(np.hstack([c.draw(9, 640, 480)[:, :560], np.full((480, 80, 3), 128, np.uint8)])))

# 6. What really ran
base = {"slices": ["arm64"], "machine": "arm64", "started": 10.0, "launched": 9.0}
case("the right program", "pass", lambda: c.ran(base, "arm64"))
case("the wrong processor's program", "invalid", lambda: c.ran({**base, "slices": ["x86_64"], "machine": "x86_64"}, "arm64"))
case("both parts inside, the wrong one ran", "invalid", lambda: c.ran({**base, "slices": ["arm64", "x86_64"]}, "x86_64"))
case("a Linux program instead", "invalid", lambda: c.ran({**base, "slices": ["linux"]}, "arm64"))
case("a process from before the launch", "invalid", lambda: c.ran({**base, "started": 1.0}, "arm64"))

# 7. Sound
t = np.arange(48000) / 48000
pcm = lambda a: (a * 32767).astype("<i2").tobytes()  # noqa: E731
hum = 0.1 * np.sin(2 * np.pi * 440 * t)
chopped = hum * (np.sin(2 * np.pi * 23 * t) > 0)
case("a 440 Hz tone", "pass", lambda: c.tone(c.sound(pcm(hum)), 440))
case("silence", "wrong", lambda: c.tone(c.sound(pcm(hum * 0)), 440))
case("a wrong pitch", "wrong", lambda: c.tone(c.sound(pcm(0.1 * np.sin(2 * np.pi * 480 * t))), 440))
case("a tone in pieces", "wrong", lambda: c.tone(c.sound(pcm(chopped)), 440))
case("a recording that stops early", "invalid", lambda: c.tone(c.sound(pcm(hum[:9000])), 440))

false = [x["case"] for x in cases if x["original accepts"] and x["expected"] != "pass"]
bad = [x["case"] for x in cases if not x["ok"]]
Path(sys.argv[1] if len(sys.argv) > 1 else "/run-folder/selftest.json").write_text(json.dumps(
    {"cases": cases, "strict failures": bad, "original false successes": false}, indent=1))
print(f"\n{len(cases)} cases, strict wrong on {len(bad)}; the original accepts {len(false)} failures: {'; '.join(false)}")
sys.exit(1 if bad else 0)
