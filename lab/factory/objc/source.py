"""source.py: a framework as a folder of Darling's sources: include/FRAMEWORK/*.h, src/*.m and CMakeLists.txt, from macOS's public names and types (heads.py) and what macOS answered (write.py).
The headers declare what macOS's declare, header by header; a type that Darling's other headers don't have is written as what it stands for (fixes: found out by assemble.py while it compiles)."""
import collections, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
from interface import EFFECTS, HEADS, LOUD, Interface, generics, getter, parts, plain, setter
from write import LICENSE, KEYWORDS, OBJECT, Known, No, Writer, declare, text, words

DEPLOYED = (11, 0)  # what Darling's frameworks are built for: only what came later is marked


def newer(when):
    first = (when or ";").split(";")[0]
    return bool(re.fullmatch(r"\d+(\.\d+)*", first)) and tuple(map(int, first.split("."))) > DEPLOYED


class Source:
    def __init__(self, framework, only=None, interface=None, known=None, exported=None):
        self.name, self.i = framework, interface or Interface()
        self.known = known or Known(self.i)
        self.w = Writer(self.i, self.known, framework)
        d = json.loads((HEADS / f"{framework}.json").read_text())
        self.files, self.decls = d["files"], d["decls"]
        self.typedef_of = {x["n"]: x for x in self.decls if x["k"] == "typedef"}
        self.enums_of = collections.defaultdict(list)
        for x in self.decls:
            if x["k"] == "enum" and x["n"]: self.enums_of[x["n"]].append(x)
        self.owner, self.owners = {}, {}  # which declaration a line of a header belongs to
        self.only, self.exported = only, exported  # only: the classes to write (None: all); exported: names that macOS's library has, without the underscore
        self.fixes = {k: set() for k in ("type", "ahead", "params", "protocol", "class", "import", "bring", "define", "drop", "ivar", "early", "late")}  # define: somebody else's types that Darling has nowhere, written out; bring: headers of Darling's that declare what macOS declares elsewhere
        self.stays, self.lacks = {}, set()  # headers of Darling's that stay, and only get what they lack: {path: text}; and that: {(kind, name)} (assemble.py)
        self.kept, self.dropped, self.absent, self.written = {}, set(), set(), 0  # dropped: constants and functions that don't compile; absent: names that no library has

    # ---- types as a header writes them

    def shown(self, t):
        """(the type inside NS_ASSUME_NONNULL, may it be nil)"""
        t = re.sub(r"\s+", " ", EFFECTS.sub("", LOUD.sub("", t))).strip()
        t = re.sub(r"\s*\b(_Nonnull|__strong|__autoreleasing)\b", "", t)
        nil = False
        if m := re.match(r"^([^()]*\([\^*]) ?_Nullable ?\)(.*)$", t): t, nil = f"{m[1]}){m[2]}", True
        elif re.search(r"\b_Nullable$", t):
            inner = re.sub(r"\s*\b_Nullable$", "", t)
            if re.search(r"[*^>]\s*(?:const\s*)?(?:_Nullable\s*)?(?:const\s*)?\*$|\b_Nullable (?:const )?\*$|\b(?:id|Class|instancetype) ?\*$", inner) or inner.endswith("*") and re.sub(r"[^*]", "", self.i.real(inner).split("(")[0]) not in ("", "*"):  # a pointer to a pointer: "nullable" can't stand in front of it; NSError ** means just this
                t = "NSError **" if re.fullmatch(r"NSError \* ?(_Nullable )?\*", inner) else t
            else: t, nil = inner, True
        return self.fixed(t), nil

    def fixed(self, t):
        for n in set(re.findall(r"\b[A-Za-z_]\w*\b", t)):
            if n in self.fixes["type"]:
                r = self.i.real(n)
                if n in self.i.protocols: t = re.sub(rf"\b(id|Class|\w+) ?<([^<>]*)\b{n}\b([^<>]*)>", lambda m: m[1] + (f"<{x}>" if (x := ", ".join(p for p in (y.strip() for y in (m[2] + m[3]).split(",")) if p)) else ""), t)
                if m := re.match(r"enum (\w+)$", r): r = self.i.under.get(m[1], "NSInteger")
                if n in self.i.classes or n in self.i.protocols: r = "id" if n in self.i.protocols else "NSObject"
                t = re.sub(rf"(?<!struct )(?<!union )(?<!enum )\b{n}\b", lambda _: "NSInteger" if r == n else r, t)
            if n in self.fixes["params"]: t = self.bare(t, n)
            if n in self.fixes["protocol"]: t = re.sub(rf"<{n}>|, ?{n}\b|\b{n}, ?", "", t)
        return t

    @staticmethod
    def bare(t, name):
        """The type without what a class that takes no parameters was given"""
        k = t.find(name + "<")
        while k >= 0:
            deep, e = 0, k + len(name)
            while e < len(t):
                deep += (t[e] == "<") - (t[e] == ">"); e += 1
                if not deep: break
            t = t[:k + len(name)] + t[e:]
            k = t.find(name + "<")
        return t

    # ---- declarations

    def marks(self, d, member=False):
        out = []
        if d.get("bad"): return " NS_UNAVAILABLE"
        for a in d.get("at", []):
            if m := re.match(r'swift_name\("(.*)"\)$', a): out.append(f"NS_SWIFT_NAME({m[1]})")
            elif a == "swift_private": out.append("NS_REFINED_FOR_SWIFT")
            elif a.startswith("objc_designated_initializer"): out.append("NS_DESIGNATED_INITIALIZER")
        first, last = [*(d.get("when") or ";").split(";"), ""][:2]
        if last and re.fullmatch(r"\d+(\.\d+)*", last): out.append(f"API_DEPRECATED(\"\", macos({first if re.fullmatch(r'[0-9.]+', first) else '10.0'}, {last}))")
        elif newer(d.get("when")): out.append(f"API_AVAILABLE(macos({first}))")
        return "".join(" " + x for x in out)

    def member(self, m):
        if m["k"] == "p":
            t, nil = self.shown(m["t"])
            said = [x for x in m["is"] if x not in ("atomic", "readwrite")]
            c = self.i.code(m["t"])
            counted = c not in OBJECT and bool(set(said) & {"copy", "strong", "retain", "weak"})  # a type of CoreFoundation that is kept like an object
            if counted: said = [x for x in said if x not in ("copy", "strong", "retain", "weak")] + (["retain"] if "readonly" not in said else [])
            if c in OBJECT and not set(said) & {"copy", "strong", "retain", "weak", "assign", "unsafe_unretained", "readonly"}: said.append("strong")
            said = [x for x in ("class", "nonatomic") if x in said] + [x for x in said if x not in ("class", "nonatomic")] + (["nullable"] if nil else [])
            return f"@property{' (' + ', '.join(dict.fromkeys(said)) + ')' if said else ''}{' __attribute__((NSObject))' if counted and c.startswith('^') else ''} {declare(t, m['n'])}{self.marks(m)};"
        t, nil = self.shown(m["t"])
        n = "nullable " if nil else ""
        if not m["args"]: return f"{m['k']} ({n}{t}){m['n']}{self.marks(m)};"
        out = []
        for p, (a, name) in zip(m["n"].split(":"), m["args"]):
            at, anil = self.shown(a)
            out.append(f"{p}:({'nullable ' if anil else ''}{at}){name or 'value'}")
        return f"{m['k']} ({n}{t}){' '.join(out)}{', ...' if m.get('open') else ''}{self.marks(m)};"

    def members(self, d):
        out, opt = [], None
        for m in d["has"]:
            if (d["k"], d["n"], m["k"], m["n"]) in self.fixes["drop"]: continue
            if opt is not None and bool(m.get("opt")) != opt or opt is None and m.get("opt"): out.append("@optional" if m.get("opt") else "@required")
            opt = bool(m.get("opt"))
            line = self.member(m)
            self.owner[line] = (d["k"], d["n"], m["k"], m["n"])
            out.append(line)
        return out

    def protocols(self, of):
        of = [p for p in of if p not in self.fixes["protocol"] and p in self.i.protocols]  # macOS's headers only announce some, and say no more of them
        return f" <{', '.join(of)}>" if of else ""

    def decl(self, d):
        k, n = d["k"], d["n"]
        if (k, n) in self.fixes["drop"]: return []
        if k == "enum":
            name, all_ = self.typedef_of.get(n) or self.i.typedefs.get(n), self.enums_of.get(n) or [self.i.enums[n]] if n else []
            pair = bool(name) and name["t"] == f"enum {n}"
            if not d["has"] and not (pair and not any(x["has"] for x in all_)): return []
            at = " ".join(a for x in all_ for a in x.get("at", [])) if n else ""  # an NS_ENUM is declared twice: first without its cases, and there with what it is
            flags, rows = "flag_enum" in at, []
            for x in d["has"]:
                v = int(x[1])
                said = f"1{'UL' if v > 1 << 30 else ''} << {v.bit_length() - 1}" if flags and v > 0 and v & (v - 1) == 0 else f"{v}{'UL' if v > 0x7fffffffffffffff else ''}" if v > -1 << 63 else "INT64_MIN"
                rows.append(f"    {x[0]}{' API_AVAILABLE(macos(' + x[2].split(';')[0] + '))' if newer(x[2]) else ''} = {said},")
            under = self.shown(d["t"])[0]
            if not rows: return [f"typedef NS_ENUM({under}, {n});" if pair else f"enum {n} : {under};"]
            if pair and (m := re.search(r"ns_error_domain\((\w+)\)", at)): return [f"typedef NS_ERROR_ENUM({m[1]}, {n}) {{", *rows, f"}}{self.marks(d)};"]
            if pair and "enum_extensibility" in at: return [f"typedef {'NS_OPTIONS' if flags else 'NS_CLOSED_ENUM' if 'closed' in at else 'NS_ENUM'}({under}, {n}) {{", *rows, f"}}{self.marks(d)};"]
            return [f"{'typedef ' if pair else ''}enum{' ' + n if n else ''} : {under} {{", *rows, f"}}{' ' + n if pair else ''};"]
        if k == "typedef":
            if not n or d["t"] == f"enum {n}" and n in self.enums_of: return []
            t = self.shown(d["t"])[0]
            at = " ".join(d.get("at", []))
            tail = " NS_TYPED_EXTENSIBLE_ENUM" if 'swift_wrapper("struct")' in at else " NS_TYPED_ENUM" if 'swift_wrapper("enum")' in at else ""
            if m := re.match(r"(.*?) ?(__attribute__\(\(.*\)\))$", t): return [f"typedef {declare(m[1], n)} {m[2]};"]
            if (m := re.match(r"([^()]*[^()\s]) ?\((.*)\)$", t)) and not m[2].startswith(("^", "*")): return [f"typedef {m[1]} {n}({m[2]});"]
            return [f"typedef {declare(t, n)}{tail};"]
        if k in ("struct", "union"):
            if not n: return []
            if not d["has"]: return [f"{k} {n};"]
            return [f"{k} {n} {{", *(f"    {declare(self.shown(x[0])[0], x[1])}{f': {x[2]}' if len(x) > 2 else ''};" for x in d["has"]), "};"]
        if k == "function":
            args = ", ".join(declare(self.shown(t)[0] + (" _Nullable" if False else ""), a) if a else self.shown(t)[0] for t, a in d["args"]) or "void"
            return [f"FOUNDATION_EXPORT {declare(self.shown(d['t'])[0], n)}({args}{', ...' if d.get('open') else ''}){self.marks(d)};"]
        if k == "var":
            return [f"FOUNDATION_EXPORT {declare(self.shown(d['t'])[0], n)}{self.marks(d)};"]
        if k == "protocol": return [f"@protocol {n}{self.protocols(d['of'])}", *self.members(d), "@end"]
        if k == "category":
            return [f"@interface {n} ({d['cat']}){self.protocols(d['of'])}", *self.members(d), "@end"]
        if k == "class":
            up = d["up"] or "NSObject"
            vars_ = [f"    {declare(self.fixed(t), v)};" for t, v, f in self.kept.get(n, [])]
            params = d.get("params")
            params = f"<{', '.join(params) if isinstance(params, list) else params}>" if params else ""
            mark = self.marks({**d, "at": [a for a in d.get("at", []) if a.startswith("swift_name") or a == "swift_private"]}).strip()
            return [*([mark] if mark else []), f"@interface {n}{params} : {'NSObject' if up in self.fixes['class'] else up}{self.protocols(d['of'])}{' {' if vars_ else ''}", *vars_, *(["}"] if vars_ else []), *([""] if vars_ else []), *self.members(d), "@end"]
        return []

    def ordered(self, decls):
        """In the order of the header, but what a declaration needs comes before it: macOS's headers declare enumerations and names for types also in the middle of a class, where they count from the class's beginning on"""
        by, out, seen = {}, [], set()
        for k, d in enumerate(decls):
            if d["k"] in ("enum", "typedef", "struct", "union") and d["n"]: by.setdefault(d["n"], []).append(k)
        def put(k):
            if k in seen: return
            seen.add(k)
            for t in self.types(decls[k]):
                if decls[k]["k"] in ("struct", "union") and "*" in t: t = re.sub(r"\b(?:struct|union) \w+", "", t)  # a pointer to it doesn't need to know what is in it
                for n in re.findall(r"\b[A-Za-z_]\w*\b", t):
                    for j in by.get(n, ()): put(j)
            out.append(decls[k])
        for k in range(len(decls)): put(k)
        return out

    def header(self, path):
        body, declared, wanted = [], set(), set()  # body: (line, the declaration it belongs to)
        there = [(l, None) for l in self.stays[path].rstrip("\n").split("\n")] if path in self.stays else None
        for d in self.ordered([d for d in self.decls if d["in"] == path]):
            if there is not None and (d := self.lacking(d, there)) is None: continue
            self.owner = {}
            lines = self.decl(d)
            if not lines: continue
            for t in self.types(d):
                for n in re.findall(r"\b[A-Za-z_]\w*\b", t):
                    if (n in self.i.classes or n in self.i.protocols) and n not in declared and n not in self.fixes["type"]: wanted.add(n)
            declared.add(d["n"])
            if d["k"] not in ("var", "function") or not body or not body[-1][0].startswith("FOUNDATION_EXPORT"): body.append(("", None))
            body += [(l, self.owner.get(l, (d["k"], d["n"]))) for l in lines]
        guard = f"_{re.sub('[^A-Z0-9]', '_', path.upper())}_"
        ahead = lambda n, where: n in self.fixes["ahead"] or n not in ("NSObject", "NSString") and where[n]["by"] != "Foundation"
        text_ = "\n".join(l for l, _ in body)
        pointed = lambda n: n not in self.i.protocols or re.search(rf"\b{n} ?(?:<[^;()]*>)? ?\*", text_)  # some names are both a class's and a protocol's
        classes = sorted(n for n in wanted if n in self.i.classes and pointed(n) and ahead(n, self.i.classes))
        protocols = sorted(n for n in wanted if n in self.i.protocols and (n not in self.i.classes or re.search(rf"<[^>*]*\b{n}\b", text_)) and ahead(n, self.i.protocols) and n not in self.fixes["protocol"])
        given = lambda n: x if (x := self.i.classes[n].get("params")) and isinstance(x, list) and n not in self.fixes["params"] else []
        named = lambda n: n + (f"<{', '.join(given(n))}>" if given(n) else "")
        for n in list(classes):  # what the parameters of a class have to be
            for x in re.findall(r"\b[A-Z]\w+", " ".join(p.partition(":")[2] for p in given(n))):
                if x in self.i.protocols and x not in protocols and ahead(x, self.i.protocols): protocols.append(x)
                elif x in self.i.classes and x not in classes and ahead(x, self.i.classes): classes.insert(0, x)
        protocols += sorted(n for n in self.fixes["ahead"] if n not in self.i.classes and n not in self.i.protocols and any(re.search(rf"<[^>]*\b{n}\b", l) for l, _ in body))
        classes += sorted(n for n in self.fixes["ahead"] if n not in protocols and n not in self.i.classes and n not in self.i.protocols and any(re.search(rf"\b{n} ?\*", l) for l, _ in body))  # only announced in macOS's headers too
        plain_, given_ = [n for n in classes if n not in self.i.classes or not given(n)], [n for n in classes if n in self.i.classes and given(n)]
        ahead = ([f"@class {', '.join(plain_)};"] if plain_ else []) + ([f"@protocol {', '.join(protocols)};"] if protocols else []) + ([f"@class {', '.join(map(named, given_))};"] if given_ else [])
        out = [*((l, None) for l in LICENSE.split("\n")), (f"#ifndef {guard}", None), (f"#define {guard}", None), ("", None), *((f"#import <{x}>", ("import", x)) for x in self.imports(path)), *((l, None) for l in ([""] + ahead if ahead else []))]
        out += [(l, None) for n in self.needed(body) for l in self.foreign(n)] + [(l, None) for l in self.early(path)]
        if there is not None:
            more = [x for x in self.imports(path) if x.startswith(self.name + "/") and x not in self.stays and not any(x in l for l, _ in there)] if path == self.umbrella() else sorted(h for p, h in self.fixes["bring"] if p == path)
            out = there + [("", None)] * bool(more) + [(f"#import <{x}>", ("import", x)) for x in more]
            if body: out += [("", None), *((l, None) for l in ahead)] + [(l, None) for n in self.needed(body) for l in self.foreign(n)] + [(l, None) for l in self.early(path)] + [("", None), ("NS_ASSUME_NONNULL_BEGIN", None), *body, ("", None), ("NS_ASSUME_NONNULL_END", None)]
            self.owners[path] = [o for _, o in out] + [None]
            return "\n".join(l for l, _ in out) + "\n"
        if body: out += [("", None), ("NS_ASSUME_NONNULL_BEGIN", None), *body, ("", None), ("NS_ASSUME_NONNULL_END", None)]
        if late := sorted(h for p, h in self.fixes["late"] if p == path): out += [("", None), *((f"#import <{h}>", ("import", h)) for h in late)]  # these add to what is declared here
        out += [("", None), (f"#endif /* {guard} */", None), ("", None)]
        self.owners[path] = [o for _, o in out]
        return "\n".join(l for l, _ in out)

    @staticmethod
    def in_c(text, old):
        """What is added to a header of a C framework says it in CoreFoundation's words, for it doesn't know Foundation's"""
        at = len(old.rstrip("\n"))
        new = re.sub(r"\bNS_(ASSUME_NONNULL_BEGIN|ASSUME_NONNULL_END|ENUM|OPTIONS|CLOSED_ENUM|TYPED_ENUM|TYPED_EXTENSIBLE_ENUM|SWIFT_NAME|REFINED_FOR_SWIFT)\b", r"CF_\1", text[at:])
        return text[:at] + re.sub(r"\bFOUNDATION_EXPORT\b", "extern", new)

    def lacking(self, d, there):
        """What a header that stays has to get of a declaration (None: nothing). A class that we write takes the place of what stands there"""
        k, n = d["k"], d["n"]
        if k == "class" and (self.only is None or n in self.only):
            self.owner = {}
            text, new = [l for l, _ in there], self.decl(d)
            at = next((j for j, l in enumerate(text) if re.match(rf"\s*@interface\s+{n}\b(?!\s*\()", l)), None)
            if at is None: return d
            end = next(j for j in range(at, len(text)) if text[j].strip().startswith("@end"))
            there[at:end + 1] = [("NS_ASSUME_NONNULL_BEGIN", None), *((l, self.owner.get(l, (k, n))) for l in new), ("NS_ASSUME_NONNULL_END", None)]
            return None
        if k == "class" and f"{n}+{self.name}" in self.only:  # the methods that are added to it
            some = [m for m in self.i.classes[f"{n}+{self.name}"]["has"] if ("member", n, m["k"], m["n"]) in self.lacks]
            text, self.owner = [l for l, _ in there], {}
            at = next((j for j, l in enumerate(text) if re.match(rf"\s*@interface\s+{n}\b(?!\s*\()", l)), None)
            if not some or at is None: return d if ("class", n) in self.lacks else None
            end = next(j for j in range(at, len(text)) if text[j].strip().startswith("@end"))
            there[end:end] = [("", None), *((l, self.owner.get(l, (k, n))) for l in self.members({**d, "has": some}))]
            return None
        if k == "enum":
            has = [x for x in d["has"] if ("case", x[0]) in self.lacks]
            if not has: return None
            return d if len(has) == len(d["has"]) and (not n or ("type", n) in self.lacks) else {**d, "n": "", "has": has}
        return d if ({"class": "class", "protocol": "protocol", "function": "name", "var": "name"}.get(k, "type"), n) in self.lacks else None

    def early(self, path):
        """Types of the framework's own that a header speaks of before it can have the header that declares them, for that one needs this one: announced, which C allows more than once"""
        mine, out = {n for p, n in self.fixes["early"] if p == path}, []
        def visit(n, seen=()):
            if n in seen or any(k == n for k, _ in out): return
            i = self.i
            if n in i.typedefs and i.typedefs[n]["t"] != f"enum {n}":
                t = i.typedefs[n]["t"]
                for x in re.findall(r"\b[A-Za-z_]\w*\b", t):
                    if x != n and (x in mine or any(d.get(x, {}).get("by") == self.name for d in (i.typedefs, i.enums))): visit(x, (*seen, n))
                tag = re.match(r"(struct|union) (\w+)", t)
                out.append((n, [*([f"{tag[1]} {tag[2]};"] if tag else []), *(l for l in self.decl({**i.typedefs[n], "at": []}))]))
            elif n in i.enums: out.append((n, [f"typedef NS_ENUM({self.shown(i.enums[n]['t'])[0]}, {n});" if n in i.typedefs else f"enum {n} : {self.shown(i.enums[n]['t'])[0]};"]))
            elif n in i.structs: out.append((n, [f"{i.structs[n]['k']} {n};"]))
        for n in sorted(mine): visit(n)
        return ["", *(l for _, ls in out for l in ls)] if out else []

    def needed(self, body):
        """Those of the types to be written out that these lines speak of, what they need themselves first"""
        out, defined = [], self.fixes["define"]
        def visit(n):
            if n in out: return
            for t in self.foreign_types(n):
                for x in re.findall(r"\b[A-Za-z_]\w*\b", t):
                    if x in defined and x != n: visit(x)
            out.append(n)
        for l, _ in body if defined else ():
            for x in re.findall(r"\b[A-Za-z_]\w*\b", l):
                if x in defined: visit(x)
        return out

    def foreign_types(self, n):
        i = self.i
        return ([i.typedefs[n]["t"]] if n in i.typedefs else []) + [x[0] for x in (i.structs.get(n) or i.structs.get(i.real(n).removeprefix("struct ").removeprefix("union ")) or {"has": []})["has"]]

    def foreign(self, n):
        """A type of another framework that Darling declares nowhere, as macOS has it"""
        i, lines = self.i, []
        tag = i.real(n).removeprefix("struct ").removeprefix("union ")
        if n in i.enums: lines = self.decl({**i.enums[n], "at": [a for a in i.enums[n].get("at", []) if not a.startswith("ns_error_domain")]}) if i.enums[n]["has"] else []
        else:
            if (s := i.structs.get(tag) or i.structs.get(n)) and s["n"]: lines = self.decl(s)
            if n in i.typedefs: lines = lines + self.decl(i.typedefs[n])
        lines = [l for k, l in enumerate(lines) if l not in lines[:k] or not l.endswith(";") or l.startswith(" ")]
        if not lines: return []
        guard = f"_{n.upper()}_DECLARED_"
        return ["", f"#ifndef {guard}", f"#define {guard}", *lines, "#endif"]

    def passed_on(self, header, seen=()):
        """What a header of another framework of macOS's stands for that declares nothing itself (AudioUnit's are AudioToolbox's)"""
        w = header.split("/")[0]
        files = self.i.files.get(w, {})
        if w == self.name or header not in files or header in seen or header in self.i.says or not files[header]: return [header]
        return [y for x in files[header] for y in self.passed_on(x, (*seen, header))]

    def imports(self, path):
        out = []
        for x in dict.fromkeys(y for x in self.files.get(path, []) for y in (self.passed_on(x) if self.name in {z.split("/")[0] for z in self.passed_on(x)} else [x])):
            if x.startswith(self.name + "/"): out.append(x) if any(d["in"] == x for d in self.decls) or self.files.get(x) else None
            elif x not in self.fixes["import"] and self.there(x): out.append(x)
        out = [x for x in out if (path, x) not in self.fixes["late"]] + sorted(h for p, h in self.fixes["bring"] if p == path and h not in out)
        return list(dict.fromkeys((["Foundation/Foundation.h"] if "Foundation/Foundation.h" not in out else []) + out))

    there = staticmethod(lambda x: True)  # does Darling have this header? (assemble.py)

    def types(self, d):
        out = [d["t"]] if "t" in d and d["k"] != "enum" else []
        if d["k"] == "class": out += [t for t, _, _ in self.kept.get(d["n"], [])] + [p.partition(":")[2] for p in d.get("params", ()) if ":" in p]
        for a in d.get("args", []): out.append(a[0])
        if d["k"] in ("struct", "union"): out += [x[0] for x in d["has"]]
        elif d["k"] != "enum":
            for m in d.get("has", []): out += [m["t"], *(a[0] for a in m.get("args", []))]
        return out

    # ---- sources

    def implementation(self, cls, body):
        c = self.i.classes[cls]
        head = f"@implementation {c['adds']} ({self.name})" if "adds" in c else f"@implementation {cls}"
        weak = "objc_destroyWeak" in body or "objc_loadWeak" in body or "AssociatedObject" in body
        mine = {n: t for n, t in self.w.used.get(cls, {}).items() if re.search(rf"\b{n}\b", body)}  # where Darling's own class keeps what this adds to
        inside = ["", f"@interface {c['adds']} () {{", *(f"    {declare(self.fixed(t), n)};" for n, t in mine.items()), "}", "@end"] if mine else []
        helpers = [h for n, h in self.w.HELPERS.items() if h.split("(")[0].split("*")[-1] in body]
        extra = ["#import <objc/runtime.h>"] if weak else []
        extra += ["", "extern id objc_loadWeak(id *location);", "extern id objc_storeWeak(id *location, id object);", "extern void objc_destroyWeak(id *location);"] if "objc_destroyWeak" in body or "objc_loadWeak" in body else []
        return "\n".join([LICENSE, f"#import \"{self.name}Private.h\"" if cls in self.w.private else f"#import <{self.umbrella()}>", *self.beside(cls), *extra, *inside, "", *[h + "\n" for h in helpers], head, *([body] if body else []), "", "@end", ""])

    def beside(self, cls):
        """The class's own header, if the framework's main one doesn't bring it"""
        def reach(p, seen):
            for x in self.files.get(p, []):
                if x not in seen and x in self.files: seen.add(x); reach(x, seen)
            return seen
        at = next((d["in"] for d in self.decls if d["k"] in ("class", "category") and (d.get("n") == cls or cls.split("+")[0] in (d.get("n"), d.get("on")))), None)
        return [f"#import <{at}>"] if at and at != self.umbrella() and at in self.files and at not in reach(self.umbrella(), {self.umbrella()}) else []

    def umbrella(self): return f"{self.name}/{self.name}.h" if f"{self.name}/{self.name}.h" in self.files else next(iter(self.files))

    def constants(self):
        """The file with macOS's values, and functions that nobody has written yet"""
        out, self.odd = [], []
        self.w.fields, self.w.cls = {}, self.name
        for d in self.decls:
            if d["k"] == "var":
                n, t = d["n"], self.fixed(re.sub(r"\s+", " ", words(d["t"])))
                if self.exported is not None and n not in self.exported or n in self.dropped: continue
                if n not in self.known.constants:
                    self.odd.append((n, "macOS doesn't say what it is")); continue
                x, c = self.known.constants[n], self.i.code(d["t"])
                try:
                    if c.startswith("["): raise No("a list")
                    said = self.w.braces(x) if c.startswith("{") and isinstance(x, list) else f"CFSTR({text(x)})" if c == "^{__CFString=}" and isinstance(x, str) else f"@{text(x)}" if isinstance(x, str) else self.w.literal(x, d["t"])
                    if said.startswith("["): raise No("an object that has to be made")
                    const = "" if re.search(r"\bconst\b", d["t"]) else ""
                    whole = self.fixed(re.sub(r"\s+", " ", LOUD.sub("", re.sub(r"\b(_Nonnull|_Nullable|_Null_unspecified|__strong)\b", "", d["t"]))).strip())
                    out.append(f"{declare(whole, n)}{const} = {said};")
                except No as e: self.odd.append((n, str(e)))
        funcs = []
        for d in self.decls:
            if d["k"] == "function" and (self.exported is None or d["n"] in self.exported) and d["n"] not in self.dropped and not d.get("open"):
                args = [(self.shown(t)[0], a or f"value{k}") for k, (t, a) in enumerate(d["args"])]
                names = [a + "Value" if a in KEYWORDS else a for _, a in args]
                t = self.shown(d["t"])[0]
                funcs.append("\n".join([f"{declare(t, d['n'])}({', '.join(declare(x, a) for (x, _), a in zip(args, names)) or 'void'})", "{", f"    NSLog(@\"Stub called: {d['n']}\");", *([f"    return {self.failed(d['t'])};"] if self.i.code(d["t"]) != "v" else []), "}"]))
        self.functions, self.written = len(funcs), len(out)
        if not funcs and not out: return ""
        return "\n".join([LICENSE, f"#import <{self.umbrella()}>", "", *out, *(["", "\n\n".join(funcs)] if funcs else []), ""])

    def failed(self, t):
        """What a function gives that didn't do what it should"""
        said = plain(t)
        if said == "OSStatus": return "-4 /* unimpErr */"
        if said in ("kern_return_t", "IOReturn"): return "5 /* KERN_FAILURE */" if said == "kern_return_t" else "0xe00002c7 /* kIOReturnUnsupported */"
        return self.w.zero(t)

    def write(self):
        """{path: text}"""
        self.w.gone = {x[1:] for x in self.fixes["drop"] if len(x) == 4 and x[0] != "protocol"}  # members that the headers had to do without
        self.w.clash = self.fixes["ivar"]
        away = {x[1] for x in self.fixes["drop"] if len(x) == 2 and x[0] == "class"}
        got = self.w.write([c for c in (self.i.classes if self.only is None else self.only) if c not in away] if away else self.only)
        self.kept = {c: [(t, v, f) for t, v, f in kept] for c, (_, kept) in got.items()}
        out = {}
        for path in self.files:
            if not path.startswith(self.name + "/"): continue
            text_ = self.header(path)
            if path not in self.stays: out["include/" + path] = text_
            elif text_.strip() != self.stays[path].strip(): out["include/" + path] = self.in_c(text_, self.stays[path]) if self.name != "Foundation" else text_
        sources = []
        for cls, (body, _) in got.items():
            if "adds" in self.i.classes[cls] and not body: continue
            out[f"src/{cls}.m"] = self.implementation(cls, body); sources.append(f"src/{cls}.m")
        if only_constants := self.constants(): out[f"src/{self.name}.m"] = only_constants; sources.insert(0, f"src/{self.name}.m")
        self.sources = sources
        if self.w.private & set(got): out[f"src/{self.name}Private.h"] = "\n".join([LICENSE, "#import <Foundation/Foundation.h>", "", "/* The framework itself uses the initializers that its headers keep from programs */", "#undef NS_UNAVAILABLE", "#define NS_UNAVAILABLE", "", f"#import <{self.umbrella()}>", "",
            *(x for c, heads in sorted(self.w.declared_privately.items()) for x in (f"@interface {c} (Private)", *heads, "@end", ""))])
        return out

    def cmake(self, depends=("system", "objc", "Foundation"), version="1.0.0", compatible="1.0.0", letter="A"):
        n = self.name
        return "\n".join([f"project({n})", "", f"remove_sdk_framework({n})", "", f"set(DYLIB_COMPAT_VERSION \"{compatible}\")", f"set(DYLIB_CURRENT_VERSION \"{version}\")", "", f"set(FRAMEWORK_VERSION \"{letter}\")", "", f"generate_sdk_framework({n}", "    VERSION ${FRAMEWORK_VERSION}", f"    HEADER \"include/{n}\"", ")", "",
                          f"add_framework({n}", "    FAT", "    CURRENT_VERSION", "    VERSION ${FRAMEWORK_VERSION}", "", "    SOURCES", *(f"        {s}" for s in self.sources), "", "    DEPENDENCIES", *(f"        {d}" for d in depends), ")", "", f"target_include_directories({n} PRIVATE \"${{CMAKE_CURRENT_SOURCE_DIR}}/include\")", ""])


if __name__ == "__main__":
    s = Source(sys.argv[1])
    files = s.write()
    to = Path(sys.argv[2])
    for p, x in files.items():
        (to / p).parent.mkdir(parents=True, exist_ok=True); (to / p).write_text(x)
    (to / "CMakeLists.txt").write_text(s.cmake())
    print(len(files), "files", sum(map(len, files.values())) // 1024, "KB;", collections.Counter(v[0] for r in s.w.report.values() for v in r.values()), len(s.odd), "constants without a value", s.functions, "functions unfinished")
