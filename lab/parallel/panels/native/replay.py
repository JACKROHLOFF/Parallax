#!/usr/bin/env python3
"""replay.py PANELS [FOLDER] [APP] [-w] [-v]: plays every recorded walk through a macOS panel on the program that run.sh built (PANELS), in the recorded order, and counts what came the same.

-w lists the steps that came differently, -v says how.

A way counts as the same when every change that the recorder noted on macOS in the panel (text, value, on, rows, what came, what went, windows, what left the app) came here, and nothing else did.
Not compared, for there is no way to say it here: focus, which window is in front, sizes of the open panel, names of colour profiles, the loupe (whether it was up when the next step came is chance).
Left out: steps where the recorder's letters went into another field than the one it names ("quartzquartz"). Taken from the recording and not tested: how many guesses the dictionary has."""
import collections, colorsys, concurrent.futures, os, re, subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import panel_facts as facts

args = [a for a in sys.argv[1:] if a not in ("-v", "-w")]; loud = "-v" in sys.argv
panels = str(Path(args[0]).resolve()); folder = Path(args[1]) if len(args) > 1 else facts.FARM; only = args[2] if len(args) > 2 else None
KEEP = re.compile(r"^(text|value|on|rows|\+|-|window comes|window goes|outside): ")
WORDS = ["Quartz", "quarts", "quarto", "quartos", "quart", "quarter", "quarters", "quarry"]


PLEASE = "text 'Please select a font.'"
LISTED = re.compile(r"^(?:[+-]: (?:text|button)|(?:rows|value): (?:outline|table)|on: control)|^text '(?!Please select)|^button '(?:Add to|Remove from) Favorites")  # in the font panel: what fonts there are is the machine's own


def told(line):
    """A change of the recording as the player words it, or None when it is not compared"""
    if not KEEP.match(line) or "slider ''" in line or line.startswith("outside: draws") or "button 'pick color'" in line or "under it lies" in line: return None
    line = re.sub(r"colour '[^']*'", "colour", line)
    if m := re.match(r"window comes: (.*?) \((\w+)\)(?: \d+x\d+)?(?:: (.*))?$", line): return (f"window comes: {m[1]}: " + ("" if m[2] in ("NSOpenPanel", "NSSavePanel") or m[3] == f"text '{m[1]}'" else m[3] or "")).rstrip()
    if m := re.match(r"window goes: (.*?) \(\w+\)$", line): return f"window goes: {m[1]}".rstrip()
    return line.rstrip()


def mine(line):
    if "button 'pick color'" in line or "under it lies" in line: return None
    line = re.sub(r"colour '[^']*'", "colour", line)
    if m := re.match(r"outside: asks for a file: (.*)", line): return f"window comes: {m[1]}:"
    return line.rstrip()


def colour_of(ways):
    """The colour that a walk begins with, from what its first sliders say"""
    for way, _, did in ways[1:3]:
        if "Color Sliders" not in way: continue
        fields = [m[1] for d in did if (m := re.match(r"\+: field '(.*)'$", d))]; hexed = next((x for x in fields if re.fullmatch("[0-9A-F]{6}", x)), None)
        if hexed: return "COLOR rgb " + " ".join(str(int(hexed[i:i + 2], 16) / 255) for i in (0, 2, 4))
        if len(fields) == 1 and fields[0].endswith("%"): return f"COLOR white {(int(fields[0][:-1]) / 100) ** (1.8 / 2.2)}"  # the slider counts with gamma 1.8
        if len(fields) == 3 and fields[0].endswith("°"): return "COLOR rgb " + " ".join(map(str, colorsys.hsv_to_rgb(int(fields[0][:-1]) / 360, int(fields[1][:-1]) / 100, int(fields[2][:-1]) / 100)))
    return None


