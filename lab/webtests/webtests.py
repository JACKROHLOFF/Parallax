#!/usr/bin/env python3
"""Tens of thousands of answers of genuine macOS, without a Mac: WebKit's own tests, with the results that its project publishes for macOS.

WebKit draws with CoreGraphics, CoreText, QuartzCore and Metal, and encrypts with CommonCrypto. A test that passes there and not here
points at one of these in Darling, not at WebKit: that is the same source, and the tests are of the version that Darling ships (VERSION).

    webtests.py fetch [AREA...]            get the tests (WebKit's LayoutTests from GitHub, only these areas and what they need)
    webtests.py run TAG PARTS [AREA...]    JOBS sandboxes at once (3); EVERY=10 takes each tenth test; ONLY=pattern in the path
    webtests.py report TAG [OLD]           by area; what macOS passes and Darling doesn't, by message; against an older run
    webtests.py why TAG TEXT               the parts of the tests with TEXT in their path
    webtests.py pictures TAG TEXT          where the pictures of these pages are

AREA is a directory below web-platform-tests, such as html/canvas/element or css/css-images. Nothing of the tests is kept in the
repository: WebKit's (BSD) and web-platform-tests' (BSD) files stay in $LAB/apps/webtests.
"""
import collections
import json
import os
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LAB = Path(os.environ.get("LAB", "/srv/lab"))
HERE = Path(__file__).resolve().parent
HOME = LAB / "apps/webtests"
WEBKIT = HOME / "webkit"
LAYOUT = WEBKIT / "LayoutTests"
WPT = "imported/w3c/web-platform-tests"
RESULTS = LAB / "webtests"
AREAS = ("html/canvas/element css/css-backgrounds css/css-borders css/css-images css/css-masking css/css-transforms css/css-text-decor css/css-fonts "
         "css/css-color css/css-writing-modes css/compositing css/filter-effects WebCryptoAPI svg").split()
NEEDED = ("resources common fonts images css/support css/reference css/resources html/canvas/resources web-animations/testcommon.js web-animations/resources").split()
EXPECTATIONS = ["TestExpectations", "platform/mac/TestExpectations", "platform/mac-wk2/TestExpectations"]
VERSION = "WebKit-7624.1.16.11.4"  # what Darling ships: Configurations/Version.xcconfig of darlinghq/darling-webkit says it
# Darling's WebKit is built without these, so what needs them says nothing about the libraries below it
LEFT_OUT = re.compile(r"<video|<audio|poster=|HTMLVideoElement|/common/media.js|display-p3|beginLayer|\.filter = ", re.I)
# Features that are off in the macOS of the same version, too: WebKit publishes answers of a test program that switches them on
# (UnifiedWebPreferences.yaml: status preview or testable, default false).
NOT_ON_MAC = re.compile(r"/svg/path/property/|/corner-shape|font-variant-emoji")
# A page is painted for its picture, as for printing, not composited: what the compositor does isn't in it. These are photographed in the window.
COMPOSITED = re.compile(r"backface-visibility|perspective|preserve-3d|matrix3d|rotate[XY3]|scale(3d|Z)|translateZ|translate3d|will-change|backdrop-filter|mix-blend-mode|@keyframes|\.animate\(", re.I)
NEARLY = 3  # of 255: a rounding that nobody sees; counted apart
PAGE = r"\.(html|htm|xht|xhtml|svg)$"


def git(*words, **more):
    return subprocess.run(["git", "-C", str(WEBKIT), *words], check=True, **more)


def fetch(areas):
    if not WEBKIT.is_dir():
        HOME.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "clone", "-q", "--filter=blob:none", "--no-checkout", "--depth", "1", "--branch", VERSION, "https://github.com/WebKit/WebKit.git", str(WEBKIT)], check=True)
        git("sparse-checkout", "init", "--no-cone")
    listed = WEBKIT / ".git/info/sparse-checkout"
    have = set(listed.read_text().split()) if listed.exists() else set()
    want = {f"/LayoutTests/{e}" for e in EXPECTATIONS} | {"/LayoutTests/resources/"} | {f"/LayoutTests/{WPT}/{a}" + ("" if a.endswith(".js") else "/") for a in [*NEEDED, *areas]}
    git("sparse-checkout", "set", "--no-cone", "--stdin", input="\n".join(sorted(want | {h for h in have if h.startswith("/LayoutTests/")})) + "\n", text=True)
    git("checkout", "-q", VERSION)


