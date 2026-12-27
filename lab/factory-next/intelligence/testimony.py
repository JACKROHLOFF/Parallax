#!/usr/bin/env python3
"""testimony.py: what does an app complain of in Darling that nobody complains of on genuine macOS? No experiment, no forced answer: only what the runs say in words.

  testimony.py norms                  testimony.json.xz: what 620 open runs on macOS say, and in how many apps (lists in farm/reference/BLIND are never opened)
  testimony.py test RESULTS           does a complaint tell which function is wrong? Known apps, judged by macOS; macOS's run of the app itself isn't used to call something new
  testimony.py app RESULT.json        one app: its complaints in order, the seldom ones, and what it was doing
  testimony.py rank RESULTS...        over all apps: which complaint is heard in most of them

A complaint is a lead, not a cause: what causes it is said only by an experiment (onward.py) or a repair."""
import collections, json, lzma, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; DEV = HERE.parent.parent; sys.path[:0] = [str(HERE), str(DEV / "farm")]; sys.dont_write_bytecode = True
FILE = HERE / "testimony.json.xz"
COMPLAINT = re.compile(r"\b(errors?|fail\w*|unable|cannot|can't|can not|couldn't|could not|not found|invalid|unrecognized|missing|unsupported|not supported|not implemented|no such|assert\w*|exception|fatal|lacks|undefined|denied|panic|unexpected\w*|illegal|not legal|doesn't|does not|didn't|unknown|refus\w*|bad|broken)\b", re.I)
STACK = re.compile(r'^\s*(?:"?\d+\s+\S.*0x[0-9a-f]{6,}|\S.*\+0x[0-9a-f]+\s*$|[)(]\s*$|\S+  0x[0-9a-f]+\s*$)|^(?:registers|top of the stack|at \S+  |selector )|^\s*\?  0x')
SKIP = re.compile(r"^(?:dyld: not using closures|\[started again\]|WITNESS (?:step|does|ready|web|opened|stall|stuck|told|fault told))")
LAB = re.compile(r"Wayland|DMA-BUF|wl_|xkb|EGL|MESA|vulkan|lavapipe|llvmpipe|-1009|NSURLErrorDomain|kCFErrorDomainCFNetwork|dserver|darlingserver", re.I)  # says something about the lab (no screen, no network, no graphics card), nothing about the system


def template(text, app=""):
    text = re.sub(r"^\d{4}-\d\d-\d\d[ T][\d:.]+\S*\s+(?:.{1,60}?\[\d+(?::\w+)?\]\s*)?", "", text.strip())
    text = re.sub(r"[0-9A-Fa-f]{8}-(?:[0-9A-Fa-f]{4}-){3}[0-9A-Fa-f]{12}", "#", text); text = re.sub(r"(?:file://)?(?:~|/(?:Users|Applications|private|var|tmp|System|Library|usr|Volumes))/[^\s'\",)>]*", "PATH", text)
    if len(app) > 3: text = re.sub(re.escape(app), "APP", text, flags=re.I)
    text = re.sub(r"\b0x[0-9a-fA-F]*", "#", text); text = re.sub(r"(?<![A-Za-z_])-?\d[\d.,]*", "#", text)
    return re.sub(r"\s+", " ", text)[:170]


def said(line, app=""):
    """(kind, what) of a line of a run, or None for one that says nothing of the kind"""
    if not line.strip() or SKIP.match(line) or STACK.search(line) or LAB.search(line): return None
    if line.startswith("WITNESS "):
        head, _, rest = line[8:].partition(" ")
        if head == "exception": return "exception", template(rest, app)
        if head == "error": return "error", " ".join(rest.split()[:2])
        if head == "hollow": return "hollow", rest.strip()
        if head == "log": return "log", template(re.sub(r"^(?:fault|error|default|info|debug) by ", "", rest), app)
        return None
    text = template(line, app)
    return ("words", text) if COMPLAINT.search(text) and len(text) > 8 else None


def text_of(run): log = run.get("log"); return log if isinstance(log, str) else "\n".join(map(str, log or []))


