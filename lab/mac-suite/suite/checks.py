"""Strict checks. Two kinds of bad news, never mixed: Invalid means the evidence can't be trusted (harness),
Wrong means trustworthy evidence shows the app failed."""
import json, math, re, time
from pathlib import Path
import numpy as np


class Invalid(Exception):
    """The evidence itself is unusable. Never counts as motion, pause, pass or an app failure."""


class Wrong(Exception):
    """Good evidence, wrong result."""


# Captures

def frame(data, code=0, size=None):
    """A PPM capture as an array, or Invalid. size=(width, height) that was asked for."""
    if code != 0:
        raise Invalid(f"the capture command exited {code}")
    if not data:
        raise Invalid("the capture is empty")
    head = re.match(rb"P6\s+(\d+)\s+(\d+)\s+(\d+)\s", data)
    if not head:
        raise Invalid(f"not a PPM picture: starts {data[:12]!r}")
    w, h, top = map(int, head.groups())
    if top != 255 or w < 1 or h < 1:
        raise Invalid(f"unexpected PPM header {w}x{h} max {top}")
    if len(data) - head.end() != w * h * 3:
        raise Invalid(f"{len(data) - head.end()} bytes of picture, {w * h * 3} expected")
    if size and (w, h) != tuple(size):
        raise Invalid(f"the picture is {w}x{h}, asked for {size[0]}x{size[1]}")
    return np.frombuffer(data, np.uint8, offset=head.end()).reshape(h, w, 3)


# The numbered test picture: four corner colours, and a row of 20 cells (white, black, 16 bits of number, parity, white).

CORNERS = {"top left": (255, 0, 255), "top right": (0, 255, 255), "bottom left": (255, 255, 0), "bottom right": (0, 200, 0)}
CELLS, CORNER, ROW = 20, 0.16, (0.42, 0.58)  # corner size, and the row's top and bottom, as parts of the picture
MARGIN = 0.05  # the row's distance from each side
TOLERANCE = 60  # per colour channel; the native control sets how much of it is really needed


def cells(number):
    bits = [number >> i & 1 for i in range(15, -1, -1)]
    return [1, 0, *bits, sum(bits) & 1, 1]


def draw(number, w, h, background=(40, 60, 110)):
    """The reference picture for a number."""
    a = np.empty((h, w, 3), np.uint8)
    a[:] = background
    cw, ch = int(w * CORNER), int(h * CORNER)
    a[:ch, :cw], a[:ch, -cw:], a[-ch:, :cw], a[-ch:, -cw:] = (CORNERS[k] for k in ("top left", "top right", "bottom left", "bottom right"))
    left, span = w * MARGIN, w * (1 - 2 * MARGIN) / CELLS
    for i, bit in enumerate(cells(number)):
        a[int(h * ROW[0]):int(h * ROW[1]), round(left + i * span):round(left + (i + 1) * span)] = 255 if bit else 0
    return a


def near(a, colour, tolerance=TOLERANCE):
    return (np.abs(a.astype(np.int16) - np.array(colour, np.int16)) <= tolerance).all(axis=-1)


def median(a, x, y, r=2):
    h, w = a.shape[:2]
    x, y = int(np.clip(x, r, w - r - 1)), int(np.clip(y, r, h - r - 1))
    return np.median(a[y - r:y + r + 1, x - r:x + r + 1].reshape(-1, 3), axis=0)


