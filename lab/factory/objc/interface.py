"""interface.py: macOS's public interface (heads.py's files) with everything joined: a class with its categories, what a type stands for, how the runtime writes it, and values to try it with.

  python3 interface.py CLASS|FUNCTION|TYPE...    what is known of it"""
import collections, functools, json, os, re, sys
from pathlib import Path

HEADS = Path(os.environ.get("HEADS") or Path(os.environ.get("SHARE", "/share")) / "heads")
EFFECTS = re.compile(r"\s*__attribute__\(\((?:nonblocking|nonallocating|noescape|swift_attr\([^)]*\))\)\)")  # what a function may do: nothing for its type
NULLS = re.compile(r"\b(_Nonnull|_Nullable_result|_Nullable|_Null_unspecified|nonnull|nullable|__kindof|__unsafe_unretained|__strong|__weak|__autoreleasing|__block|volatile)\b")
LOUD = re.compile(r"^(?:[A-Z][A-Z0-9]*_[A-Z0-9_]+(?:\([^)]*\))? )+(?=\S)")  # API_AVAILABLE and the like, which clang prints before the type they are written at
WHOLE = {"char": "c", "signed char": "c", "unsigned char": "C", "short": "s", "unsigned short": "S", "int": "i", "unsigned int": "I", "long": "q", "unsigned long": "Q", "long long": "q", "unsigned long long": "Q", "_Bool": "B", "float": "f", "double": "d", "void": "v", "__int128": "t"}


def plain(t):
    if "__attribute__" in t: t = EFFECTS.sub("", t)
    return re.sub(r"\s+", " ", NULLS.sub("", LOUD.sub("", t))).replace("* *", "**").strip()


def generics(t):
    """("NSArray", ["NSNumber *"]) of NSArray<NSNumber *> *"""
    m = re.match(r"(?:const )?(\w+)<(.*)> ?\*$", t)
    if not m: return re.sub(r" ?\*$", "", t.removeprefix("const ")), []
    out, deep, word = [], 0, ""
    for c in m[2]:
        deep += (c in "<([") - (c in ">)]")
        if c == "," and not deep: out.append(word.strip()); word = ""
        else: word += c
    return m[1], [*out, word.strip()]


def parts(t):
    """(result, [arguments]) of a block or function pointer type"""
    m = re.match(r"(.*?)\s*\([\^*]\w*(?:\s*\w+)?\)\s*\((.*)\)$", t)
    if not m: return None
    out, deep, word = [], 0, ""
    for c in m[2]:
        deep += (c in "<([") - (c in ">)]")
        if c == "," and not deep: out.append(word.strip()); word = ""
        else: word += c
    out = [x for x in [*out, word.strip()] if x and x != "void"]
    return m[1], out


def fields(inside):
    """The types in "int a; union { float b; } c; char d[4];\""""
    out, deep, word = [], 0, ""
    for c in inside:
        deep += (c in "{([") - (c in "})]")
        if c == ";" and not deep: out.append(word.strip()); word = ""
        else: word += c
    types = []
    for f in out:
        if m := re.match(r"(.*?\([\^*])\w+(\).*)$", f): types.append(m[1] + m[2])
        elif m := re.match(r"(.*?)\s*\b\w+((?:\[\d*\])*)(?:: \d+)?$", f): types.append((m[1] + m[2]).strip())
    return types


# Protocols whose methods say something about the object itself: what a class of Darling's keeps, or how it is described, nobody can write from outside
SAID_APART = {"NSCoding", "NSSecureCoding", "NSCopying", "NSMutableCopying", "NSAccessibility", "NSAccessibilityElement", "NSAccessibilityElementProtocol", "NSFastEnumeration", "NSLocking",
              # and those that a sender first asks for: an empty answer (no, nothing) is worse than none
              "NSUserInterfaceValidations", "NSMenuItemValidation", "NSDraggingDestination", "NSDraggingSource", "NSTextInput", "NSTextInputClient", "NSViewToolTipOwner", "NSExtensionRequestHandling", "NSItemProviderReading", "NSItemProviderWriting", "NSPasteboardReading", "NSPasteboardWriting"}


@functools.lru_cache(None)
def by_protocol():
    """{(class, protocol): methods, with their sign} that genuine macOS answers because the class takes up a protocol (mac-suite/tools/everymethod.py and compat/asked/by-protocol.m)"""
    found, path = collections.defaultdict(set), Path(os.environ.get("SHARE", "/share")) / "em.list"
    for line in open(path) if path.exists() else ():
        cls, method, where = line.split()
        if where != "own": found[cls, where].add(method)
    return dict(found)


