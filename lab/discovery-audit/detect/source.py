"""What the detectors read: every method and function of a Darling source tree with its body, what is sent and named in it, and which apps use what. Nothing is built or run.

Source(tree, written) reads once and keeps the result in a cache folder beside the tree's own state, so the second detector costs nothing."""
import collections, hashlib, json, os, pickle, re, sys, tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent)]
import common, waits

SKIP = re.compile(r"/(?:tests?|Tests|testing|examples?|dev-stubs|donors|\.git|build|third_party|gen|bsd/kern|osfmk/(?!ipc)|OpenJDK|openjdk|perl|ruby|python\w*|vim|bash|zsh|openssl\w*|libressl\S*|less|nano|groff|swift/(?:stdlib|lib|utils|benchmark)|llvm\w*|compiler-rt|icu|sqlite|curl|dtrace|WebKit|OpenSwiftUI|dynarmic|dolphin-ppc|fluidsynth)/")
SUFFIX = (".m", ".mm", ".c", ".cpp", ".h", ".s", ".S", ".defs")
METHOD = re.compile(r"^([-+])[ \t]*((?:\((?:[^()]|\((?:[^()]|\([^()]*\))*\))*\)|[^;{()\n]|\n(?![-+@#}]))*?)\{", re.M)
PART = re.compile(r"(\w*)\s*:\s*(\((?:[^()]|\((?:[^()]|\((?:[^()]|\([^()]*\))*\))*\))*\))?\s*(\w+)")
IMPL = re.compile(r"^\s*@implementation\s+(\w+)\s*(\(\s*\w*\s*\))?|^\s*@end\b", re.M)
FUNC = re.compile(r"^(?!static\s+inline|typedef|struct|union|enum|else|if|for|while|switch|return|#|@|[-+])((?:[A-Za-z_][\w \t]*[\w*\s]?[\s*]+)?)\**\s*([A-Za-z_]\w*)[ \t]*\(((?:[^(){};]|\((?:[^()]|\([^()]*\))*\))*)\)\s*(?:__attribute__\s*\(\(.*?\)\)\s*)?\{", re.M)
FORWARD = {"-methodSignatureForSelector:", "-forwardInvocation:", "+methodSignatureForSelector:", "+forwardInvocation:"}  # all that a class has which only logs "Stub called": the factory's class replaces it
Method = collections.namedtuple("Method", "cls name ret params body note path line cat")  # name "-a:b:"; params [(type, name)]; note: comments of the body and right above it
Function = collections.namedtuple("Function", "name ret params body note path line static")


def blank(text, strings=False):
    """Comments (and what stands in strings) become spaces, line numbers stay."""
    def f(m):
        s = m[0]
        if s[0] == '"': return '"' + re.sub(r"[^\n]", "_", s[1:-1]) + '"' if strings else s
        return re.sub(r"[^\n]", " ", s)
    return waits.COMMENT.sub(f, text)


def for64(text):
    """Without the lines that a 64-bit build leaves out (#if 0, the other half of __LP64__): they become empty"""
    out, stack = [], []
    for line in text.split("\n"):
        m = re.match(r"\s*#\s*(ifdef|ifndef|if|elif|else|endif)\b\s*(.*)", line)
        if not m: out.append("" if False in stack else line); continue
        if m[1] in ("ifdef", "ifndef", "if"):
            w = re.sub(r"\s|defined|\(|\)", "", m[2]); lp = w in ("__LP64__", "__LP64__==1"); not_lp = w in ("!__LP64__", "__i386__")
            stack.append((m[1] != "ifndef") if lp else False if not_lp else False if w == "0" and m[1] == "if" else None)
        elif m[1] == "else" and stack: stack[-1] = None if stack[-1] is None else not stack[-1]
        elif m[1] == "elif" and stack: stack[-1] = None
        elif m[1] == "endif" and stack: stack.pop()
        out.append("")
    return "\n".join(out)


