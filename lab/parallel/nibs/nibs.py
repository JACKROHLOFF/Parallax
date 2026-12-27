#!/usr/bin/env python3
"""nibs.py: the windows that real apps bring with them as files, opened without the app, on Darling's own AppKit in parallel/bare (TREE and WORK as there) and on genuine macOS by the same program, nibs.m.

    take.py DOWNLOADS NIBS         takes only the window files out of downloaded apps
    nibs.py run NIBS OUT [APP...]  opens every one of them; OUT/APP.txt.  NIBS_PROGRAM=./nibs on a Mac (built with clang -framework AppKit); without it parallel/bare
    nibs.py lost OUT               what doesn't open at all: errors, and apps in which the program ended
    nibs.py design OUT [WORD]      without a Mac: against the places that the files themselves hold, where Interface Builder had put everything (in an older look of macOS now and then)
    nibs.py recorded OUT           the windows' sizes against the recordings of the same apps on genuine macOS
    nibs.py wrong OUT [WORD]       what no macOS would show: controls without a size, outside their window, on top of each other, and not drawn so
    nibs.py compare OUT MACOS [N]  what stands elsewhere, has another size or is missing, by kind of control, the most frequent difference first
"""
import collections, concurrent.futures, json, os, re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
NEAR = 1.0  # points


def files(bundle):
    """each window file once: a nib that is a folder holds several forms of itself, for older systems too"""
    out = []
    for p in sorted([*bundle.rglob("*.nib"), *bundle.rglob("*.storyboardc")]):
        if p.name.startswith("._") or any(x.suffix in (".nib", ".storyboardc") for x in p.relative_to(bundle).parents):
            continue
        if p.is_file() or p.suffix == ".storyboardc":
            out.append(p)
        else:
            forms = sorted(p.glob("keyedobjects-*.nib"), key=lambda f: int(re.sub(r"\D", "", f.stem) or 0))
            new = [f for f in forms if int(re.sub(r"\D", "", f.stem)) >= 101300] or [p / "keyedobjects.nib", *forms]
            out += [f for f in new[:1] if f.exists()]
    return out


def one(app, out):
    bundle = next(app.glob("*.app"), None)
    todo, said, ends, errors = files(bundle) if bundle else [], [], [], []
    while todo:  # a file that ends the program is named, and the others go on
        program = os.environ.get("NIBS_PROGRAM")
        command = [program] if program else [str(HERE.parent / "bare/run.sh"), os.environ["WORK"] + "/t/nibs.o"]
        try:
            r = subprocess.run([*command, str(bundle), str(app / "classes.txt"), *map(str, todo)], capture_output=True, timeout=120, env={**os.environ, "LIMIT": "100", "SOURCE": str(HERE / "nibs.m")})
            text, code = r.stdout.decode("utf-8", "replace"), r.returncode; errors += r.stderr.decode("utf-8", "replace").split("\n")
        except subprocess.TimeoutExpired as e:
            text, code = (e.stdout or b"").decode("utf-8", "replace"), "no end"
        lines, begun = text.split("\n"), sum(x.startswith("BEGIN ") for x in text.split("\n"))
        said += [x.replace(str(app) + "/", "") for x in lines if x and x != "END"]
        if "END" in lines[-2:]:
            break
        ends.append(json.dumps({"ended": str(todo[max(begun, 1) - 1].relative_to(app)), "code": code})); todo = todo[max(begun, 1):]
    (out / f"{app.name}.err").write_text("\n".join(errors) + "\n")
    (out / f"{app.name}.txt").write_text("\n".join(said + ends) + "\n")
    return app.name, len(said), ends


def read(path):
    """[(file, what it said)]"""
    out, name = [], ""
    for line in path.read_text().split("\n"):
        if line.startswith("BEGIN "):
            name = line[6:]
        elif line.startswith("{"):
            d = json.loads(line); out.append((d.get("ended", name), d))
    return out


def run(nibs, out, only):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    apps = [p for p in sorted(Path(nibs).iterdir()) if p.is_dir() and (not only or p.name in only)]
    if not os.environ.get("NIBS_PROGRAM"):
        subprocess.run([str(HERE.parent / "bare/guest.sh"), str(HERE / "nibs.m"), os.environ["WORK"] + "/t/nibs.o"], check=True)
    with concurrent.futures.ThreadPoolExecutor(int(os.environ.get("JOBS", "3"))) as pool:
        for name, n, ends in pool.map(lambda a: one(a, out), apps):
            for e in ends:
                print(name, e)
    lost(out)


