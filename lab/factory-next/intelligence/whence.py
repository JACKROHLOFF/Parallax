#!/usr/bin/env python3
"""whence.py: which line of Darling's own source says this sentence, or holds this method? From what a run says to the file a repair has to go into. Darling's source is open and ours to read;
what no line of it says was said by the application itself (or by a library that it brings).

  whence.py index SOURCE              reads Darling's source tree once (about a minute): LAB/whence.pickle
  whence.py say 'a line of a run'     who says it: file:line and the words as they stand there
  whence.py at '-[NSMenu performActionForItemAtIndex:]'   where a method or a C function is written
  whence.py run RESULTS...            every complaint that nobody makes on macOS (testimony.py), with its line in Darling, or "the application itself"

A place is where to read, not what to change: the cause may lie a layer below."""
import collections, json, os, pickle, re, sys, warnings
from pathlib import Path

HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE)]; sys.dont_write_bytecode = True; warnings.simplefilter("ignore")  # an escape in someone's sentence that Python doesn't know
LAB = Path(os.environ.get("LAB", "/srv/lab")); FILE = Path(os.environ.get("WHENCE") or LAB / "whence.pickle")
KINDS = {".m", ".mm", ".c", ".cpp", ".cc", ".swift", ".h", ".defs"}
OUT = re.compile(r"/(?:tests?|Tests|unittests|test-suite|benchmarks?|examples?|docs?|python|perl|ruby|clang|llvm)/|/swift/(?:stdlib|test|lib)/")
LITERAL = re.compile(r'@?"((?:[^"\\\n]|\\.)*)"'); HOLE = re.compile(r"%[-+ #0]*[\d*]*(?:\.[\d*]+)?(?:\{[^}]*\})?(?:hh|h|ll|l|q|j|z|t|L)?[@a-zA-Z%]|\\\((?:[^()]|\([^()]*\))*\)")
METHOD = re.compile(r"^\s*([-+])\s*(?:\([^)]*\)+\s*)?([A-Za-z_]\w*(?:\s*:\s*(?:\((?:[^()]|\([^()]*\))*\)\s*)?\w+(?:\s*,\s*\.\.\.)?(?:\s+[A-Za-z_]?\w*(?=\s*:))?)*|[A-Za-z_]\w*)\s*(?:__attribute__.*)?\{?\s*$")
FUNCTION = re.compile(r"^(?:[A-Za-z_][\w\s*]*?[\s*])([A-Za-z_]\w*)\s*\([^;]*$"); CLASS = re.compile(r"^\s*@(implementation|interface|protocol|end)\b\s*(\w+)?")
MEMBER = re.compile(r"^(?:[A-Za-z_][\w\s*&:<>,]*[\s*&])?((?:\w+::)+~?\w+)\s*\([^;]*$"); TYPE = re.compile(r"^\s*(?:@\w+(?:\([^)]*\))?\s+)*(?:(?:public|open|internal|package|private|fileprivate|final|indirect|nonisolated)\s+)*(?:class|struct|enum|actor|protocol)\s+([A-Z_]\w*)")
PLAIN = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"'})


def pieces(text):
    """the constant parts of a format, without its holes"""
    text = text.encode("latin-1", "backslashreplace").decode("unicode_escape", "replace") if "\\" in text and not re.search(r"\\\(", text) else text
    return [p for p in HOLE.split(text) if p.strip()]


def selector(text):
    """the name of a method whose head was read, over all its lines"""
    text = re.sub(r"\((?:[^()]|\((?:[^()]|\([^()]*\))*\))*\)", " ", text); names = re.findall(r"([A-Za-z_]\w*)?\s*:", text)
    return "".join(f"{n}:" for n in names) if names else (re.findall(r"[A-Za-z_]\w*", text) or [""])[0]


def read(path, root):
    says, holds, cls, rel = [], [], None, str(path.relative_to(root))
    try: lines = path.read_text(errors="replace").split("\n")
    except OSError: return says, holds
    code = path.suffix in {".m", ".mm"}
    i = 0
    while i < len(lines):
        line = lines[i]
        if m := CLASS.match(line): cls = m[2] if m[1] == "implementation" else None
        elif code and cls and re.match(r"^\s*[-+]\s*(?:\(|[A-Za-z_])", line):
            head, k = line, i
            while "{" not in head and ";" not in head and k - i < 12 and k + 1 < len(lines): k += 1; head += " " + lines[k]
            if "{" in head: holds.append((f"{line.strip()[0]}[{cls} {selector(head.split('{')[0].strip()[1:])}]", i + 1))
        elif path.suffix not in {".h", ".swift"} and (m := FUNCTION.match(line)) and not line.startswith((" ", "\t", "return", "else", "static inline")): holds.append((m[1], i + 1))
        elif path.suffix in {".cpp", ".cc", ".mm"} and not line.startswith((" ", "\t")) and (m := MEMBER.match(line)): holds.append(("::".join(m[1].split("::")[-2:]), i + 1))  # Class::method
        if path.suffix == ".swift" and (m := TYPE.match(line)): holds.append((f"type {m[1]}", i + 1))
        if '"' in line and not line.lstrip().startswith(("#include", "#import", "//", "*")):
            text = line; k = i  # a sentence may run over several lines
            whole = LITERAL.findall(text)
            while whole and k + 1 < len(lines) and re.match(r'^\s*@?"', lines[k + 1]) and re.search(r'"\s*$', lines[k]): k += 1; whole += LITERAL.findall(lines[k])
            joined = "".join(whole) if k > i else None
            for w in ([joined] if joined else whole):
                if len(w) >= 10 and (parts := pieces(w)) and len(max(parts, key=len)) >= 8 and re.search(r"[A-Za-z]{3}", max(parts, key=len)): says.append((w, i + 1))
            i = k
        i += 1
    return [(w, rel, n) for w, n in says], [(h, rel, n) for h, n in holds]