def end_of(flat, at):
    """Index behind the brace that closes the one before AT"""
    depth = 1
    for m in re.compile(r"[{}]").finditer(flat, at):
        depth += 1 if m[0] == "{" else -1
        if not depth: return m.start()
    return len(flat)


def params_of(text):
    out, depth, part = [], 0, ""
    for c in text + ",":
        if c == "," and not depth:
            part = part.strip()
            if part and part not in ("void", "..."):
                m = re.search(r"\(\s*[\^*]\s*(\w+)\s*\)", part) or re.search(r"(\w+)\s*(?:\[[^\]]*\])*$", part)
                out.append((part, m[1] if m else ""))
            part = ""; continue
        depth += (c == "(") - (c == ")"); part += c
    return out


def read(job):
    path, name = job
    raw = Path(path).read_text(errors="replace")
    if "__LP64__" in raw or "#if 0" in raw: raw = for64(raw)
    clean = blank(raw); flat = blank(raw, True)
    comments = [(m.start(), m[0]) for m in waits.COMMENT.finditer(raw) if m[0][0] != '"']; methods, functions, whole = [], [], set()
    line = lambda at: raw.count("\n", 0, at) + 1

    def note(a, b):
        got = [t for at, t in comments if a <= at < b]; k = len([1 for at, _ in comments if at < a]) - 1; edge = a
        while k >= 0 and not raw[comments[k][0] + len(comments[k][1]):edge].strip(): got.insert(0, comments[k][1]); edge = comments[k][0]; k -= 1
        return "\n".join(got)
    objc = name.endswith((".m", ".mm"))
    if objc:
        marks = [(m.start(), m[1], bool(m[2])) for m in IMPL.finditer(flat)]; whole = {c for _, c, cat in marks if c and not cat}
        for m in METHOD.finditer(flat):
            cls = next(((c, cat) for at, c, cat in reversed(marks) if at < m.start()), (None, None))
            if not cls[0]: continue
            head = m[2].strip(); ret = re.match(r"\((?:[^()]|\((?:[^()]|\([^()]*\))*\))*\)", head); rest = head[ret.end():] if ret else head
            parts = PART.findall(rest); sel = "".join(p[0] + ":" for p in parts) if parts else re.sub(r"\W.*", "", rest.strip(), flags=re.S)
            if not sel: continue
            z = end_of(flat, m.end()); methods.append(Method(cls[0], m[1] + sel, ret[0][1:-1].strip() if ret else "id", [(p[1][1:-1].strip(), p[2]) for p in parts], clean[m.end():z], note(m.start(), z), name, line(m.start()), cls[1]))
    if name.endswith((".m", ".mm", ".c", ".cpp")):
        for m in FUNC.finditer(flat):
            if m[2] in ("if", "for", "while", "switch", "return", "sizeof", "defined", "main"): continue
            z = end_of(flat, m.end()); functions.append(Function(m[2], m[1].strip(), params_of(re.sub(r"\s+", " ", m[3])), clean[m.end():z], note(m.start(), z), name, line(m.start()), "static" in m[1]))
    words = collections.Counter(re.findall(r"\b[A-Za-z_]\w{2,}\b", clean)) if name.endswith((".m", ".mm", ".c", ".cpp", ".s", ".S")) else {}
    above = re.findall(r"@interface\s+(\w+)\s*(?:<[^>]*>\s*)?:\s*(\w+)", clean) if name.endswith((".h", ".m", ".mm")) else []
    declared = {(m[1], w) for m in re.finditer(r"@(?:interface|implementation)\s+(\w+)((?:(?!@end).)*)", clean, re.S) for w in re.findall(r"@(?:property\b[^;]*?(\w+)\s*;|synthesize\s+(\w+))", m[2]) for w in w if w} if objc or name.endswith(".h") else set()
    macros, uses = {}, collections.defaultdict(set)  # methods that a macro writes, and the classes that use it
    if "#define" in clean or "# define" in clean:
        for m in re.finditer(r"^[ \t]*#[ \t]*define[ \t]+(\w+)((?:[^\n]*\\\n)*[^\n]*)", clean, re.M):
            sels = {h[0] + ("".join(p[0] + ":" for p in PART.findall(h[1])) or h[1].strip()) for h in re.findall(r"([-+])\s*\([^)]*(?:\([^)]*\)[^)]*)*\)\s*(\w[^{;\\]*?)\s*\\?\s*\{", m[2])}; inner = set(re.findall(r"\b[A-Z][A-Z0-9_]{5,}\b", m[2])); words_ = set(re.findall(r"\b[a-z]\w+(?=\s*[:,)])", m[2]))
            if sels or len(inner) > 1: macros[m[1]] = (sels | {"?" + w for w in words_}, inner)
    if objc:
        for m in re.finditer(r"^([A-Z][A-Z0-9_]{5,})\b\s*(\((?:[^()]|\([^()]*\))*\))?", flat, re.M):
            cls = next((n for at, n, _ in reversed(marks) if at < m.start()), None)
            if cls: uses[cls].add(m[1]); declared |= {(cls, w) for w in re.findall(r"\b[a-z]\w+", m[2] or "")}
    return name, methods, functions, whole, (above, macros, dict(uses)), declared, waits.sent(re.sub(r"^[-+]\s*\([^;{]*?(?=[{;])", " ", clean, flags=re.M)) if objc or name.endswith((".c", ".cpp")) else set(), dict(words)