def solid(mask, size=5):
    """Only where a whole size x size square matches, so scattered noise in the same colour doesn't count."""
    total = np.pad(mask.astype(np.int32).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    full = total[size:, size:] - total[:-size, size:] - total[size:, :-size] + total[:-size, :-size] == size * size
    out, r = np.zeros_like(mask), size // 2
    out[r:r + full.shape[0], r:r + full.shape[1]] = full
    return out


def corners(a, tolerance=TOLERANCE):
    """Each corner colour's place as (left, top, right, bottom), for those that are there."""
    found = {}
    for name, colour in CORNERS.items():
        mask = solid(near(a, colour, tolerance))
        xs, ys = np.flatnonzero(mask.sum(0) >= 4), np.flatnonzero(mask.sum(1) >= 4)
        if len(xs) >= 4 and len(ys) >= 4 and mask.sum() >= 0.5 * (xs[-1] - xs[0] + 1) * (ys[-1] - ys[0] + 1):
            found[name] = (int(xs[0]) - 2, int(ys[0]) - 2, int(xs[-1]) + 3, int(ys[-1]) + 3)
    return found


def read(a, tolerance=TOLERANCE):
    """The number shown in a picture and where: {"number", "area", "worst"}. Wrong says what is off."""
    if a.reshape(-1, 3).max() < 24:
        raise Wrong("black")
    if (a.reshape(-1, 3).max(0) - a.reshape(-1, 3).min(0)).max() < 16:
        raise Wrong("one flat colour")
    c = corners(a, tolerance)
    if len(c) < 4:
        missing = ", ".join(k for k in CORNERS if k not in c)
        raise Wrong(f"not visible: no {missing} corner" if len(c) < 2 else f"clipped or covered: no {missing} corner")
    middle = {k: ((v[0] + v[2]) / 2, (v[1] + v[3]) / 2) for k, v in c.items()}
    upside = middle["top left"][1] > middle["bottom left"][1]
    mirrored = middle["top left"][0] > middle["top right"][0]
    if upside or mirrored:
        raise Wrong(" and ".join(["upside down"] * upside + ["mirrored"] * mirrored))
    l, t = min(v[0] for v in c.values()), min(v[1] for v in c.values())
    r, b = max(v[2] for v in c.values()), max(v[3] for v in c.values())
    w, h = r - l, b - t
    wide, high = [v[2] - v[0] for v in c.values()], [v[3] - v[1] for v in c.values()]
    if min(wide) < 0.9 * max(wide) - 2 or min(high) < 0.9 * max(high) - 2:  # all four are the same size in the film
        raise Wrong(f"clipped or covered: the corners have different sizes ({min(wide)} to {max(wide)} wide, {min(high)} to {max(high)} high)")
    for name, v in c.items():
        if not (0.6 < (v[2] - v[0]) / (w * CORNER) < 1.4 and 0.6 < (v[3] - v[1]) / (h * CORNER) < 1.4):
            raise Wrong(f"clipped or covered: the {name} corner has the wrong size")
    span, got, worst = w * (1 - 2 * MARGIN) / CELLS, [], 0
    for i in range(CELLS):
        value = median(a, l + w * MARGIN + (i + 0.5) * span, t + h * sum(ROW) / 2, max(1, int(span / 6)))
        level = float(value.mean())
        worst = max(worst, min(level, 255 - level))
        if TOLERANCE < level < 255 - TOLERANCE:
            raise Wrong("covered or mixed: the number row isn't black and white")
        got.append(int(level > 127))
    number = int("".join(map(str, got[2:18])), 2)
    if got != cells(number):
        raise Wrong("covered or torn: the number row doesn't add up")
    return {"number": number, "area": [l, t, w, h], "worst": round(worst, 1)}


# Video playback, from the picture's own numbers

def playing(samples, fps=30, need=5, slack=0.5):
    """samples: [(seconds, number)]. The numbers must advance at about the film's speed."""
    if len(samples) < need:
        raise Invalid(f"{len(samples)} readable samples, {need} needed")
    numbers = [n for _, n in samples]
    if len(set(numbers)) == 1:
        raise Wrong(f"the film stands still at frame {numbers[0]}")
    if any(b < a for a, b in zip(numbers, numbers[1:])):
        raise Wrong(f"frames go backwards: {numbers}")
    speed = (numbers[-1] - numbers[0]) / (samples[-1][0] - samples[0][0]) / fps
    if abs(speed - 1) > slack:
        raise Wrong(f"plays at {speed:.2f} times its speed")
    return {"speed": round(speed, 3), "frames": [numbers[0], numbers[-1]], "distinct": len(set(numbers)), "samples": len(numbers)}


def paused(samples, need=5):
    if len(samples) < need:
        raise Invalid(f"{len(samples)} readable samples, {need} needed")
    numbers = {n for _, n in samples}
    if len(numbers) != 1:
        raise Wrong(f"still moving: frames {min(numbers)} to {max(numbers)}")
    return {"frame": numbers.pop(), "samples": len(samples)}


# Sound

def sound(raw, code=0, rate=48000, seconds=1.0):
    if code != 0:
        raise Invalid(f"the recorder exited {code}")
    a = np.frombuffer(raw[:len(raw) // 2 * 2], "<i2").astype(np.float64) / 32768
    if len(a) < rate * seconds * 0.9:
        raise Invalid(f"{len(a) / rate:.2f} s of sound, {seconds} s needed")
    return a


def tone(a, hz, rate=48000, slack=0.01):
    loud = float(np.sqrt((a ** 2).mean()))
    if loud < 0.003:
        raise Wrong(f"silence (loudness {loud:.4f})")
    spectrum = np.abs(np.fft.rfft(a * np.hanning(len(a)))) ** 2
    pitch = float(np.fft.rfftfreq(len(a), 1 / rate)[spectrum.argmax()])
    band = np.abs(np.fft.rfftfreq(len(a), 1 / rate) - pitch) < 15
    pure = float(spectrum[band].sum() / spectrum.sum())
    if abs(pitch - hz) > hz * slack:
        raise Wrong(f"heard {pitch:.0f} Hz, not {hz}")
    if pure < 0.8:
        raise Wrong(f"the {hz} Hz tone is broken up (only {pure:.0%} of the sound)")
    return {"hz": round(pitch, 1), "loudness": round(loud, 4), "purity": round(pure, 3)}


# A lab run's results

def lab_results(folder, wanted, names, code, began):
    """The lab's results.json, only if it covers exactly what was asked, in this run. names: {id: name}"""
    file = Path(folder) / "results.json"
    unknown = [i for i in wanted if i not in names]
    if unknown:
        raise Invalid(f"unknown app: {', '.join(unknown)}")
    if not wanted:
        raise Invalid("no app was asked for")
    if not file.is_file():
        raise Invalid(f"no results (the lab exited {code}); missing: {', '.join(wanted)}")
    if file.stat().st_mtime < began - 1:
        raise Invalid("the results are from an earlier run")

    def once(pairs):
        keys = [k for k, _ in pairs]
        if len(set(keys)) != len(keys):
            raise Invalid(f"duplicate entries: {', '.join(k for k in set(keys) if keys.count(k) > 1)}")
        return dict(pairs)
    try:
        data = json.loads(file.read_text(), object_pairs_hook=once)
    except ValueError as error:
        raise Invalid(f"the results can't be read: {error}") from None
    ids = [r.get("id") for r in data.values()]
    if len(set(ids)) != len(ids):
        raise Invalid("one app is reported twice")
    problems = [f"missing: {', '.join(i for i in wanted if i not in ids)}"] if set(wanted) - set(ids) else []
    problems += [f"not asked for: {', '.join(str(i) for i in ids if i not in wanted)}"] if set(ids) - set(wanted) else []
    for name, r in data.items():
        if not r.get("checks"):
            problems.append(f"{name} has no checks")
        elif bool(r.get("ok")) != all(c.get("ok") for c in r["checks"]):
            problems.append(f"{name}'s summary contradicts its checks")
    if code != 0:
        problems.append(f"the lab exited {code}")
    if problems:
        raise Invalid("; ".join(problems))
    bad = [f"{n}: {c['name']} ({c.get('why', '')})" for n, r in data.items() for c in r["checks"] if not c["ok"]]
    if bad:
        raise Wrong("; ".join(bad))
    return {"apps": ids, "checks": sum(len(r["checks"]) for r in data.values())}


# Which program really ran

CPU = {0x0100000C: "arm64", 0x01000007: "x86_64", 7: "i386"}


def slices(data):
    """The processors a Mac program file is for."""
    magic = data[:4]
    if magic in (b"\xca\xfe\xba\xbe", b"\xca\xfe\xba\xbf"):
        step = 20 if magic[-1] == 0xBE else 32
        count = int.from_bytes(data[4:8], "big")
        return [CPU.get(int.from_bytes(data[8 + i * step:12 + i * step], "big"), "?") for i in range(min(count, 10))]
    if magic in (b"\xcf\xfa\xed\xfe", b"\xce\xfa\xed\xfe"):
        return [CPU.get(int.from_bytes(data[4:8], "little"), "?")]
    if magic == b"\x7fELF":
        return ["linux"]
    raise Invalid("not a program file")


def ran(evidence, wanted):
    """evidence: {"executable", "slices", "machine", "started", "launched", "windows owner"}"""
    if evidence.get("slices") == ["linux"]:
        raise Invalid("a Linux program ran, not the Mac app")
    if evidence["started"] < evidence["launched"] - 0.05:
        raise Invalid("the process was already running before the launch")
    if wanted not in evidence["slices"]:
        raise Invalid(f"the program has no {wanted} part, only {', '.join(evidence['slices'])}")
    if evidence["machine"] != wanted:
        raise Invalid(f"ran as {evidence['machine']}, {wanted} was asked for")
    return evidence