def expectations():
    """What the project says about single tests on macOS: skipped ones, and those that fail there too."""
    known = {}
    for name in EXPECTATIONS:
        if (LAYOUT / name).exists():
            for line in (LAYOUT / name).read_text(errors="replace").splitlines():
                m = re.match(r"(?:webkit\.org/b/\d+\s+)*(?:\[([^\]]*)\]\s+)?([\w./+-]+)\s*\[([^\]]*)\]", line.split("#")[0].strip())
                if m and not re.search(r"\b(Sequoia|Sonoma|Ventura|Monterey|Debug|x86_64)\b", m[1] or ""):
                    known[m[2].rstrip("/")] = m[3].split()
    return known


def tests(areas):
    known, found = expectations(), []

    def said(path):
        while path:
            if path in known:
                return known[path]
            path = path.rpartition("/")[0]
        return []

    for area in areas:
        for p in sorted((LAYOUT / WPT / area).rglob("*")):
            m = re.search(PAGE, p.name)
            if not m or "-expected" in p.name or "/support/" in str(p) or "/resources/" in str(p) or " " in str(p):
                continue
            path, stem = str(p.relative_to(LAYOUT)), str(p)[:m.start() - len(p.name)]
            words = said(path)
            if "Skip" in words or "WontFix" in words or "Timeout" in words:
                continue
            text = p.read_text(errors="replace")
            if LEFT_OUT.search(text) or NOT_ON_MAC.search(path):
                continue
            for kind, end in (("R", "-expected"), ("R!", "-expected-mismatch")):
                other = next((Path(stem + end + e) for e in (".html", ".htm", ".xht", ".xhtml", ".svg") if Path(stem + end + e).exists()), None)
                if other:
                    if not {"ImageOnlyFailure", "Failure"} & set(words):
                        seen = COMPOSITED.search(text) or COMPOSITED.search(other.read_text(errors="replace"))
                        found.append((kind.replace("R", "W") if seen else kind, path, str(other.relative_to(LAYOUT))))
                    break
            else:
                if Path(stem + "-expected.txt").exists() and "testharness.js" in text:
                    found.append(("H", path))
    return found


def expected_parts(path):
    text = Path(re.sub(PAGE, "", str(LAYOUT / path)) + "-expected.txt").read_text(errors="replace")
    parts = {}
    for line in text.splitlines():
        if m := re.match(r"(PASS|FAIL|TIMEOUT|NOTRUN|PRECONDITION_FAILED) (.*)", line):
            parts[re.sub(r"\s+", " ", m[2]).strip()] = m[1]
    return parts


def fuzzy(path):
    """How far the pictures may differ: what the test itself says, as web-platform-tests define it."""
    m = re.search(r"""name=["']?fuzzy["']?\s+content=["']?([^"'>]*)""", (LAYOUT / path).read_text(errors="replace"))
    if not m:
        return 0, 0
    numbers = re.findall(r"(?:(\d+)-)?(\d+)", m[1].rpartition(":")[2])
    return (int(numbers[0][1]), int(numbers[1][1])) if len(numbers) >= 2 else (0, 0)


def build():
    work = HOME / "work"
    work.mkdir(parents=True, exist_ok=True)
    program, source = work / "webrunner", HERE / "webrunner.m"
    if not program.exists() or program.stat().st_mtime < source.stat().st_mtime:
        subprocess.run(["bash", str(LAB / "suite/guest_build.sh"), os.environ.get("ARCH", "x86_64"), str(program), "26.0", str(source)], check=True, cwd=LAB)
    for name in ("web_run.sh", "web_run.py"):
        shutil.copy(HERE.parent / "mac-suite/suite" / name, LAB / "suite" / name)
    subprocess.run(["chmod", "-R", "a+rX", str(HOME)], check=True)
    return work


