#!/usr/bin/env python3
"""slice.py MSLC FILE.metal... : one shader function at a time instead of a whole library at once.

An app hands Metal one text with hundreds of functions, and mslc refuses the whole text at the first thing it can't do. So one odd kernel costs an app its GPU, and a survey sees one cause where fifty stand in a row. This tool cuts the text into its declarations, takes for each kernel, vertex or fragment function only what it needs (every declaration whose name it mentions, and theirs in turn), and compiles that alone. It says how many functions compile, and which causes cost the most of them.
What a function needs is found by name alone, so a slice holds rather too much than too little; every declaration keeps its place and its text, so a slice that compiles does what the whole would.
D=NAME[=VALUE],...: macros the app defines (ggml: GGML_METAL_EMBED_LIBRARY)   JOBS=4   SECONDS=20 each   OUT=file.tsv: every function with its state   KEEP=folder for the slices   TOP=12   ONLY=regex of function names"""
import collections, concurrent.futures, os, re, subprocess, sys, tempfile
from pathlib import Path

TOKEN = re.compile(r"""\s+|//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|[A-Za-z_]\w*|\.?\d(?:[\w.]|(?<=[eEpP])[+-])*|\#[^\n]*|::|.""", re.S)
STAGE = {"kernel", "vertex", "fragment"}
OPEN, CLOSE = {"(": ")", "[": "]", "{": "}"}, {")", "]", "}"}


class Part:
    """One declaration: its tokens, the names it gives, the names it mentions"""
    def __init__(self, tokens, inside):
        self.tokens, self.inside = tokens, inside
        words = [t for t in tokens if not t.isspace() and not t.startswith(("//", "/*"))]
        self.words = words; self.mentions = {w for w in words if re.match(r"[A-Za-z_]", w)}
        self.names, self.always, self.entry = set(), False, None
        if not words: return
        if words[0].startswith("#") or words[:2] == ["using", "namespace"]: self.always = True; return
        top, depth, angle = [], 0, 0  # the words outside every bracket
        for i, w in enumerate(words):
            if w in OPEN: top.append(w) if not depth else None; depth += 1
            elif w in CLOSE: depth -= 1; top.append(w) if not depth else None
            elif not depth: top.append(w)
        self.instance = words[0] == "template" and len(words) > 1 and words[1] != "<"
        own = top[:]
        if own[0] == "template" and not self.instance: own = own[self.angles(own, 1):]
        # [[...]] stands in top as "[" "]"
        stage = STAGE & set(own) or {w for a, w in zip(words, words[1:]) if a == "[" and w in STAGE}
        kind = next((w for w in own if w in ("struct", "class", "enum", "union", "typedef", "using", "static_assert")), None)
        call = own.index("(") if "(" in own else -1
        if own[0] == "static_assert": return
        if own[0] == "using" and "=" in own: self.names = {own[1]}
        elif own[0] == "using": self.names = {next((w for w in reversed(own) if re.match(r"\w", w)), "")}
        elif own[0] == "typedef":
            last = [w for w in own if re.match(r"[A-Za-z_]", w)]; self.names = {last[-1]} if last and own[-2] != ")" else set()
            for i, w in enumerate(words):  # typedef void (name)(...), and (*name)
                if w == "(" and re.match(r"[A-Za-z_]", words[i + 1]) and words[i + 2] == ")": self.names.add(words[i + 1]); break
                if w == "(" and words[i + 1] in ("*", "&"): self.names.add(words[i + 2]); break
            if "{" in own: self.names |= self.members(words)
        elif kind in ("struct", "class", "union", "enum") and (call < 0 or own.index(kind) < call and "{" in own[:call]):
            after = [w for w in own[own.index(kind) + 1:] if re.match(r"[A-Za-z_]", w) and w not in ("class", "struct")]
            self.names = set(after[:1]) if after else set()
            if kind == "enum": self.names |= self.members(words)
            tail = own[len(own) - own[::-1].index("}"):] if "}" in own else []; self.names |= {w for w in tail if re.match(r"[A-Za-z_]", w)}
        elif self.instance and call < 0:  # template [[host_name("x")]] kernel some_type name<...>;
            end = self.back(own[:-1]) if own[-2:-1] == [">"] else len(own) - 1
            self.names = {own[end - 1]}
            if stage: host = re.search(r'host_name\s*\(\s*"([^"]+)"', "".join(tokens)); self.entry = host[1] if host else own[end - 1]
        elif call > 0 and "=" not in own[:call]:
            head = own[:call]
            while head and head[-1] == ">": head = head[:self.back(head)]
            name = head[-1] if head else ""
            if "operator" in own[:call + 2]: self.names = {"operator"}; self.always = True  # an operator is used without its name
            else: self.names = {name}
            if stage and (self.instance or own is top or len(own) == len(top)):
                host = re.search(r'host_name\s*\(\s*"([^"]+)"', "".join(tokens)); self.entry = host[1] if host else name
        else:  # variables, also several
            depth = 0; before = ""
            for w in own:
                if w in ("=", ",", ";", "[") and re.match(r"[A-Za-z_]\w*$", before): self.names.add(before)
                before = w

    @staticmethod
    def angles(words, at):
        depth = 0
        for i in range(at, len(words)):
            depth += (words[i] == "<") - (words[i] == ">")
            if not depth: return i + 1
        return len(words)

    @staticmethod
    def back(words):
        depth = 0
        for i in range(len(words) - 1, -1, -1):
            depth += (words[i] == ">") - (words[i] == "<")
            if not depth: return i
        return 0

    @staticmethod
    def members(words):
        return {w for a, w, b in zip(words, words[1:], words[2:]) if a in ("{", ",") and re.match(r"[A-Za-z_]", w) and b in ("=", ",", "}")}