class Interface:
    def __init__(self, folder=HEADS):
        self.classes, self.protocols, self.enums, self.typedefs, self.structs, self.canon, self.vars, self.functions = {}, {}, {}, {}, {}, {}, {}, {}
        self.typed, self.subs, self.under, self.files = collections.defaultdict(list), collections.defaultdict(list), {}, {}
        self.says, self.headers = set(), set()  # the headers that declare something; all headers that macOS has
        categories = []
        for f in sorted(Path(folder).glob("*.json")):
            d = json.loads(f.read_text())
            w = d["framework"]
            self.files[w] = d["files"]
            self.headers |= {*d["files"], *d.get("all", ())}
            for k, v in d["canon"].items(): self.canon.setdefault(plain(k), plain(v))
            for x in d["decls"]:
                x["by"] = w
                self.says.add(x["in"])
                kind, n = x["k"], x["n"]
                if kind in ("class", "protocol"):
                    for m in x["has"]: m["by"] = w
                    where = self.classes if kind == "class" else self.protocols
                    if n not in where or len(x["has"]) > len(where[n]["has"]): where[n] = x
                elif kind == "category": categories.append(x)
                elif kind == "enum":
                    if n:  # an NS_ENUM is declared twice: without its cases, and there with what it is, and with them
                        old = self.enums.get(n)
                        at = [*dict.fromkeys([*(old or {}).get("at", []), *x.get("at", [])])]
                        if not old or x["has"]: self.enums[n] = old = {**x}
                        if at: old["at"] = at
                    self.under[n] = x["t"]
                elif kind == "typedef": self.typedefs.setdefault(n, x)
                elif kind in ("struct", "union"):
                    if x["has"] or n not in self.structs: self.structs[n] = x
                elif kind == "function": self.functions.setdefault(n, x)
                elif kind == "var": self.vars.setdefault(n, x)
        for x in categories:
            if c := self.classes.get(x["n"]):
                known = {(m["k"], m["n"]) for m in c["has"]}
                c["has"] += [{**m, "by": x["by"], "cat": x["cat"], "in": x["in"]} for m in x["has"] if (m["k"], m["n"]) not in known]
                c["of"] += [p for p in x["of"] if p not in c["of"]]
        for n, c in self.classes.items(): self.subs[c["up"]].append(n)
        for n, x in self.vars.items():
            t = re.sub(r"\bconst\b", "", plain(x["t"])).strip()
            if t in self.typedefs and not x.get("bad"): self.typed[t].append(n)

    def additions(self, framework):
        """What a framework adds to classes of others, as classes of its own: {"adds": the class}. Their names are CLASS+FRAMEWORK"""
        some = collections.OrderedDict()
        for n, c in list(self.classes.items()):
            if c["by"] == framework or "adds" in c: continue
            mine = [m for m in c["has"] if m["by"] == framework]
            if f"{n}+{framework}" in self.classes: some[f"{n}+{framework}"] = self.classes[f"{n}+{framework}"]  # asked before, and perhaps cut down to what is missing (assemble.py)
            elif mine: some[f"{n}+{framework}"] = {"k": "class", "n": f"{n}+{framework}", "up": None, "of": [], "has": mine, "by": framework, "in": mine[0]["in"], "adds": n}
        self.classes.update(some)
        return list(some)

    def lacks(self, cls, answers):
        """What macOS's headers say that a class answers, and Darling's doesn't: answers(sign, selector). Of a property that is there by half, the other half is a method ("sets": the property, if it is the setter)"""
        c, out = self.classes[cls], collections.OrderedDict()
        some = [m for m in c["has"] if m["by"] == c["by"]]
        for p in c["of"]:
            for q in self.adopted(p):
                if self.protocols[q]["by"] not in ("Foundation", "AppKit", "System"): some += [{**m, "protocol": q} for m in self.protocols[q]["has"] if not m.get("opt")]
                elif q not in SAID_APART and not q.endswith(("Delegate", "DataSource")): some += [{**{k: v for k, v in m.items() if k != "opt"}, "protocol": q} for m in self.protocols[q]["has"] if (cls, q) in by_protocol() and by_protocol()[cls, q] & {("+" if "class" in m.get("is", []) else "-") + getter(m) if m["k"] == "p" else m["k"] + m["n"]}]
        for m in some:
            if m.get("bad"): continue
            if m["k"] == "p":
                sign, get, put = "+" if "class" in m["is"] else "-", getter(m), setter(m)
                no_get, no_put = not answers(sign, get), bool(put) and not answers(sign, put)
                half = {k: m[k] for k in ("by", "in", "when", "protocol") if k in m}
                if no_get and (no_put or not put): out.setdefault(("p", m["n"]), m)
                elif no_get: out.setdefault((sign, get), {"k": sign, "n": get, "t": m["t"], "args": [], "gets": m, **half})
                elif no_put: out.setdefault((sign, put), {"k": sign, "n": put, "t": "void", "args": [[m["t"], m["n"]]], "sets": m, **half})
            elif not answers(m["k"], m["n"]): out.setdefault((m["k"], m["n"]), m)
        return list(out.values())

    def filled(self, framework, lacks):
        """Classes of a framework's own that Darling has already, with only what they lack, {class: members}: told like additions to somebody else's, but "own", and also called CLASS+FRAMEWORK"""
        some = {f"{n}+{framework}": {"k": "class", "n": f"{n}+{framework}", "up": None, "of": [], "has": has, "by": framework, "in": self.classes[n]["in"], "adds": n, "own": 1} for n, has in lacks.items()}
        self.classes.update(some)
        return list(some)

    def real(self, t):
        """What a type as written stands for, without const at its end"""
        t = plain(t)
        for _ in range(8):
            c = self.canon.get(t) or (self.typedefs[t]["t"] if t in self.typedefs else None)
            if not c or plain(c) == t: break
            t = plain(c)
        return re.sub(r"\s*\bconst$", "", t)

    def frozen(self, t):
        """Does the name of a type stand for something that nobody can assign to? PDFAnnotationWidgetSubtype: NSString *const"""
        for _ in range(8):
            t = plain(t)
            if t not in self.typedefs: return bool(re.search(r"\*\s*const$", t))
            t = self.typedefs[t]["t"]
        return False

    def code(self, t, deep=0):
        """How the runtime writes a type (@encode)"""
        if deep > 12: return "?"  # made of itself
        r = self.real(t).removeprefix("const ").strip()
        if re.fullmatch(r"SEL( \*)*|struct objc_selector \*", r): return ":"
        if r in WHOLE: return WHOLE[r]
        if m := re.match(r"(struct|union) \{ (.*) \}((?:\[\d*\])*)$", r):  # one without a name, written out
            inside = "".join(self.code(x, deep + 1) for x in fields(m[2]))
            one = f"{{?={inside}}}" if m[1] == "struct" else f"(?={inside})"
            for n in re.findall(r"\[(\d*)\]", m[3])[::-1]: one = f"[{n or 0}{one}]"
            return one
        if "(^" in r: return "@?"
        if "(*" in r: return "^?"
        if m := re.match(r"(.*?)\s*\[(\d*)\]$", r): return f"[{m[2] or 0}{self.code(m[1], deep + 1)}]"
        if r in ("id", "instancetype") or r.startswith("id<"): return "@"
        if r in ("Class",) or r.startswith("Class<"): return "#"
        if m := re.match(r"enum (\w+)$", r): return self.code(self.under[m[1]], deep + 1) if m[1] in self.under else "q"
        if m := re.match(r"(struct|union) (\w+)$", r):
            s = self.structs.get(m[2])
            if m[1] == "union": return f"({m[2]}={''.join(self.code(x[0], deep + 1) for x in s['has']) if s else ''})"
            return "{" + m[2] + "=" + ("".join(self.code(x[0], deep + 1) for x in s["has"]) if s and deep < 6 else "") + "}"
        if r.endswith("*"):
            to = r[:-1].strip()
            if to in ("char", "const char"): return "*"
            name = generics(r)[0]
            if name in self.classes or name in self.protocols or re.match(r"NSObject<", to): return "@"
            if re.fullmatch(r"[A-Z]\w+", to) and to not in self.typedefs and to not in self.structs: return "@"  # a class that the headers only announce (C would say "struct")
            if m := re.match(r"(?:const )?struct (\w+)$", to): return "^{" + m[1] + "=}"
            return "^" + (self.code(to, deep + 1) if to != "void" else "v")
        if r in self.classes: return "@"
        if r in self.structs: return "{?=" + "".join(self.code(x[0], deep + 1) for x in self.structs[r]["has"]) + "}"  # a structure without a name of its own
        return "?"

    def above(self, name):
        out = []
        while name in self.classes and name not in out:
            out.append(name)
            name = self.classes[name]["up"]
        return out

    def adopted(self, protocol, seen=None):
        """A protocol with those it takes in"""
        seen = seen if seen is not None else []
        if protocol in self.protocols and protocol not in seen:
            seen.append(protocol)
            for p in self.protocols[protocol]["of"]: self.adopted(p, seen)
        return seen

    @functools.lru_cache(None)
    def told(self, protocol):
        """{selector: types} of what a protocol's object can be sent"""
        out = {}
        for p in self.adopted(protocol):
            if p == "NSObject": continue
            for m in self.protocols[p]["has"]:
                if m.get("bad"): continue
                if m["k"] == "-": out[m["n"]] = self.code(m["t"]) + "@:" + "".join(self.code(a[0]) for a in m["args"])
                elif m["k"] == "p" and m.get("opt") is None: out[getter(m)] = self.code(m["t"]) + "@:"
        return out


def getter(p):
    return next((x[7:] for x in p["is"] if x.startswith("getter=")), p["n"])


def setter(p):
    return "" if "readonly" in p["is"] else next((x[7:] for x in p["is"] if x.startswith("setter=")), f"set{p['n'][:1].upper()}{p['n'][1:]}:")


if __name__ == "__main__":
    i = Interface()
    for n in sys.argv[1:]:
        for where in (i.classes, i.protocols, i.enums, i.structs, i.typedefs, i.functions, i.vars):
            if n in where: print(json.dumps(where[n], indent=1)[:6000])
        print(n, "->", i.real(n), i.code(n))