def script(panel, size, holds, ways):
    does = [d for _, _, did in ways for d in did]; first = lambda rx, other=None: next((m[1] for d in does if (m := re.search(rx, d))), other)
    old = {"spelling": size[1] < 250, "substitutions": size[1] < 124}.get(panel, False)
    out = [f"PANEL {panel}", "AGE " + ("old" if old else "now")]
    if panel == "spelling":
        out.append("CLIENT field"); rows = {}
        if "button 'Check grammar'" in holds: out[-1] = "CLIENT whole"
        if first(r"value: button 'Check grammar' = (0)"): out.append("SET grammar 1")
        for way, _, did in ways:
            for d in did:
                if m := re.match(r"rows: table 'suggested corrections' = (\d+)", d):
                    key = "en" if "U.S." in way else "en_CA" if "Canadian" in way else "en_PH" if "Philippine" in way else "auto" if "Guess" in way else None
                    if key: rows.setdefault(key, int(m[1]))
        picked = [m[1] for way, _, did in ways if "table row" in way for d in did if (m := re.match(r"text: field '.*?' = (.*)", d))]
        words = picked + [w for w in WORDS if w not in picked]
        last = rows.get("auto", 0)
        for key in ("auto", "en", "en_CA", "en_PH"): last = rows.get(key, last); out.append(f"GUESS {key} " + ",".join(words[:last]))
        if not any("Learn" in way and any(d.startswith("on: ") for d in did) for way, _, did in ways): out.append("LEARNED")
    if panel == "substitutions":
        out.append("CLIENT " + ("whole" if "button 'Smart Links'" in holds else "field" if "button 'Smart Quotes'" in holds else "none"))
        for name, key in (("Smart Quotes", "quotes"), ("Smart Dashes", "dashes"), ("Text Replacement", "replacement"), ("Smart Links", "links")):
            if first(rf"value: button '{name}' = (\d)") == "0": out.append(f"SET {key} 1")
    if panel == "fonts":  # with a font that this machine has: one from the list where the recording shows typefaces, one outside the list where it says "Please select a font."
        size = next((x[7:-1] for x in holds if re.fullmatch(r"field '\d+'", x)), None)
        out += ["CLIENT whole"] + ([f"FONT {'OpenSymbol' if PLEASE in holds else 'Carlito-Regular'} {size}"] if size else [])
    if panel == "colours":
        out += ["CLIENT whole", f"ALPHA {int(chr(39).join(['text ', 'Opacity', '']) in holds)}"]
        out += [colour_of(ways) or "COLOR white 1", "OPEN"]
        for i, (way, _, _) in enumerate(ways):  # between two walks the application gave the panel its colour again
            if i and way.startswith("tool 'Color Wheel'"): out += filter(None, [colour_of(ways[i:])])
            if way.endswith("[adjustControls:]") or "[adjustControls:] #" in way:  # which field, counted as they stood when they came
                parent, _, leaf = way.rpartition(" / "); m = re.match(r"field '(.*)' \[adjustControls:\](?: #(\d+))?$", leaf)
                came = next((c for w, _, c in reversed(ways[:i]) if w == parent), []); fields = [f[1] for d in came if (f := re.match(r"\+: field '(.*)'$", d))]
                same = [k for k, f in enumerate(fields) if m and f == m[1]]; nth = int(m[2] or 1) - 1 if m else 0
                if nth < len(same): out.append(f"AT {same[nth]}")
            out.append("WAY " + way)
        return out
    return out + ["OPEN"] + ["WAY " + w for w, _, _ in ways]


def about():
    """The About panels: the same name, version, credits and copyright given to the panel as options must come out in macOS's words and order, and, where no credits make it higher, in macOS's size"""
    out = []
    for name, app, seen in facts.recordings(folder):
        for f in ((seen.get("use") or {}).get("explored") or {}).get("functions") or []:
            for d in f.get("did") or []:
                if only in (None, app) and d[0] == "window comes" and "[orderFrontStandardAboutPanel:]" in f["name"].split(" / ")[-1] and d[2] == "NSPanel" and "picture 'application icon'" in d[4]: out.append((app, d[3], [facts.squash(x) for x in d[4]]))
    return list({a: (a, s, h) for a, s, h in out}.values())


def play_about(case):
    app, size, holds = case; t = [x[6:-1] for x in holds if x.startswith("text ")]; m = re.fullmatch(r"(?:Version )?(.*?)(?: \((.*)\))?", t[1])
    lines = ["PANEL about", "AGE now", f"OPTION ApplicationName {t[0]}", f"OPTION ApplicationVersion {m[1]}", f"OPTION Version {m[2] or ''}", f"OPTION Copyright {t[-2] if len(t) > 3 else ''}"] + ([f"CREDITS {t[2]}"] if len(t) > 4 else []) + ["OPEN"]
    with tempfile.TemporaryDirectory() as home: run = subprocess.run(["timeout", "20", "xvfb-run", "-a", panels], input="\n".join(lines) + "\n", text=True, capture_output=True, env={**os.environ, "HOME": home})
    got = next((x.split(" ", 3) for x in run.stdout.splitlines() if x.startswith("OPEN ")), None)
    return app, len(t) > 4, [x for x in holds], got and [x.rstrip() for x in got[3].split("\t")], size[1], got and int(got[2])


