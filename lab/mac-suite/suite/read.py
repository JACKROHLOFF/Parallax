"""read.py: what can a person read in this picture? Tesseract over the pixels, so it doesn't matter who drew the text: Cocoa, Qt, Java, a web page, a game or an app's own editor.
words(picture) gives each word with its place; see(text, words) says how much of a text is there. Reading is never perfect (l and 1, 0 and O), so texts are compared by their letters after the
usual mix-ups are made alike, and a word may be broken over two lines. By itself: [HARD=1] read.py PICTURE.png [TEXT] (about 0.7 s for a whole screen)."""
import os, re, subprocess, sys
import numpy as np

ALIKE = str.maketrans({"0": "o", "1": "l", "i": "l", "|": "l", "!": "l", "5": "s", "8": "b", "@": "o", "6": "g", "9": "g", "2": "z", "4": "a"})
SCALE = 2  # 13-point text is too small for it as it is; three times costs more and reads no better


def plain(text):
    """Only letters and digits, those that are easily taken for each other made alike"""
    return re.sub(r"[^a-z0-9\u00c0-\uffff]", "", text.lower().translate(ALIKE))


def tesseract(rows, form, mode, sure):
    """The words in one picture, whose rows are gray or RGB"""
    env = dict(os.environ, OMP_THREAD_LIMIT="1")
    big = subprocess.run(["ffmpeg", "-v", "error", "-f", "rawvideo", "-pix_fmt", form, "-s", f"{rows.shape[1]}x{rows.shape[0]}", "-i", "-", "-vf", f"scale=iw*{SCALE}:ih*{SCALE}:flags=lanczos,format=gray",
                          "-frames:v", "1", "-f", "image2pipe", "-c:v", "pgm", "-"], input=rows.tobytes(), capture_output=True, check=True).stdout
    said = subprocess.run(["tesseract", "-", "-", "--psm", str(mode), "--dpi", "144", "tsv"], input=big, capture_output=True, env=env, check=True).stdout.decode(errors="replace")
    out = []
    for row in said.splitlines()[1:]:
        f = row.split("\t")
        if len(f) == 12 and f[0] == "5" and f[11].strip() and float(f[10]) >= sure:
            out.append({"text": f[11].strip(), "at": [round(int(v) / SCALE) for v in f[6:10]], "line": f"{f[2]}.{f[3]}.{f[4]}"})
    return out


