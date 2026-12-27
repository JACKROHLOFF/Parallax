"""firefox.py native|darling smoke|deep: follow numbered pictures from Firefox's drawing to the screen."""
import json, os, re, subprocess, sys, time
from pathlib import Path
import numpy as np
import av
import checks as c
from desktop import OUT, Case, Desktop, until
from server import Page

KIND, DEPTH = sys.argv[1], sys.argv[2]  # smoke, deep, or only: canvas, film, h264, vp9
if KIND == "darling":
    import mac
PAGE_COLOUR = (200, 180, 220)
PREFS = {"browser.shell.checkDefaultBrowser": False, "browser.aboutwelcome.enabled": False, "datareporting.policy.dataSubmissionEnabled": False,
         "toolkit.telemetry.enabled": False, "app.update.auto": False, "app.update.enabled": False, "browser.startup.homepage_override.mstone": "ignore",
         "media.autoplay.default": 0, "media.autoplay.blocking_policy": 0, "browser.sessionstore.resume_from_crash": False, "termsofuse.bypassNotification": True,
         "browser.tabs.warnOnClose": False, "datareporting.healthreport.uploadEnabled": False, "network.captive-portal-service.enabled": False,
         "network.connectivity-service.enabled": False, "trailhead.firstrun.didSeeAboutWelcome": True, "browser.preonboarding.enabled": False,
         "webgl.disabled": False, "dom.min_background_timeout_value": 100}
PREFS |= json.loads(os.environ.get("MACLAB_PREFS") or "{}")  # for changing one thing at a time
desk = Desktop()
case = Case(f"firefox-{KIND}", desk)
page = Page()
profile = OUT / "home/profile"
profile.mkdir(parents=True, exist_ok=True)
(profile / "user.js").write_text("".join(f"user_pref({json.dumps(k)}, {json.dumps(v)});\n" for k, v in PREFS.items()))
case.facts |= {"prefs": PREFS, "compositor renderer": desk.renderer, "url": page.url}
place = {}


def launch():
    if KIND == "native":
        case.facts["program"] = os.environ["MACLAB_FIREFOX"]
        desk.start([os.environ["MACLAB_FIREFOX"], "--no-remote", "--profile", str(profile), "--kiosk", page.url], "firefox.log",
                   env={**os.environ, "MOZ_ENABLE_WAYLAND": "1"})
    else:
        mac.open_app("firefox", desk, case, ["-profile", mac.guest(profile), "-url", page.url, "-kiosk"]  # in pairs: AppKit opens any lone argument as a file
                    , log="firefox.log", rec=place.pop("app"))
    until("no window came up", lambda: desk.windows(), 120 if KIND == "darling" else 40)
    case.facts["window"] = desk.windows()[0]
    until("the page never asked for work", lambda: page.env, 90 if KIND == "darling" else 30)
    case.facts["environment"] = page.env
    return {"agent": page.env["agent"], "ratio": page.env["ratio"], "window": case.facts["window"]["area"]}


def find_page():
    """Where the page is on the screen, from its own background colour."""
    page.ask("nothing")  # the page tells its size with every answer, and the last one may be from before a change of scale
    a, _ = desk.picture()
    mask = c.solid(c.near(a, PAGE_COLOUR, 14))
    xs, ys = np.flatnonzero(mask.any(0)), np.flatnonzero(mask.any(1))
    if len(xs) < 50 or len(ys) < 50:
        raise c.Wrong("the page's background isn't on the screen: " + ("black" if a.max() < 24 else f"most common colour {np.median(a.reshape(-1, 3)[::97], axis=0).astype(int).tolist()}"))
    l, t, r = int(xs[0]) - 2, int(ys[0]) - 2, int(xs[-1]) + 3
    place.update(x=l, y=t, k=(r - l) / page.env["inner"][0])
    return dict(place)


def cells_number(cells):
    bits = [int(np.mean(v) > 127) for v in cells]
    grey = max(min(np.mean(v), 255 - np.mean(v)) for v in cells)
    n = int("".join(map(str, bits[2:18])), 2)
    if grey > c.TOLERANCE or bits != c.cells(n):
        raise c.Wrong(f"unreadable, first cells {cells[:3]}")
    return n


def readback(kind, got, number):
    if got.get("error") and not got.get("cells"):
        raise c.Wrong(str(got["error"]))
    want = [list(v) for v in c.CORNERS.values()]
    if "corners" in got and any(max(abs(p - q) for p, q in zip(x, y)) > 2 for x, y in zip(got["corners"], want)):
        raise c.Wrong(f"corners read back as {got['corners']}")
    n = cells_number(got["cells"])
    if n != number:
        raise c.Wrong(f"read back {n}, drew {number}")
    return {"number": n}


def on_screen(kind, rect, number, patience=2.0):
    """The panel's number on the compositor's own output. Waits a moment for it, and says what it saw if it doesn't come."""
    begin, last = time.monotonic(), None
    while True:
        k = place["k"]
        # its own area only: a panel must not be mistaken for its neighbour
        x, y, w, h = place["x"] + rect[0] * k, place["y"] + rect[1] * k, rect[2] * k, rect[3] * k
        a, _ = desk.picture((round(x), round(y), round(w), round(h)))
        try:
            got = c.read(a)
            off = max(abs(got["area"][0]), abs(got["area"][1]), abs(got["area"][2] - a.shape[1]), abs(got["area"][3] - a.shape[0]))
            if off > 4:
                raise c.Wrong(f"shifted or resized by {off} pixels")
            if got["number"] == number:
                return {"number": number, "worst": got["worst"], "after": round(time.monotonic() - begin, 2)}
            last = f"stale: shows {got['number']}, not {number}"
        except c.Wrong as e:
            last = str(e)
        if time.monotonic() - begin > patience:
            raise c.Wrong(last)
        time.sleep(0.1)