def lost(out):
    good, bad = 0, []
    for p in sorted(Path(out).glob("*.txt")):
        for name, d in read(p):
            if "error" in d or "ended" in d:
                bad.append((d.get("error") or f"ends the program ({d['code']})", p.stem, name))
            else:
                good += 1
    print(f"{good} windows and views open, {len(bad)} don't")
    for why, app, name in sorted(bad):
        print(f"{app:20} {Path(name).name:44} {why[:200]}")


def design(out, most=40, word=""):
    """against the places in the files themselves. A window whose content has another size than it was drawn with is left out: everything in it moves."""
    differ, apps, example, seen, windows, right, grown = collections.Counter(), collections.defaultdict(set), collections.defaultdict(list), collections.Counter(), 0, 0, collections.Counter()
    for p in sorted(Path(out).glob("*.txt")):
        for name, d in read(p):
            if "in" not in d or not d["in"]:
                continue
            windows += 1; fine = True
            by = [round(a - b) for a, b in zip(d["size"], d["asked"][2:])]
            if any(by): grown[p.stem] += 1
            for v in d["in"]:
                if "drawn in" not in v or v["kind"] == "view": continue
                seen[v["kind"]] += 1
                delta = tuple(round(a - b) for a, b in zip(v["in"], v["drawn in"]))
                if not any(abs(x) > NEAR for x in delta): continue
                fine = False; how = "size" if max(map(abs, delta[2:])) > NEAR else "place"
                key = (v["kind"], how, *((f"w{delta[2]:+}" if abs(delta[2]) <= 8 else "w" + "-+"[delta[2] > 0] + "..", f"h{delta[3]:+}" if abs(delta[3]) <= 8 else "h" + "-+"[delta[3] > 0] + "..") if how == "size" else ()))
                differ[key] += 1; apps[key].add(p.stem); example[key].append(f"{p.stem} {Path(name).name} {d['what'][:24]}: '{v['text'][:24]}' {v['in']}, drawn {v['drawn in']}")
            right += fine and not any(by)
    print(f"{right} of {windows} windows as drawn; {sum(grown.values())} have another size than drawn ({', '.join(f'{a} {n}' for a, n in grown.most_common(8))})")
    for key, n in differ.most_common(most):
        if word in " ".join(key):
            print(f"{n:5} of {seen[key[0]]:5} in {len(apps[key]):3} apps  {' '.join(key):28} {example[key][0]}" + (("\n" + " " * 26).join(["", *example[key][1:9]]) if word else ""))


def wrong(out, word=""):
    """what no version of macOS would show: a control that has no size left, stands outside its window, or lies on another one, and wasn't drawn so. The same file in several apps counts once."""
    hits, seen, windows, bad = collections.defaultdict(list), set(), 0, 0
    for p in sorted(Path(out).glob("*.txt")):
        for name, d in read(p):
            if not d.get("in"): continue
            same = json.dumps([[v.get("drawn"), v["kind"]] for v in d["in"]])
            if same in seen: continue
            seen.add(same); windows += 1; before = sum(map(len, hits.values()))
            say = lambda how, v, more="": hits[how].append(f"{p.stem} {Path(name).name} {d['what'][:28]}: {v['kind']} '{v['text'][:28]}' {v['at']}, drawn {v['drawn']} {more}")
            vs = [v for v in d["in"] if "drawn" in v and v["kind"] not in ("view", "stack", "scroll view", "split", "box", "tabs", "table")]
            W, H = d["size"]; W0, H0 = d["asked"][2:]
            for v in d["in"]:
                if "drawn" in v and v["kind"] != "view" and min(v["at"][2:]) <= 1 and min(v["drawn"][2:]) > 5: say("no size left", v)
            out_of = lambda r, w, h: r[0] < -3 or r[1] < -3 or r[0] + r[2] > w + 3 or r[1] + r[3] > h + 3
            for v in vs:
                if out_of(v["at"], W, H) and not out_of(v["drawn"], W0, H0) and min(v["at"][2:]) > 1: say("outside", v, f"window {d['size']}")
            on = lambda a, b, k: min(a[k][0] + a[k][2], b[k][0] + b[k][2]) - max(a[k][0], b[k][0]) > 4 and min(a[k][1] + a[k][3], b[k][1] + b[k][3]) - max(a[k][1], b[k][1]) > 4
            for i, a in enumerate(vs):
                for b in vs[i + 1:i + 40]:
                    if on(a, b, "at") and not on(a, b, "drawn"): say("on another", a, f"on {b['kind']} '{b['text'][:20]}' {b['at']}, drawn {b['drawn']}"); break
            bad += sum(map(len, hits.values())) > before
    print(f"{bad} of {windows} different windows show something that can't be")
    for how, all in hits.items():
        if word in how:
            print(f"== {how}: {len(all)}"); print("\n".join("  " + x for x in all[:400 if word else 25]))