class Source:
    def __init__(self, tree, written=None, cache="/tmp/detect-cache"):
        self.tree, self.written = Path(tree), Path(written) if written else None
        roots = [(self.tree / "src", "src/")] + ([(self.written, "written/")] if self.written else [])
        files = [(str(p), pre + str(p.relative_to(root))) for root, pre in roots for p in root.rglob("*") if p.suffix in SUFFIX and p.is_file() and not SKIP.search("/" + pre + str(p.relative_to(root)))]
        sign = hashlib.sha256(json.dumps([(n, os.stat(p).st_size, int(os.stat(p).st_mtime)) for p, n in sorted(files)]).encode() + Path(__file__).read_bytes()).hexdigest()[:16]
        Path(cache).mkdir(parents=True, exist_ok=True); keep = Path(cache) / f"{sign}.pickle"
        if keep.exists(): got = pickle.loads(keep.read_bytes())
        else:
            got = common.spread(read, files); keep.write_bytes(pickle.dumps(got))
        self.sign, self.files = sign, len(files); self.methods, self.functions, self.sent, self.words, self.whole = [], [], set(), collections.Counter(), set()
        self.above, self.properties, self.macros, self.uses = {}, set(), {}, collections.defaultdict(set)
        self.named = collections.defaultdict(set)  # word: files that name it
        for name, ms, fs, whole, above, declared, sent, words in got:
            self.methods += ms; self.functions += fs; self.sent |= sent
            if name.startswith("src/"): self.whole |= whole
            above, macros, uses = above; self.macros.update(macros)
            for k, v in uses.items(): self.uses[k] |= v
            for a, b in above: self.above.setdefault(a, b)
            self.properties |= declared
            for w, n in words.items(): self.words[w] += n; self.named[w].add(name)
        has = collections.defaultdict(set)
        for m in self.methods:
            if m.path.startswith("src/"): has[m.cls].add(m.name)
        self.placeholders = {c for c, n in has.items() if n <= FORWARD}; self.whole -= self.placeholders
        self.methods = [m for m in self.methods if m.name not in FORWARD or m.cls not in self.placeholders]; hand = {(m.cls, m.name) for m in self.methods if m.path.startswith("src/")}
        self.by = collections.defaultdict(list)
        # the factory's method counts only where no hand wrote one, and not in a class of its own that a hand-written class replaces
        own = {m.path for m in self.methods if m.path.startswith("written/") and not m.cat and m.cls in self.whole}
        both = hand & {(m.cls, m.name) for m in self.methods if m.path.startswith("written/") and m.cat}  # which of the two runs depends on the order of loading: say nothing about these
        self.live = [m for m in self.methods if m.path not in own and (m.cls, m.name) not in both]
        for cls, names in self.uses.items():
            todo, seen = list(names), set()
            while todo:
                n = todo.pop()
                if n in seen or n not in self.macros: continue
                seen.add(n); sels, inner = self.macros[n]; todo += inner; self.properties |= {(cls, s.lstrip("-+?")) for s in sels}
        for m in self.live: self.by[m.cls, m.name].append(m)
        self.below = set()  # methods that a class further down has again
        for cls, name in list(self.by):
            k, seen = self.above.get(cls), {cls}
            while k and k not in seen: seen.add(k); self.below.add((k, name)); k = self.above.get(k)


    def stands_for_others(self, m):
        """An abstract method: a class below it does the work, or it says that one has to"""
        return (m.cls, m.name) in self.below or re.search(r"NSRequestConcrete|NSInvalidAbstract|NSUnimplementedAbstract|abstract", m.body + m.note) is not None

    OURS = re.compile(r"written/|src/external/(?:cocotron|foundation|corefoundation(?!/submodules)|cfnetwork|metal|libkqueue|darlingserver/(?:src|include|duct-tape/src)|xnu/darling|OpenAL|darling-\w+|IOKitTools)/|src/(?!external/|libm/|libc/|copyfile|launchd|libnotify|tools/|libinfo)")

    def ours(self, path):
        """Written for Darling: neither Apple's own published code nor a library from elsewhere"""
        return self.OURS.match(path) is not None

    def by_apple(self, path):
        """Code that Apple gave away works as Apple's: what its comments confess holds for macOS too"""
        return re.match(r"src/(?:libm|libc|libinfo|libmalloc|libsystem_malloc|libplatform|libpthread|copyfile|launchd|libnotify|external/(?:libpthread|libplatform|objc4|libc|Libinfo|configd|security|SmartCard|libdispatch|IOKitUser|libxpc|libxml2|libressl|cctools|dyld|syslog|Heimdal|BerkeleyDB|swift|zlib|ncurses|pcre|libutil|removefile|xar|tcsh|samba))", path) is not None


    def answers(self, cls, name):
        """The class from CLS upwards that has the method, or None"""
        seen = set()
        while cls and cls not in seen:
            seen.add(cls); full = name[1:]; prop = full.rstrip(":"); prop = prop[3].lower() + prop[4:] if re.match(r"set[A-Z]", prop) else prop
            if (cls, name) in self.by or cls in self.placeholders or (cls, prop) in self.properties or (cls, full) in self.properties: return cls
            cls = self.above.get(cls)
        return None


class Use:
    """Which surveyed apps link a symbol or send a selector (compat/demand/needs-*.tar.xz)"""
    def __init__(self, pack=None):
        pack = pack or sorted((common.DEV / "compat/demand").glob("needs-*.tar.xz"))[-1]
        self.sent, self.own, self.links = (collections.defaultdict(set) for _ in range(3)); self.apps = 0
        flat = lambda v: {x for l in v.values() for x in l} if isinstance(v, dict) else set(v or ())
        with tarfile.open(pack) as t:
            for m in t:
                if not m.name.endswith(".json"): continue
                d = json.loads(t.extractfile(m).read()); app = Path(m.name).stem; self.apps += 1
                for s in flat(d.get("sent")): self.sent[s].add(app)
                for s in flat(d.get("own")): self.own[s].add(app)
                for s in flat(d.get("hard")) | flat(d.get("weak")): self.links[s.removeprefix("_")].add(app)

    def symbol(self, name): return self.links.get(name, set())

    def method(self, cls, sel):
        """Apps that link the class and send the message: an upper bound, since the message may go to another class"""
        c = self.links.get("OBJC_CLASS_$_" + cls); s = self.sent.get(sel.lstrip("-+"), set())
        return s & c if c else set()