def make():
    import against
    by, n = collections.defaultdict(set), 0
    for app, run in against.genuine().items():
        n += bool(text_of(run))
        for line in text_of(run).split("\n"):
            if s := said(line, app): by["\t".join(s)].add(app)
    FILE.write_bytes(lzma.compress(json.dumps({"apps": n, "by": {k: sorted(v) for k, v in by.items()}}, separators=(",", ":")).encode()))
    print(f"{n} apps that say something, {len(by)} different complaints; {collections.Counter(k.split(chr(9))[0] for k in by)}; {FILE.stat().st_size / 1e3:.0f} KB")


class Norms:
    def __init__(self): d = json.loads(lzma.decompress(FILE.read_bytes())); self.apps, self.by = d["apps"], {k: set(v) for k, v in d["by"].items()}

    def heard(self, s, without=""): return len(self.by.get("\t".join(s), set()) - {without})


def complaints(text, app, norms, most=0):
    """what is said here and by at most so many other apps on macOS, each once, in order"""
    out = {}
    for line in text.split("\n"):
        if (s := said(line, app)) and s not in out and norms.heard(s, app) <= most: out[s] = line
    return out


def load(folder): return {json.loads(f.read_text())["app"]: json.loads(f.read_text()) for f in sorted(Path(folder).glob("*.json"))}


def test(folder):
    import against, functions
    there, norms = against.genuine(), Norms(); rows = []
    for app, here in load(folder).items():
        if app not in there: continue
        said_during = functions.cut(here.get("log")); result = functions.compare(there[app], here)
        for line in result[0] if isinstance(result, tuple) else result:
            if not line.get("ours") or line["verdict"] == "quiet on macOS": continue
            kinds = {k for k, _ in complaints(said_during.get(line["ours"], ""), app, norms)}
            rows.append((app, line["verdict"], kinds))
    wrong = lambda some: sum(v != "same" for _, v, _ in some)
    share = lambda some: f"{wrong(some):4} of {len(some):4} wrong ({100 * wrong(some) / max(len(some), 1):5.1f} %) in {len({a for a, _, _ in some}):2} apps"
    print(f"{len(rows)} functions that do something on macOS and could be tried here: {share(rows)}")
    quiet = [r for r in rows if not r[2]]; print(f"  no complaint                {share(quiet)}")
    for k in ("exception", "error", "log", "words", "hollow"): print(f"  {k:12} heard          {share([r for r in rows if k in r[2]])}")
    fair = [r for r in rows if r[2] & {"error", "log", "words"} and "exception" not in r[2]]
    a, b = wrong(fair) / max(len(fair), 1), wrong(quiet) / max(len(quiet), 1)
    print(f"THE TEST error, log or words, no exception: {share(fair)}; {a / max(b, 1e-9):.2f} times those without a complaint -> " + ("PASSED" if a >= 0.75 and a >= 1.4 * b and len({x[0] for x in fair}) >= 10 else "FAILED"))


def one(path):
    run, norms = json.loads(Path(path).read_text()), Norms(); app, doing, last = run["app"], "", None; shown = set()
    for line in text_of(run).split("\n"):
        if line.startswith("WITNESS does "): doing = line[13:]
        s = said(line, app)
        if not s or s in shown or s[0] == "hollow" or norms.heard(s) > 0: continue
        shown.add(s)
        if doing != last: print(f"during {doing[:150] or 'the start'}"); last = doing
        print(f"   {s[0]:9} {s[1]}")


def rank(folders, most=40):
    norms, by = Norms(), collections.defaultdict(set)
    for folder in folders:
        for app, run in load(folder).items():
            for s in complaints(text_of(run), app, norms): by[s].add(app)
    for kinds in (("exception",), ("error",), ("log", "words"), ("hollow",)):
        some = sorted(((s, a) for s, a in by.items() if s[0] in kinds), key=lambda x: -len(x[1])); print(f"== {' and '.join(kinds)}: {len(some)} that nobody says on macOS")
        for s, apps in some[:most if kinds != ("hollow",) else 25]: print(f"{len(apps):3} apps  {s[1]}   [{', '.join(sorted(apps)[:5])}]")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["norms"]: make()
    elif a[:1] == ["test"] and len(a) == 2: test(a[1])
    elif a[:1] == ["app"] and len(a) == 2: one(a[1])
    elif a[:1] == ["rank"] and len(a) > 1: rank(a[1:])
    else: sys.exit(__doc__)