def recorded(out):
    """against the open recordings of the same apps on genuine macOS (farm/reference, never a list in BLIND): the size of a window that has the same title or the same texts. The app may have changed its window by then: a hint for one window, a measure over all."""
    import tarfile
    reference, mac, good, all = HERE.parents[1] / "farm/reference", collections.defaultdict(list), 0, 0
    blind = {int(x) for x in re.findall(r"\d+", (reference / "BLIND").read_text().split("#")[0])}
    apps = {p.stem for p in Path(out).glob("*.txt")}
    def walk(o, app):
        if isinstance(o, dict):
            if isinstance(o.get("in"), list) and "at" in o: mac[app].append((o.get("title", ""), [o["at"][2:], [o["at"][2], o["at"][3] - 32], [o["at"][2], o["at"][3] - 28]], [x.get("text", "") for x in o["in"] if x.get("text")]))
            for v in o.values(): walk(v, app)
        elif isinstance(o, list):
            if len(o) >= 4 and o[0] == "window comes" and isinstance(o[3], list): mac[app].append((o[1], [o[3]], o[4] if len(o) > 4 else []))
            else: [walk(v, app) for v in o]
    for f in sorted(reference.glob("unseen-*.tar.xz")):
        if int(re.search(r"unseen-(\d+)", f.name)[1]) in blind: continue
        with tarfile.open(f) as t:
            for m in t:
                app = m.name.split("/")[-1][:-5]
                if m.name.endswith(".json") and app in apps:
                    try: walk(json.load(t.extractfile(m)), app)
                    except ValueError: pass
    for app in sorted(mac):
        for name, d in read(Path(out) / f"{app}.txt"):
            texts, best = {x["text"] for x in d.get("in", []) if len(x["text"]) > 3}, None
            for title, sizes, said in mac[app]:
                same = sum(t in " ".join(map(str, said)) for t in texts)
                if not (same >= 2 and same >= 0.6 * len(texts) or title and title == d.get("title") and title != "Window"): continue
                off = min(max(abs(a - b) for a, b in zip(s, d["size"])) for s in sizes)
                if best is None or off < best[0]: best = off, sizes[-1], same
            if best:
                all += 1; good += best[0] <= 4
                if best[0] > 4: print(f"{app:18} {Path(name).name[:32]:32} {d['what'][:28]:28} here {d['size']}, macOS {best[1]}, drawn {d['asked'][2:]}, {best[2]} of {len(texts)} texts the same")
    print(f"{good} of {all} windows have the size that macOS gave them")


def pairs(here, mac):
    """the controls of both sides, matched by kind and text and order"""
    left = collections.defaultdict(list)
    for i, v in enumerate(here):
        left[v["kind"], v["text"]].append(v)
    for v in mac:
        same = left[v["kind"], v["text"]]
        yield v, same.pop(0) if same else None


INSIDE = {"NSButtonTextField", "NSSegmentItemLabelView"}  # macOS keeps the title of a button or a segment in a small view of its own; Darling draws it. Nobody sees a difference.
LETTERS = {"text", "button", "pop-up", "segments", "field"}  # as wide as their words: the two sides have different fonts


def judge(v, w, high, higher):
    """how W (Darling, in a window HIGHER points high) differs from V (macOS, HIGH): places count from the top, where a person begins to read. "letters": only the width of the words, by a twelfth or 3 points"""
    a, b = v["at"], w["at"]
    top = abs((high - a[1] - a[3]) - (higher - b[1] - b[3]))
    if abs(a[3] - b[3]) > NEAR or abs(a[2] - b[2]) > NEAR:
        words = v["kind"] in LETTERS and v["text"] and abs(a[3] - b[3]) <= NEAR and abs(a[2] - b[2]) <= max(3, a[2] / 12)
        return "letters" if words and top <= NEAR else "size"
    return "place" if top > NEAR or abs(a[0] - b[0]) > NEAR else "same"