def index(source):
    from concurrent.futures import ProcessPoolExecutor
    root = Path(source).resolve(); files = [Path(at, f) for at, _, names in os.walk(root / "src") for f in names if Path(f).suffix in KINDS and not OUT.search(f"{at}/")]
    says, holds = [], collections.defaultdict(list)
    with ProcessPoolExecutor(3) as pool:
        for s, h in pool.map(read, files, [root] * len(files), chunksize=200):
            says += s
            for name, rel, n in h: holds[name].append((rel, n))
    FILE.write_bytes(pickle.dumps({"root": str(root), "says": [(max(pieces(w), key=len).strip().translate(PLAIN), w, rel, n) for w, rel, n in says], "holds": dict(holds)}))
    print(f"{len(files)} files, {len(says)} sentences, {len(holds)} methods and functions")


class Source:
    def __init__(self):
        d = pickle.loads(FILE.read_bytes()); self.root, self.holds = Path(d["root"]), d["holds"]; self.says = sorted(d["says"], key=lambda x: -len(x[0])); self.seen = {}; self.by = collections.defaultdict(list)
        for n, x in enumerate(self.says):
            if len(x[0]) >= 8: self.by[x[0][:8]].append(n)  # by its first letters, so that a line asks only for what can stand in it

    def say(self, line, most=2):
        """the places that say it, the most telling first: all constant parts have to be there, in order"""
        line = line.translate(PLAIN); found = []
        for key, words, rel, n in (self.says[k] for k in sorted({k for i in range(len(line) - 7) for k in self.by.get(line[i:i + 8], ())})):
            if len(key) < 8 or found and len(key) < 0.6 * len(found[0][0]): break
            if key not in line: continue
            at = 0
            for p in pieces(words):
                at = line.find(p.strip().translate(PLAIN), at)
                if at < 0: break
                at += len(p.strip())
            else: found.append((key, words, rel, n))
            if len(found) >= most: break
        # one short word that happens to be in the line proves nothing: it has to be a third of what was said, or a sentence of its own
        body = re.sub(r"^\d{4}-\S+ \S+ .{1,60}?\[\d+(?::\w+)?\]\s*", "", line)
        return [(words, rel, n) for key, words, rel, n in found if len(key) >= 24 or sum(len(p) for p in pieces(words)) >= len(body) / 3]

    def at(self, name):
        name = re.sub(r"\+0x[0-9a-f]+$", "", name.strip()); name = re.sub(r"\((\w+)\) ", " ", name)  # a category in brackets
        return self.holds.get(name) or self.holds.get(name.lstrip("_")) or self.holds.get("_" + name) or []


def run(folders):
    import testimony
    source, norms, by = Source(), testimony.Norms(), collections.defaultdict(set); line_of = {}
    for folder in folders:
        for app, r in testimony.load(folder).items():
            for s, line in testimony.complaints(testimony.text_of(r), app, norms).items():
                if s[0] != "hollow": by[s].add(app); line_of.setdefault(s, line)
    ours, theirs = [], []
    for s, apps in by.items():
        where = source.say(line_of[s]) if s[0] != "error" else []
        if s[0] == "error":  # who made the error object: the first frames after "by"
            for frame in re.findall(r"(?:by|<) \S+  (\S+ \S+\]|[A-Za-z_]\w*)\+0x", line_of[s])[:3]:
                if w := source.at(frame): where = [(frame, *w[0])]; break
        (ours if where else theirs).append((len(apps), s, where, sorted(apps)))
    print(f"== said by Darling's own code: {len(ours)}")
    for n, s, where, apps in sorted(ours, key=lambda x: (-x[0], x[1])): print(f"{n:3} apps  {s[0]:9} {s[1][:110]}\n              {where[0][1]}:{where[0][2]}   [{', '.join(apps[:4])}]")
    print(f"== by the application itself, or a library it brings: {len(theirs)}")
    return ours, theirs


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["index"] and len(a) == 2: index(a[1])
    elif a[:1] == ["say"] and len(a) == 2: print("\n".join(f"{rel}:{n}  \"{w[:160]}\"" for w, rel, n in Source().say(a[1])) or "nobody in Darling's source: the application itself")
    elif a[:1] == ["at"] and len(a) == 2: print("\n".join(f"{rel}:{n}" for rel, n in Source().at(a[1])) or "not in Darling's source")
    elif a[:1] == ["run"] and len(a) > 1: run(a[1:])
    else: sys.exit(__doc__)
