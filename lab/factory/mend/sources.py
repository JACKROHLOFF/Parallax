"""sources.py: Darling's Objective-C sources as data: which class has which method where, what a getter gives back, where an object is set up. mend.py changes the sources by it.
Only what is written in one of a few plain ways is understood; everything else is left to people."""
import re
from pathlib import Path

NAME = r"[A-Za-z_]\w*"
METHOD = re.compile(r"^([-+])[ \t]*(\((?:[^()]|\([^()]*\))*\))?\s*((?:" + NAME + r"\s*:\s*(?:\((?:[^()]|\((?:[^()]|\([^()]*\))*\))*\))?\s*" + NAME + r"\s*)+(?:,\s*\.\.\.\s*)?|" + NAME + r"\s*)(?:;\s*)?\{", re.M)
LVALUE = r"(?:NS_EXTRA\(\s*\w+\s*,\s*self\s*\)\s*->\s*\w+|self\s*->\s*_?\w+|_\w+)(?:\.\w+)*"


def blank(text, strings=True):
    """The text with its comments (and strings) as spaces: every place stays where it is"""
    keep = lambda m: m[0] if not strings and m[0][0] in "\"'" else re.sub(r"[^\n]", " ", m[0]) if m[0][0] == "/" else m[0][0] + re.sub(r"[^\n]", " ", m[0][1:-1]) + m[0][-1]
    return re.sub(r"/\*.*?\*/|//[^\n]*|\"(?:\\.|[^\"\\\n])*\"|'(?:\\.|[^'\\\n])+'", keep, text, flags=re.S)


def closing(text, at):
    """The place of the brace that closes the one at AT"""
    depth = 0
    for m in re.compile(r"[{}]").finditer(text, at):
        depth += 1 if m[0] == "{" else -1
        if not depth: return m.start()
    return -1


class Method:
    def __init__(self, file, cls, sign, sel, type, start, body, end, args): self.file, self.cls, self.sign, self.sel, self.type, self.start, self.body, self.end, self.args = file, cls, sign, sel, type, start, body, end, args  # body: behind the {, end: the }

    def __repr__(self): return f"{self.sign}[{self.cls} {self.sel}] {self.file.name}:{self.file.line(self.start)}"

    @property
    def text(self): return self.file.clean[self.body:self.end]

    @property
    def raw(self): return self.file.text[self.body:self.end]


class File:
    def __init__(self, path, text):
        self.path, self.text, self.clean, self.name = path, text, blank(text), path.name
        self.bare = None

    def line(self, at): return self.text.count("\n", 0, at) + 1