def seen(d):
    """what a person sees in a window: no plain views, no inner parts of macOS's controls"""
    titles = {v["text"] for v in d["in"] if v["kind"] == "box"}
    return [v for v in d["in"] if v["kind"] != "view" and not v["class"].startswith("_") and v["class"] not in INSIDE and not (v["class"] == "NSTextField" and "drawn" not in v and v["text"] in titles) and not (v["class"] == "NSButton" and v["text"] in ("search", "cancel") and "drawn" not in v)]


def alike(mac, here):
    """pairs the windows and views of one file, the most alike first. One file holds several, and macOS hands them over in another order each time it is opened"""
    def score(d, h):
        a, b = (collections.Counter((v["kind"], v["text"]) for v in seen(x)) for x in (d, h))
        return (d.get("what") == h.get("what")) + 2 * sum((a & b).values()) / max(1, sum(a.values()) + sum(b.values())), -sum(abs(x - y) for x, y in zip(d["size"], h["size"]))
    found, taken = {}, set()
    for _, i, j in sorted(((score(d, h), -i, -j) for i, d in enumerate(mac) for j, h in enumerate(here)), reverse=True):
        if -i not in found and -j not in taken: found[-i] = here[-j]; taken.add(-j)
    return [(d, found.get(i)) for i, d in enumerate(mac)]


def compare(out, mac, most=40):
    same = letters = whole = windows = right = 0
    differ, apps, example, sizes = collections.Counter(), collections.defaultdict(set), {}, collections.Counter()
    for p in sorted(Path(mac).glob("*.txt")):
        q = Path(out) / p.name
        if not q.exists():
            continue
        ours = collections.defaultdict(list)
        for name, d in read(q):
            if "in" in d: ours[name].append(d)
        theirs = collections.defaultdict(list)
        for name, d in read(p):
            if "in" in d: theirs[name].append(d)
        for name, d, h in ((n, d, h) for n, l in theirs.items() for d, h in alike(l, ours[n])):
            windows += 1
            if not h:
                differ["the whole window", "missing"] += 1; apps["the whole window", "missing"].add(p.stem); example.setdefault(("the whole window", "missing"), f"{p.stem} {Path(name).name}"); continue
            fine = all(abs(a - b) <= NEAR for a, b in zip(d["size"], h["size"]))
            if not fine:
                differ["window", "size"] += 1; apps["window", "size"].add(p.stem); example.setdefault(("window", "size"), f"{p.stem} {Path(name).name}: {h['size']}, macOS {d['size']}")
            for v, w in pairs(h["in"], seen(d)):
                whole += 1
                how = judge(v, w, d["size"][1], h["size"][1]) if w else "missing"
                if how == "same": same += 1; continue
                if how == "letters": letters += 1; continue
                fine = False; key = (v["kind"], how); differ[key] += 1; apps[key].add(p.stem)
                example.setdefault(key, f"{p.stem} {Path(name).name}: '{v['text'][:30]}' {w and w['at']}, macOS {v['at']}")
            right += fine
    print(f"{same} of {whole} controls stand where macOS puts them, {letters} more differ only by the width of their words; {right} of {windows} windows are right in everything")
    for key, n in differ.most_common(most):
        print(f"{n:5} in {len(apps[key]):3} apps  {key[0]:14} {key[1]:8} {example[key]}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["run"] and len(a) > 2: run(a[1], a[2], a[3:])
    elif a[:1] == ["lost"] and len(a) == 2: lost(a[1])
    elif a[:1] == ["design"] and len(a) > 1: design(a[1], *([400, a[2]] if len(a) > 2 else []))
    elif a[:1] == ["recorded"] and len(a) == 2: recorded(a[1])
    elif a[:1] == ["wrong"] and len(a) > 1: wrong(*a[1:3])
    elif a[:1] == ["compare"] and len(a) > 2: compare(a[1], a[2], int(a[3]) if len(a) > 3 else 40)
    else: sys.exit(__doc__)