def run(tag, parts, areas):
    chosen = [t for t in tests(areas) if re.search(os.environ.get("ONLY", ""), t[1])][::int(os.environ.get("EVERY", "1"))]
    work, out, jobs = build(), RESULTS / tag, int(os.environ.get("JOBS", "3"))
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    size = max(20, min(400, len(chosen) // jobs + 1))
    pieces = [chosen[i:i + size] for i in range(0, len(chosen), size)]
    print(f"{len(chosen)} tests in {len(pieces)} pieces", flush=True)

    def piece(i):
        name = f"{tag}-{i}"
        (work / name).write_text("\n".join(" ".join(t) for t in pieces[i]) + "\n")
        (work / name).chmod(0o644)
        folder = LAB / f"runs/web-{name}"
        shutil.rmtree(folder, ignore_errors=True)
        limit = 120 + 13 * len(pieces[i])
        with_these = {"MACLAB_RUN": str(folder), "MACLAB_PARTS": str(parts), "BUILD": os.environ.get("BUILD", str(LAB / "builds/all95-lab")), "LIMIT": str(limit)}
        with_these["SCREEN_SCALE"] = os.environ.get("SCREEN_SCALE", "1")  # as where the published pictures were made
        begin = time.monotonic()
        subprocess.run([str(HERE.parent / "cloud/as-lab.sh"), "env", *(f"{k}={v}" for k, v in with_these.items()), "suite/web_piece.sh", name, str(out)], cwd=LAB, capture_output=True)
        (work / name).unlink()
        print(f"piece {i} of {len(pieces)}: {time.monotonic() - begin:.0f} s", flush=True)

    shutil.copy(HERE.parent / "mac-suite/suite/web_piece.sh", LAB / "suite/web_piece.sh")
    out.chmod(0o777)
    with ThreadPoolExecutor(jobs) as pool:
        list(pool.map(piece, range(len(pieces))))
    judge(tag)
    report(tag)


def judge(tag):
    """One line per part: path, part, verdict (ok, GAP: macOS passes and Darling doesn't, nearly: a picture off by a rounding, both fail, better), message."""
    rows, times, seen = [], {}, set()
    for said in sorted((RESULTS / tag).glob("*.said")):
        path, parts, picture = None, [], None
        for line in said.read_text(errors="replace").splitlines():
            word, _, rest = line.partition(" ")
            if word == "TEST":
                path, parts, picture, harness = rest, [], None, ""
            elif word == "SUB":
                state, _, more = rest.partition(" ")
                name, _, message = more.partition("\t")
                parts.append((name, int(state), message))
            elif word == "HARNESS":
                harness = rest
            elif word in ("SAME", "DIFFERS"):
                picture = (word, *rest.split())
            elif word in ("END", "LOST") and path and path not in seen:
                seen.add(path)
                times[path] = int(rest) if word == "END" else None
                if picture:
                    most, pixels = fuzzy(path)
                    beside = {p.name[len(re.sub(PAGE, "", Path(path).name)):].partition(".")[0] for p in (LAYOUT / path).parent.glob(re.sub(PAGE, "", Path(path).name) + "-expected*")}
                    mismatch = "-expected" not in beside  # with both, the page is compared with the one that it must equal, as in tests_of
                    same = int(picture[1]) <= most and int(picture[2]) <= pixels or int(picture[2]) == 0
                    nearly = not mismatch and not same and int(picture[1]) <= NEARLY
                    rows.append((path, "", "ok" if same != mismatch else "nearly" if nearly else "GAP", ("empty; " if "plain" in picture else "") + ("must differ" if mismatch else f"differs by up to {picture[1]} in {picture[2]} pixels")))
                    continue
                want = expected_parts(path) if Path(re.sub(PAGE, "", str(LAYOUT / path)) + "-expected.txt").exists() else {}
                if word == "LOST":
                    rows.append((path, "", "GAP", "LOST " + rest))
                    continue
                for name, state, message in parts:
                    flat = re.sub(r"\s+", " ", name).strip()
                    # a line of a part that fails has its message behind the name
                    genuine = want.get(flat) or next((v for n, v in want.items() if v != "PASS" and n.startswith(flat)), None)
                    verdict = "ok" if state == 0 and genuine != "FAIL" else "better" if state == 0 else "GAP" if genuine == "PASS" else "both fail" if genuine else "not in the answers"
                    rows.append((path, name, verdict, message))
                if not parts:
                    rows.append((path, "", "GAP" if "PASS" in want.values() else "both fail", "no parts: " + harness))
    (RESULTS / tag / "results.tsv").write_text("".join("\t".join(r) + "\n" for r in rows))
    (RESULTS / tag / "times.json").write_text(json.dumps(times))


def results(tag):
    return [tuple((line.split("\t") + ["", ""])[:4]) for line in (RESULTS / tag / "results.tsv").read_text().splitlines()]


def area_of(path):
    return "/".join(path.removeprefix(WPT + "/").split("/")[:3 if "html/" in path else 2])


def cause(message):
    message = re.sub(r"\(at [^)]*\)", "", message)
    message = re.sub(r"[-+]?\d+(\.\d+)?", "N", message)
    return message[:110]


def report(tag, old=None):
    rows = results(tag)
    by = collections.defaultdict(collections.Counter)
    for path, _, verdict, _ in rows:
        by[area_of(path)][verdict] += 1
    total = collections.Counter(v for _, _, v, _ in rows)
    for area, c in sorted(by.items(), key=lambda a: -a[1]["GAP"]):
        judged = c["ok"] + c["better"] + c["nearly"] + c["GAP"]
        print(f"{100 * (judged - c['GAP']) / max(judged, 1):5.1f} %  {area}: {c['GAP']} gaps of {judged}")
    judged = total["ok"] + total["better"] + total["nearly"] + total["GAP"]
    print(f"{100 * (judged - total['GAP']) / max(judged, 1):5.1f} %  of what genuine macOS passes: {total['GAP']} gaps of {judged} parts; off by a rounding: {total['nearly']}; fails on both: {total['both fail']}")
    tests_of = collections.defaultdict(set)
    for path, _, verdict, message in rows:
        if verdict == "GAP":
            tests_of[cause(message)].add(path)
    for message, paths in sorted(tests_of.items(), key=lambda m: -len(m[1]))[:int(os.environ.get("TOP", "40"))]:
        print(f"{len(paths):5}  {message}   e.g. {sorted(paths)[0].removeprefix(WPT + '/')}")
    if old:
        before = {(p, n): v for p, n, v, _ in results(old)}
        worse = [(p, n, m) for p, n, v, m in rows if v == "GAP" and before.get((p, n)) in ("ok", "better")]
        better = sum(1 for p, n, v, _ in rows if v in ("ok", "better") and before.get((p, n)) == "GAP")
        print(f"against {old}: {better} better, {len(worse)} worse")
        for p, n, m in worse[:40]:
            print("  WORSE", p.removeprefix(WPT + "/"), n[:60], m[:120])


def why(tag, text):
    for path, name, verdict, message in results(tag):
        if text in path and verdict != "ok":
            print(f"{verdict:9} {path.removeprefix(WPT + '/')}  {name[:90]}  {message[:200]}")


def pictures(tag, text):
    for p in sorted((RESULTS / tag / "pictures").glob("*.png")):
        if text in p.name.replace("+", "/"):
            print(p)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    word, rest = sys.argv[1], sys.argv[2:]
    if word == "fetch":
        fetch(rest or AREAS)
    elif word == "run":
        run(rest[0], Path(rest[1]).resolve(), rest[2:] or AREAS)
    elif word in ("judge", "report", "why", "pictures"):
        globals()[word](*rest)
    else:
        sys.exit(__doc__)