class Code:
    def __init__(self, folders, skip=re.compile(r"/tests?/|/build/")):
        self.files, self.methods, self.up, self.made, self.parts, self.interfaces = {}, {}, {}, {}, {}, {}
        for folder in map(Path, folders):
            for p in sorted(folder.rglob("*")):
                if p.suffix not in (".m", ".mm", ".h") or skip.search(str(p)) or not p.is_file(): continue
                f = File(p, p.read_text(errors="surrogateescape"))
                self.files[p] = f
                for m in re.finditer(r"^@interface\s+(\w+)\s*:\s*(\w+)", f.clean, re.M):
                    self.up.setdefault(m[1], m[2])
                    self.interfaces.setdefault(m[1], (f, m.start()))
                if p.suffix == ".h": continue
                for part in re.finditer(r"^@implementation\s+(\w+)\s*(\(\s*\w*\s*\))?(.*?)^@end", f.clean, re.S | re.M):
                    if not part[2]: self.parts.setdefault(part[1], (f, part.start(3), part.end(3)))
                    self.inside(f, part[1], part.start(3), part.end(3))

    def inside(self, f, cls, a, b):
        at = a
        while m := METHOD.search(f.clean, at, b):
            end = closing(f.clean, m.end() - 1)
            if end < 0 or end > b: break
            bare = re.sub(r"\((?:[^()]|\((?:[^()]|\([^()]*\))*\))*\)", "", m[3])
            names = re.findall(r"(\w+)\s*:", bare)
            sel = "".join(n + ":" for n in names) if names else m[3].strip()
            self.methods.setdefault((cls, m[1], sel), Method(f, cls, m[1], sel, (m[2] or "(id)")[1:-1].strip(), m.start(), m.end(), end, re.findall(r":\s*(\w+)", bare)))
            at = end + 1
        for m in re.compile(r"^NS_EXTRA_SYNTHESIZE_\w+\(\s*(\w+)\s*,\s*\w+\s*,\s*(\w+)\s*,([^,\n]+),\s*(\w+)\s*,\s*(\w+:)\s*\)", re.M).finditer(f.clean, a, b): self.made[(cls, m[4])] = (f"NS_EXTRA({m[1]}, self)->{m[2]}", m[3].strip())
        for m in re.compile(r"^\s*@synthesize\s+([^;]+);", re.M).finditer(f.clean, a, b):
            for x in m[1].split(","):
                name, _, ivar = (y.strip() for y in x.partition("="))
                self.made.setdefault((cls, name), (ivar or name, ""))

    def above(self, cls):
        out = []
        while cls and cls not in out:
            out.append(cls)
            cls = self.up.get(cls)
        return out

    def find(self, cls, sel, sign="-"):
        """The method that answers for objects of CLS"""
        for c in self.above(cls):
            if (c, sign, sel) in self.methods: return self.methods[c, sign, sel]
            if sign == "-" and (c, sel) in self.made: return self.made[c, sel] + (c,)
        return None

    # ---- what a getter gives back ----

    def gives(self, m):
        """("constant", text, from, to) | ("kept", lvalue, how) | ("other", why): HOW is "" or "!" (the opposite is kept)"""
        if isinstance(m, tuple): return ("kept", m[0], "")
        text = m.text.strip()
        sync = re.fullmatch(r"@synchronized\s*\(\s*self\s*\)\s*\{(.*)\}", text, re.S)
        if sync: text = sync[1].strip()
        one = re.fullmatch(r"return\s+(.*?)\s*;", text, re.S)
        if not one or ";" in one[1]: return ("other", "more than one step" if text else "empty")
        what = one[1]
        while re.fullmatch(r"\((?:[^()]|\([^()]*\))*\)", what): what = what[1:-1].strip()
        what = re.sub(r"^\(\s*(?:BOOL|bool|int|NS\w+|CGFloat|unsigned|float|double)\s*\)\s*", "", what)
        if m2 := re.fullmatch(r"\[\[\s*(" + LVALUE + r")\s+(?:retain|copy)\s*\]\s*autorelease\s*\]", what): return ("kept", m2[1], "")
        if m2 := re.fullmatch(r"(!?)\s*(" + LVALUE + r")(?:\s*(?:!=\s*0|\?\s*YES\s*:\s*NO))?", what): return ("kept", m2[2], m2[1])
        if re.fullmatch(r"YES|NO|nil|NULL|Nil|0|-?\d+(?:\.\d+)?f?|NS(?:Zero|Make)\w+(?:\([^()]*\))?|CG\w+Zero|@\"\s*\"|@\[\s*\]|@\{\s*\}|[A-Z]\w+", what):
            at = m.file.text.index("return", m.body)
            a = re.compile(r"return\s+").match(m.file.text, at).end()
            return ("constant", what, a, m.file.text.index(";", a))
        return ("other", re.sub(r"\s+", " ", what)[:90])

    # ---- where an object is set up ----

    def makers(self, cls, coder=False):
        """The initializers of CLS itself that don't hand on to another one of their own class"""
        out = []
        for (c, sign, sel), m in self.methods.items():
            if c != cls or sign != "-" or not re.match(r"init(?:[A-Z:]|$)", sel) or (sel == "initWithCoder:") != coder: continue
            if re.search(r"\[\s*self\s+init", m.text) and not re.search(r"\[\s*super\s+init", m.text): continue
            if re.search(r"\[\s*super\s+init", m.text) or "self" in m.text and re.search(LVALUE + r"\s*=[^=]", m.text): out.append(m)
        return out

    def sets(self, m, lvalue):
        """[(from, to, text)]: what the method puts into LVALUE, for each place at which it does"""
        out = []
        for x in re.compile(re.escape(lvalue).replace(r"\ ", r"\s*") + r"\s*=(?!=)\s*([^;]+);").finditer(m.file.clean, m.body, m.end):
            depth = m.file.clean.count("{", m.body, x.start()) - m.file.clean.count("}", m.body, x.start())
            out.append((x.start(1), x.end(1), m.file.text[x.start(1):x.end(1)].strip(), depth))
        return out

    def room(self, m, after="super"):
        """(place, indentation): where a value can be set before everything that the initializer does with what it was given; None if that isn't plain to see. AFTER="self": in one that hands on to another of its class, behind that"""
        t, a, b = m.file.clean, m.body, m.end
        if after == "self" and (x := re.compile(r"^([ \t]*)return\s+(\[\s*self\s+init(?:[^\[\]]|\[(?:[^\[\]]|\[(?:[^\[\]]|\[[^\[\]]*\])*\])*\])*\])\s*;", re.M).search(t, a, b)): return None
        x = re.compile(r"if\s*\(\s*\(?\s*(?:self\s*=\s*)?\[\s*" + after + r"\s+init(?:[^\[\]]|\[(?:[^\[\]]|\[[^\[\]]*\])*\])*\]\s*\)?\s*(?:!=\s*(?:nil|NULL)\s*)?\)\s*\{").search(t, a, b)
        if x: return self.after(m, x.end())
        x = re.compile(r"(?:self\s*=\s*)?\[\s*" + after + r"\s+init(?:[^\[\]]|\[(?:[^\[\]]|\[[^\[\]]*\])*\])*\]\s*;").search(t, a, b)
        if x:
            y = re.compile(r"\s*if\s*\(\s*(?:self\s*(?:!=\s*nil)?|nil\s*!=\s*self)\s*\)\s*\{").match(t, x.end(), b)
            if y: return self.after(m, y.end())
            y = re.compile(r"\s*if\s*\(\s*(?:self\s*==\s*nil|!\s*self|nil\s*==\s*self)\s*\)\s*(?:\{\s*return\s+(?:nil|self)\s*;\s*\}|return\s+(?:nil|self)\s*;)").match(t, x.end(), b)
            if y: return self.after(m, y.end())
            if re.compile(r"\s*if\s*\(\s*self").match(t, x.end(), b): return None
            return self.after(m, x.end())
        if after == "self": return None
        x = re.compile(r"^([ \t]*)" + LVALUE + r"\s*=(?!=)[^;{}]*;", re.M).search(t, a, b)
        if x and t.count("{", a, x.start()) == t.count("}", a, x.start()): return (x.start(), x[1])
        return None

    def after(self, m, at):
        """The start of the next line, and how far the lines there stand in"""
        t = m.file.text
        end = t.find("\n", at) + 1
        if not end or end > m.end: return None
        n = re.compile(r"\s*?^([ \t]*)\S", re.M).match(t, end)
        return (end, n[1] if n and t[n.end() - 1] != "}" else re.match(r"[ \t]*", t[t.rfind("\n", 0, at) + 1:])[0] + "    ")