def patches(a, light):
    """Where one colour that isn't light fills a place as large as a button, a badge or a selected row: [x, y, width, height]"""
    q = (a >> 3).astype(np.int32)
    key = (q[..., 0] << 10) | (q[..., 1] << 5) | q[..., 2]
    colours, counts = np.unique(key[light < 190], return_counts=True)
    out = []
    for i in np.argsort(-counts)[:40]:
        if counts[i] < 400:
            break
        mine = key == colours[i]
        ys = np.flatnonzero(mine.sum(1) >= 18)
        for band in np.split(ys, np.flatnonzero(np.diff(ys) > 3) + 1):
            if not 14 <= len(band) <= 70:
                continue
            top, end = band[0], band[-1] + 1
            xs = np.flatnonzero(mine[top:end].sum(0) >= max(3, (end - top) // 4))
            for part in np.split(xs, np.flatnonzero(np.diff(xs) > 14) + 1):
                if len(part) and part[-1] + 1 - part[0] >= 24 and mine[top:end, part[0]:part[-1] + 1].mean() > 0.35:
                    out.append([int(part[0]), int(top), int(part[-1] + 1 - part[0]), int(end - top)])
    return out


def strokes(light, wide=9):
    """(light writing, dark writing), each as dark on white, whatever it stands on. Writing is made of thin strokes, buttons and pictures are not: what disappears when everything thinner than `wide`
    is filled from its surroundings is the writing."""
    def spread(v, larger):  # the largest (or smallest) value in a square of `wide` points around each
        for axis in (0, 1):
            pad = [(0, 0), (0, 0)]
            pad[axis] = (wide // 2, wide // 2)
            v = np.lib.stride_tricks.sliding_window_view(np.pad(v, pad, mode="edge"), wide, axis)
            v = v.max(-1) if larger else v.min(-1)
        return v
    without_light, without_dark = spread(spread(light, False), True), spread(spread(light, True), False)
    return [(255 - np.clip(far * 3, 0, 255)).astype(np.uint8) for far in (light - without_light, without_dark - light)]


def words(picture, sure=25, hard=False):
    """[{"text", "at": [x, y, width, height], "line"}] in the picture's own points. picture: rows of RGB."""
    a = np.asarray(picture)[..., :3].astype(np.uint8)
    if a.shape[0] < 8 or a.shape[1] < 8:
        return []
    out = tesseract(a, "rgb24", 11, sure)
    # Light writing on a coloured button is passed over in a whole screen: such places are read by themselves, as dark writing on white
    light = (a.astype(np.int32) @ np.array([299, 587, 114])) // 1000
    if hard:  # a second look, for what the first one passed over
        for n, some in enumerate(strokes(light)):
            out += [{**w, "line": f"h{n}.{w['line']}"} for w in tesseract(some, "gray", 11, max(sure, 50)) if plain(w["text"]) and not within(out, w["at"], 0)]
    for n, (x, y, w, h) in enumerate([p for p in patches(a, light) if not within(out, p, 0)][:8]):
        inner = light[y + 2:y + h - 2, x + h // 4:x + w - h // 4]  # without the round corners
        if not inner.size:
            continue
        away = np.abs(inner - int(np.median(inner)))
        dark = np.pad(255 - np.clip(away * 255 // max(60, away.max()), 0, 255), 12, constant_values=255).astype(np.uint8)
        for word in tesseract(dark, "gray", 6, max(sure, 50)):
            if plain(word["text"]):
                left, top, wide, high = word["at"]
                out.append({"text": word["text"], "at": [left - 12 + x + h // 4, top - 12 + y + 2, wide, high], "line": f"p{n}.{word['line']}"})
    return out


def near(needle, hay):
    """How much of needle's letters stand in hay, in order and close together: 1.0 is all of it"""
    if not needle:
        return 0.0
    if needle in hay:
        return 1.0
    n, best = len(needle), 0.0
    if n < 4 or not hay:
        return 0.0
    grams = {needle[i:i + 3] for i in range(n - 2)}
    for at in range(0, max(1, len(hay) - n // 2), max(1, n // 4)):
        part = hay[at:at + n + n // 4 + 1]
        best = max(best, len(grams & {part[i:i + 3] for i in range(len(part) - 2)}) / len(grams))
    return best


def see(text, found):
    """How much of a text (0 to 1) can be read in these words"""
    return near(plain(text), plain("".join(w["text"] for w in found)))


def share(text, found, before=()):
    """Of a document's own words (four letters or more, each once): how many can be read now and couldn't before? (share, how many words were asked for)"""
    now, was = plain("".join(w["text"] for w in found)), plain("".join(w["text"] for w in before))
    asked = [w for w in dict.fromkeys(plain(t) for t in re.findall(r"[^\W_]{4,}", text)) if len(w) >= 4 and w not in was]
    return (sum(w in now for w in asked) / len(asked) if asked else 0.0), len(asked)


def within(found, at, by=4):
    """The words whose middle is in this place"""
    x, y, w, h = at
    return [f for f in found if x - by <= f["at"][0] + f["at"][2] / 2 <= x + w + by and y - by <= f["at"][1] + f["at"][3] / 2 <= y + h + by]


def load(file):
    size = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "csv=p=0", file], capture_output=True, text=True, check=True).stdout.strip().split(",")
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", file, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(int(size[1]), int(size[0]), 3)


if __name__ == "__main__":
    got = words(load(sys.argv[1]), hard=bool(os.environ.get("HARD")))
    if len(sys.argv) > 2:
        print(f"{see(sys.argv[2], got):.2f}")
    else:
        lines = {}
        for w in got:
            lines.setdefault(w["line"], []).append(w["text"])
        print("\n".join(" ".join(l) for l in lines.values()))