def parts(text):
    """The declarations of a text in their order. Those in a namespace stand alone, with the namespace's name"""
    out, now, spaces, depth, i = [], [], [], 0, 0
    tokens = TOKEN.findall(text)
    def plain(): return [t for t in now if not t.isspace() and not t.startswith(("//", "/*"))]
    while i < len(tokens):
        t = tokens[i]; i += 1
        if not depth:
            if t == "}" and spaces: spaces.pop(); now = []; continue
            if t.startswith("#"): out.append(Part([t], tuple(spaces))); continue
            if t == "{" and (head := plain()) and head[0] == "namespace" or t == "{" and (head := plain()) and head[:2] == ["inline", "namespace"]: spaces.append(head[-1] if head[-1] != "namespace" else ""); now = []; continue
        now.append(t)
        if t in OPEN: depth += 1
        elif t in CLOSE:
            depth -= 1
            if not depth and t == "}":
                head = plain(); body = Part(now, tuple(spaces))
                rest = i
                while rest < len(tokens) and (tokens[rest].isspace() or tokens[rest].startswith(("//", "/*"))): rest += 1
                # a function ends with its body; a struct or a list of values goes on to the ";"
                outside, d = [], 0
                for w in head:
                    d += w in OPEN
                    if d <= 1 and not (d == 1 and w not in OPEN): outside.append(w)
                    d -= w in CLOSE
                first = next((k for k, w in enumerate(outside) if w == "("), None); brace = next((k for k, w in enumerate(outside) if w == "{"), None)
                if first is not None and first < brace and "=" not in [w for w in outside[:brace] if w != "operator"][:first] and head[0] != "typedef": out.append(body); now = []
        elif t == ";" and not depth: out.append(Part(now, tuple(spaces))); now = []
    return [p for p in out if p.words]


def slices(text):
    """{function: text}: what each function of the library needs, and nothing else"""
    all_, home = parts(text), collections.defaultdict(set)
    for i, p in enumerate(all_):
        for n in p.names: home[n].add(i)
    found = {}
    near = [set().union(*(home[m] for m in p.mentions if m in home)) - {i} for i, p in enumerate(all_)]
    for i, p in enumerate(all_): p.library = p.names and p.instance if hasattr(p, "instance") else False
    ways = {}
    for i, p in enumerate(all_):
        if not p.entry: continue
        need, todo = {i}, [i]
        while todo:
            for k in near[todo.pop()]:
                if k not in need and not getattr(all_[k], "instance", False) and not (all_[k].entry): need.add(k); todo.append(k)
        for k, q in enumerate(all_):  # an operator or a directive comes along when all it speaks of is there
            if q.always and (not q.names or near[k] <= need | {k} | {j for j in near[k] if all_[j].always}): need.add(k)
        out, spaces = [], ()
        for k in sorted(need):
            q = all_[k]
            if q.inside != spaces: out.append("}" * len(spaces) + "\n" + "".join(f"namespace {s} {{" for s in q.inside)); spaces = q.inside
            out.append("".join(q.tokens).strip("\n") + "\n")
        found[p.entry] = "".join(out) + "}" * len(spaces) + "\n"
    return found


def said(mslc, text, seconds, keep=None):
    with tempfile.TemporaryDirectory() as d:
        source = Path(keep or d + "/a.metal"); source.write_text(text)
        try: r = subprocess.run([mslc, "-o", d + "/a.spv", str(source)], capture_output=True, text=True, timeout=seconds, errors="replace")
        except subprocess.TimeoutExpired: return "hangs"
        if r.returncode == 0: return "right"
        line = ([l for l in (r.stderr + r.stdout).split("\n") if l.strip()] or ["?"])[0]
        return (f"crash {-r.returncode} " if r.returncode < 0 else "") + re.sub(r"^(?:mslc: )?(?:\S*\.metal:?[\d:]* *)?", "", line)[:240]


def main(mslc, *files):
    macros = [f"-D{m}" for m in os.environ.get("D", "").split(",") if m]; only = re.compile(os.environ.get("ONLY", "")); rows, seconds = [], int(os.environ.get("SECONDS", "20"))
    keep = os.environ.get("KEEP")
    with concurrent.futures.ThreadPoolExecutor(int(os.environ.get("JOBS", "4"))) as pool:
        for f in files:
            whole = subprocess.run([mslc, *macros, "-E", f], capture_output=True, text=True, errors="replace")
            if whole.returncode: rows.append((Path(f).stem, "", whole.stderr.split("\n")[0][:240])); print(f"{Path(f).stem}: {rows[-1][2]}"); continue
            some = {n: t for n, t in slices(whole.stdout).items() if only.search(n)}
            states = list(pool.map(lambda n: said(mslc, some[n], seconds, keep and f"{keep}/{Path(f).stem}-{n}.metal"), some))
            rows += [(Path(f).stem, n, s) for n, s in zip(some, states)]
            print(f"{Path(f).stem}: {sum(s == 'right' for s in states)} of {len(some)} functions compile alone", flush=True)
    causes = collections.Counter(re.sub(r'"[^"]*"|\b\d+\b', "_", s) for _, n, s in rows if s != "right" and n)
    for c, n in causes.most_common(int(os.environ.get("TOP", "12"))): print(f"{n:6} {c}   [{next(f'{f} {e}' for f, e, s in rows if re.sub(chr(34) + '[^' + chr(34) + ']*' + chr(34) + r'|\b\d+\b', '_', s) == c and e)}]")
    if out := os.environ.get("OUT"): Path(out).write_text("text\tfunction\tstate\n" + "".join("\t".join(r) + "\n" for r in rows))


if __name__ == "__main__":
    if len(sys.argv) < 3: sys.exit(__doc__)
    main(*sys.argv[1:])