number = 1000


def show(kinds, label, sizes=None, drawn=True):
    """Draw one new number everywhere, then follow it: what the page read back, then what the screen shows."""
    global number
    number += 7
    n = number
    if sizes:
        page.ask("layout", panels=kinds, w=sizes[0], h=sizes[1])
        time.sleep(0.3)
    try:
        got = page.ask("show", number=n, seconds=30)
    except c.Invalid as e:
        case.step(f"{label}: page answers", lambda e=e: (_ for _ in ()).throw(e))
        return
    if got.get("slow"):
        case.facts.setdefault("no animation frames", []).append(label)
    for k in kinds:
        g = got["show"][k]
        if g.get("info"):
            case.facts.setdefault("graphics", {})[k] = g["info"]
        if "backing" in g:
            case.facts.setdefault("sizes", {})[f"{label} {k}"] = {"css": got["rects"][k][2:], "backing": g["backing"], "buffer": g["buffer"], "error": g["error"], "lost": g["lost"]}
        if k != "html":
            case.step(f"{label}: {k} {'decoded' if k in ('h264', 'vp9') else 'read back'}", lambda k=k, g=g: readback(k, g, n))
        if drawn:
            case.step(f"{label}: {k} on screen", lambda k=k: on_screen(k, got["rects"][k], n))
    return got


def covered():
    """A live control: with something over the page, the readback must still pass and the screen must not."""
    page.ask("cover")
    try:
        got = page.ask("show", number=4242)
        readback("2d", got["show"]["2d"], 4242)
        on_screen("2d", got["rects"]["2d"], 4242, 0.5)
    except c.Wrong as e:
        if "one flat colour" not in str(e):
            raise
        return {"screen": str(e)}
    finally:
        page.ask("uncover")
    raise c.Invalid("the check saw a covered canvas")


def film(kind):
    page.ask("layout", panels=[kind], w=960, h=540)
    show([kind], f"{kind} still", None)
    page.ask("play", at=2)
    time.sleep(1)
    rect = page.ask("decoded") and page.ask("nothing")["rects"][kind]
    k = place["k"]
    area = tuple(round(v) for v in (place["x"] + rect[0] * k, place["y"] + rect[1] * k, rect[2] * k, rect[3] * k))

    def sample(count):
        out = []
        for _ in range(count):
            a, at = desk.picture(area)
            out.append((at, c.read(a)["number"]))
            time.sleep(0.1)
        return out
    case.step(f"{kind} plays on screen", lambda: c.playing(sample(12)))
    case.facts[f"{kind} decoder said while playing"] = page.ask("decoded")[kind].get("time")
    desk.photo(f"{kind}-playing")
    page.ask("play", at=2, sound=True)
    time.sleep(1.5)
    case.step(f"{kind} sound and picture together", lambda: av.measure(desk, area, 6))
    case.step(f"{kind} decoder's own count", lambda: page.ask("decoded")[kind].get("quality"))
    page.ask("pause")
    time.sleep(0.5)
    case.step(f"{kind} pauses on screen", lambda: c.paused(sample(6)), (f"{kind} plays on screen",))


ALL = ["html", "2d", "webgl", "webgl2"]
try:
    if KIND == "darling" and (rec := mac.put("firefox", case)):
        place["app"] = rec
    if (KIND == "native" or place) and case.step("opens and runs the page", launch):
        time.sleep(1)
        if case.step("the page is on the screen", find_page):
            if DEPTH not in ("film", "h264", "vp9"):
                show(ALL, "300x200", (300, 200))
                show(ALL, "300x200 next frame")
                case.step("control: a covered canvas is noticed", covered)
                show(ALL, "640x480", (640, 480))
                for k in ("webgl", "webgl2"):
                    show([k], "1200x700", (1200, 700))
            for k in {"canvas": (), "h264": ("h264",), "vp9": ("vp9",)}.get(DEPTH, ("h264", "vp9")):
                film(k)
            if DEPTH == "deep":
                page.ask("layout", panels=ALL, w=300, h=200)
                page.ask("scroll", y=120); show(ALL, "scrolled"); page.ask("scroll", y=0)
                desk.msg("workspace", "2"); time.sleep(1); desk.msg("workspace", "1"); time.sleep(1); show(ALL, "hidden and back")
                desk.msg("output", "HEADLESS-1", "scale", "1"); time.sleep(2); desk.scale = 1
                case.step("scale 1: page found", find_page); show(ALL, "scale 1")
                desk.msg("output", "HEADLESS-1", "scale", "2"); time.sleep(2); desk.scale = 2
                case.step("scale 2 again: page found", find_page); show(ALL, "scale 2 again")
            for wait in {"deep": (10, 60), "film": (), "h264": (), "vp9": ()}.get(DEPTH, (10,)):
                if wait == 10:
                    page.ask("layout", panels=ALL, w=300, h=200)
                time.sleep(wait if wait == 10 else 50)
                show(ALL, f"after {wait} s")
        else:
            page.ask("layout", panels=ALL, w=300, h=200)
            show(ALL, "300x200, off screen", None, drawn=False)
finally:
    case.facts["events"] = page.events
    case.save()
    desk.photo("firefox-last")
    if KIND == "darling":
        mac.stop()
    desk.close()
print(f"{case.name}: {case.state}")
sys.exit(case.state != "PASS")