def play(story):
    """The walk's lines; a walk that hangs ends after 40 seconds with what it had said"""
    app, panel, size, holds, ways = story
    with tempfile.TemporaryDirectory() as home:
        with open(home + "/said", "w+") as said:
            try: subprocess.run(["timeout", "-k", "2", "40", "xvfb-run", "-a", "-s", "-screen 0 1200x900x24", panels], input="\n".join(script(panel, size, holds, ways)) + "\n", text=True, stdout=said, stderr=subprocess.DEVNULL, env={**os.environ, "HOME": home})
            except OSError as e: print(e)
            said.seek(0); return said.read().splitlines()


def main():
    total = collections.defaultdict(lambda: [0] * 7); wrong = collections.Counter(); steps = collections.Counter(); example = {}
    stories = [s for s in facts.stories(folder) if only in (None, s[0]) and s[1] in ("spelling", "substitutions", "colours", "fonts")]
    with concurrent.futures.ThreadPoolExecutor(min(8, os.cpu_count() or 1)) as pool: said = list(pool.map(play, stories))
    for (app, panel, size, holds, ways), lines in zip(stories, said):
        t = total[panel]; t[0] += 1; answers = []; opened = None
        for line in lines:
            if line.startswith("OPEN "): opened = line.split(" ", 3)
            elif line.startswith("WAY "): answers.append([line[4:], []])
            elif line == "LACKS": answers[-1][1] = None
            elif line.startswith("DID ") and answers and answers[-1][1] is not None: answers[-1][1].extend(filter(None, [mine(line[4:])]))
            elif line.startswith("RAISES"): wrong[f"{panel}: raises {line[7:160]}"] += 1
        names = [re.sub(r"colour '[^']*'", "colour", x) for x in holds if not re.fullmatch(r"text '(Colors|Substitutions|Spelling and Grammar|Fonts)'", x)]
        here = [re.sub(r"colour '[^']*'", "colour", x).rstrip() for x in opened[3].split("\t")] if opened else []
        if panel == "fonts":
            order = lambda x: x.startswith("tool ")  # the recorder met the toolbar after the first three
            names, here = ([x for x in sorted(l, key=order) if not LISTED.match(x)] for l in (names, here))
        if names == here: t[1] += 1
        else: wrong[f"{panel}: opens with {[x for x in here if x not in names]} for {[x for x in names if x not in here]}"] += 1
        for i, (way, how, did) in enumerate(ways):
            if any("quartzquartz" in d for d in did): t[6] += 1; continue
            want = collections.Counter(x for d in did if (x := told(d)) and not (panel == "fonts" and LISTED.match(x))); t[2] += 1; t[4] += sum(want.values())
            got = collections.Counter(x for x in answers[i][1] if not (panel == "fonts" and LISTED.match(x))) if i < len(answers) and answers[i][1] is not None else None
            if got != want: steps[f"{panel}: {way}"] += 1
            if got is None: wrong[f"{panel}: {way}: not there"] += 1; example.setdefault(f"{panel}: {way}: not there", app); continue
            t[5] += sum((want & got).values())
            if want == got: t[3] += 1
            else: key = f"{panel}: {way}: lacks {dict(want - got)} has {dict(got - want)}"; wrong[key] += 1; example.setdefault(key, app)
    for p, (n, o, w, s, c, h, x) in sorted(total.items()): print(f"{p}: {n} walks; openings the same {o} of {n}; ways the same {s} of {w}; changes that came {h} of {c}; left out {x}")
    with concurrent.futures.ThreadPoolExecutor(min(8, os.cpu_count() or 1)) as pool: seen = list(pool.map(play_about, about()))
    same = [x for x in seen if x[3] is not None and x[2] == x[3]]; plain = [x for x in seen if not x[1]]
    print(f"about: {len(seen)} panels; words and order the same {len(same)}; size the same {sum(x[4] == x[5] for x in plain)} of {len(plain)} without credits")
    if loud:
        for app, _, want, got, high, mine_high in seen:
            if want != got or high != mine_high and not _: print("about", app, "lacks", [x[:70] for x in want if x not in (got or [])], "has", [x[:70] for x in got or [] if x not in want], high, mine_high)
    if "-w" in sys.argv:
        for k, n in steps.most_common(): print(n, k)
    if loud:
        for k, n in wrong.most_common(): print(n, k[:420], f"({example.get(k, '')})")


if __name__ == "__main__": main()
