#!/usr/bin/env python3
"""make.py MODULE FACE OUT: writes a Swift framework: every public type, function and property of macOS's one, with bodies of our own that follow from the shape and from what macOS answered.

FACE is MODULE.swiftinterface of a macOS SDK (read by face.py; it stays out of the repository). OUT gets the sources (OUT/MODULE.swift, OUT/Kept.swift) and OUT/report.json.
What is taken from elsewhere:  learned/MODULE.json  values that genuine macOS gave (ask.py): raw values of enumerations, constants       edges/MODULE*.swift  what was written by hand.
A declaration that stands in an edges file isn't generated. A line there "// instead of: NAME" leaves NAME (Type.member, as the report spells it) out as well.

The rules, first that fits:
  a property that an initializer is given by name is kept and handed out; so is one that is set
  a function that returns the type it belongs to returns the receiver; one that returns the type of one of its values returns that value (result builders)
  what can throw throws "isn't available here"; what returns nothing does nothing; everything else gives a neutral value (nil, empty, zero, the first case) and is counted as unfinished
  equality, hashing and coding follow from what is kept

compile() in build.py types the result against Darling's own modules and calls make() again with what didn't fit, until everything that is left compiles; what had to be left out is in the report."""
import json, re, sys
from functools import lru_cache
from pathlib import Path
from face import *
from learned import literal

here = Path(__file__).resolve().parent
KEEP = {"@frozen", "@propertyWrapper", "@resultBuilder", "@dynamicMemberLookup", "@dynamicCallable", "@discardableResult", "@MainActor", "@_Concurrency.MainActor", "@preconcurrency", "@globalActor", "@_marker", "@_disfavoredOverload", "@objc",
        "@nonobjc", "@objcMembers", "@_implements", "@_originallyDefinedIn", "@_nonSendable", "@available", "@NSCopying", "@Sendable", "@unchecked", "@_typeEraser", "@_unsafeInheritExecutor", "@_moveOnly", "@usableFromInline", "@safe", "@unsafe", "@concurrent", "@_nonEphemeral"}
SYNTHESIZED = {"hash", "hashValue", "==", "rawValue", "RawValue", "allCases", "AllCases", "!="}
WORDS = {"true", "false", "self", "in", "is", "default", "for", "where", "as", "repeat", "if", "switch", "case", "return", "extension", "protocol", "operator", "import", "init", "class", "struct", "enum", "func", "var", "let"}
BUILDER = {"buildBlock", "buildExpression", "buildOptional", "buildIf", "buildEither", "buildArray", "buildLimitedAvailability", "buildFinalResult", "buildPartialBlock"}


@dataclass
class Info:
    path: str
    kind: str
    decl: Decl
    stored: list = field(default_factory=list)
    computed: set = field(default_factory=set)
    above: list = field(default_factory=list)

    @property
    def keeps(self):
        return self.kind in ("struct", "class", "actor") and not any(a.startswith("@frozen") for a in self.decl.attrs)

    @property
    def generic(self):
        return bool(re.match(r"\w+\s+`?\w+`?\s*<", self.decl.head)) or bool(self.decl.more.get("within generic"))


@lru_cache(4)
def read(face):
    return parse(bare(face) if "/*" in face else face)


def clause(head):
    """(before, [inherited], where) of a type's or extension's head"""
    w = find(head, [" where "])
    where, head = (head[w:].strip(), head[:w]) if w >= 0 else ("", head)
    n = find(head, [":"])
    return (head[:n].strip(), split(head[n + 1:]), where) if n >= 0 else (head.strip(), [], where)


class Maker:
    def __init__(self, module, face, learned=None, edges=(), level=None, without=None, missing=(), stand_in=None, there="", also=(), low=(), donors=(), elsewhere=()):
        self.module = module
        self.elsewhere = {self.key(d) for text in elsewhere for d in read(text)[0] if d.kind == "func"}  # functions that macOS has here and Darling in a module below it
        self.low = low if module in low else ()  # Foundation itself is built on this module: it can only use what is below Foundation as well
        self.donors, self.grafted, self.needed = self.bodies(donors), {}, []
        self.stand_in = stand_in or {}
        self.there, self.has, self.fits, self.forms = {}, {}, {}, {}
        self.aids = self.helpers(donors)
        self.module, self.level, self.without, self.missing = module, level or {}, without or {}, set(missing)
        self.learned = learned  # learned.py: what macOS answered
        self.tops, self.notes = read(face)
        self.lines, self.infos, self.left, self.hand = [], {}, [], set()
        for text in edges:
            self.hand |= {m.strip() for m in re.findall(r"^\s*// instead of: (.+)$", text, re.M)}
        self.collect(self.tops, "")
        self.rules, self.notices = {}, []
        if there:
            self.known(read(there)[0], "")
        for path in also:  # what the compiler knew better: it is there, under another kind of declaration
            self.there.setdefault(path, "type")

    # Bodies that open source has: a declaration of the same name in the same type, with the same argument labels

    def bodies(self, donors):
        """donors: [(source text, credit)]. {(type, kind, name, labels): [(declaration, credit)]}"""
        out = {}
        for text, credit in donors:
            try:
                tops, _ = parse(bare(text))
            except (ValueError, IndexError, TypeError) as e:
                print(f"{self.module}: {credit} can't be read: {str(e)[:120]}", file=sys.stderr)
                continue
            for d in walk(tops):
                if d.kind in ("func", "init", "var", "let", "subscript") and (isinstance(d.body, str) or " = " in d.head) and not {"private", "fileprivate"} & set(d.mods):
                    try:
                        out.setdefault(self.donor_key(d), []).append((d, credit))
                    except (ValueError, IndexError):
                        pass
        return out

    @staticmethod
    def helpers(donors):
        """What the open sources wrote for themselves only: {name: text}, the types, functions and values of the first level that aren't public. A body that is taken brings along those that it names"""
        out = {}
        for text, _ in donors:
            text = bare(text)
            for m in re.finditer(r"^(?:@\w+(?:\([^)\n]*\))?\s+)*(?:(?:internal|nonisolated|final|indirect)\s+)*(?:enum|struct|class|actor|func|let|var)\s+(\w+)", text, re.M):
                at, line = text.find("{", m.end()), text.find("\n", m.end())
                block = "enum" in m[0] or "struct" in m[0] or "class" in m[0] or "actor" in m[0] or "func" in m[0]
                try:
                    whole = text[m.start():closing(text, at) + 1] if at >= 0 and (block or at < line) else text[m.start():line]
                except (ValueError, IndexError):
                    continue
                if "\n#if" not in whole and not m[0].startswith("@available"):
                    out.setdefault(m[1], whole)
        return out

    def bring(self, body):
        """The helpers that a text names, and what these name in turn"""
        for name, text in self.aids.items():
            if name not in self.needed and re.search(rf"\b{name}\b", body):
                self.needed.append(name)
                self.bring(text)

    def donor_key(self, d):
        up = d.up
        labels = tuple(p.label for p in signature(d).params) if d.kind in ("func", "init", "subscript") else ()
        return (re.sub(r"^NS(?=[A-Z])", "", re.sub(r"[`]|<.*", "", up.name).split(".")[-1]) if up else "", "var" if d.kind == "let" else d.kind, d.name.strip("`"), labels)

    def graft(self, d, info, depth):
        if not self.donors or d.kind not in ("func", "init", "var", "let", "subscript") or self.at(d, "donor") or self.at(d):
            return False
        found = self.donors.get(self.donor_key(d))
        if not found:
            return False
        if d.kind in ("func", "init", "subscript"):
            types = [self.loose(p.type) for p in signature(d).params]
            found = sorted(found, key=lambda x: [self.loose(p.type) for p in signature(x[0]).params] != types)
        donor, credit = found[0]
        if d.kind in ("var", "let"):
            if isinstance(donor.body, str):
                text = f"{self.attributes(d)}{self.modifiers(d, drop=('lazy',))}var {d.name}: {of_type(d)} {{ {donor.body} }}"
            elif info is None or info.kind not in ("struct", "class", "actor") or "static" in d.mods:
                n = find(donor.head, [" = "])
                text = f"{self.attributes(d)}{self.modifiers(d)}{d.kind} {d.name}: {of_type(d)} = {donor.head[n + 3:]}"
            else:
                return False
        else:
            body = donor.body if isinstance(donor.body, str) else None
            if body is None:
                return False
            names = [(a.name, b.name) for a, b in zip(signature(d).params, signature(donor).params) if a.name != b.name and b.name != "_"]
            body = "".join(f"let {b} = {a}; " for a, b in names) + body
            text = f"{self.attributes(d)}{self.modifiers(d)}{d.head} {{ {body} }}"
        self.put(text, d, "donor", depth)
        self.bring(text)
        self.grafted[self.full(d)] = credit
        return True

    # What there is

    def own(self, name):
        name = re.sub(r"<.*", "", name.strip())
        return name[len(self.module) + 1:] if name.startswith(self.module + ".") else name

    # What Darling has already (THERE: the interface of its own module, written by the compiler). Only what isn't there is written: missing types whole, missing members of types as extensions.

    def loose(self, t):
        """A type's spelling without what may differ between two ways to write the same"""
        t = re.sub(r"@[\w.]+(\([^)]*\))?\s*", "", t)
        t = re.sub(r"\b(any|inout|__owned|__shared|borrowing|consuming|sending|isolated|_const|where|nonisolated\(nonsending\))\s+", "", t)
        t = re.sub(r"\b[A-Za-z_]\w*\.(?=[A-Z_a-z])", "", t)
        t = re.sub(r"\bOptional<(\w+)>", r"\1?", t)
        return re.sub(r"\s+|`", "", t)

    def key(self, d):
        name = d.name.strip("`")
        if d.kind in ("func", "init", "subscript"):
            s = signature(d)
            where = ",".join(sorted(split(self.loose(s.where + "," + (clause(d.up.head)[2] if d.up and d.up.kind == "extension" else "")))))
            return (d.kind, name, tuple(p.label for p in s.params), tuple(self.loose(p.type) for p in s.params), self.loose(s.returns), where)
        return ("var" if d.kind == "let" else d.kind, name)

    def place(self, path):
        """The type that a member belongs to: ours by its path, others by their name without the module"""
        return path if path in self.infos or path in self.there else path.split(".", 1)[-1] if re.match(r"[A-Za-z_]\w*\.", path) else path

    def known(self, decls, path):
        for d in decls:
            if d.kind in ("struct", "class", "enum", "actor", "protocol"):
                p = f"{path}.{d.name}" if path else d.name
                self.there[p] = d.kind
                self.fits.setdefault(p, set()).update(self.loose(a) for a in clause(d.head)[1])
                self.known(d.body, p)
            elif d.kind == "extension":
                p = self.own(d.name)
                self.fits.setdefault(p if p in self.there else self.place(p), set()).update(self.loose(a) for a in clause(d.head)[1])
                self.known(d.body, p)
            elif d.kind not in ("import", "macro", "operator", "precedencegroup"):
                self.has.setdefault(self.place(path) if path else "", set()).add(self.key(d))
                if d.kind in ("func", "init"):
                    self.forms.setdefault((self.place(path) if path else "", d.kind, d.name.strip("`")), []).append(d)
            else:
                self.has.setdefault("", set()).add((d.kind, d.name))

    def present(self, d):
        """Does Darling have this declaration already?"""
        if not self.there and not self.has:
            return False
        up = d.up
        while up and "path" not in up.more:
            up = up.up
        return self.key(d) in self.has.get(self.place(up.more["path"]) if up else "", ()) if d.kind not in ("operator", "precedencegroup") else (d.kind, d.name) in self.has.get("", ())

    def collect(self, decls, path, generic=False):
        for d in decls:
            if d.kind in ("struct", "class", "enum", "actor", "protocol"):
                p = f"{path}.{d.name}" if path else d.name
                d.more["path"] = p
                d.more["within generic"] = generic
                i = self.infos[p] = Info(p, d.kind, d, above=clause(d.head)[1])
                self.members(i, d.body)
                self.collect(d.body, p, i.generic)
            elif d.kind == "extension":
                p = self.own(d.name)
                d.more["path"] = p
                self.collect(d.body, p, p in self.infos and self.infos[p].generic)
        if not path:
            for d in decls:
                if d.kind == "extension" and self.own(d.name) in self.infos:
                    i = self.infos[self.own(d.name)]
                    i.above += clause(d.head)[1]
                    self.members(i, d.body, True)

    def members(self, info, body, extension=False):
        for m in body:
            if m.kind in ("var", "let") and "static" not in m.mods and "class" not in m.mods:
                if not extension and m.body is None and info.kind != "protocol":
                    info.stored.append((m.name, of_type(m), m.kind))
                else:
                    info.computed.add(m.name)

    def is_class(self, name):
        name = self.own(name)
        if name in self.there:
            return self.there[name] in ("class", "actor")
        return (name in self.infos and self.infos[name].kind in ("class", "actor")) or name.split(".")[-1] == "NSObject" or bool(re.match(r"(AppKit\.)?NS[A-Z]\w*(View|Controller|Cell|Window|Item|Button|Field|Panel)$", name)) or name.endswith("OperationQueue") or name == "Foundation.Operation"

    # Another form of the same function that Darling has: many of macOS's functions differ from an older one in one argument only (a localized title, one more option)

    def siblings(self, d):
        """[(arguments of the call, [our parameters that it has no use for], what it gives back)], best first"""
        up = d.up
        while up and "path" not in up.more:
            up = up.up
        ours, out = signature(d), []
        static = bool({"static", "class"} & set(d.mods))
        for c in self.forms.get((self.place(up.more["path"]) if up else "", d.kind, d.name.strip("`")), ()):
            theirs = signature(c)
            if static != bool({"static", "class"} & set(c.mods)) or ("throws" in theirs.effects and "throws" not in ours.effects) or ("async" in theirs.effects and "async" not in ours.effects) or (d.kind == "init" and re.match(r"init[?!]", c.head) and not re.match(r"init[?!]", d.head)):
                continue
            texts = {n for n, k in re.findall(r"(\w+)\s*:\s*(?:Swift\.)?(StringProtocol)\b", c.head)}
            left, given, odd, fits = list(ours.params), [], 0, True
            for q in theirs.params:
                p = next((p for p in left if p.label == q.label), None)
                a, b = (self.loose(self.plain(p.type)), self.loose(self.plain(q.type))) if p else ("", "")
                if p and p.label == "_" and a != b and a + "?" != b and "LocalizedStringResource" not in a and not (re.fullmatch(r"[A-Z]\w?\d?", a) or re.fullmatch(r"[A-Z]\w?\d?", b) or b.startswith("some")):
                    p = None
                if p is None:
                    if q.default:
                        continue
                    fits = False
                    break
                left.remove(p)
                value = f"`{p.name}`" if p.name in WORDS else p.name
                if a != b and a.rstrip("?") == "LocalizedStringResource":
                    if b.rstrip("?") == "LocalizedStringKey":
                        fits = False
                        break
                    value = "Swift.String(localized: " + value + ")" if not a.endswith("?") else value + ".map { Swift.String(localized: $0) }"
                    odd += 1
                elif a != b and a + "?" != b:
                    odd += 3 if not re.fullmatch(r"[A-Z]\w?\d?", a) else 1
                if "@autoclosure" in p.type:
                    value += "()"
                given.append((f"{q.label}: " if q.label != "_" else "") + ("&" if p.type.strip().startswith("inout ") else "") + value)
            if not fits or (not given and ours.params and len(left) > 1) or (odd > 6):
                continue
            tries = ("try " if "throws" in theirs.effects else "") + ("await " if "async" in theirs.effects else "")
            out.append((len(left) * 4 + odd, tries, ", ".join(given), [p.label if p.label != "_" else p.name for p in left], theirs.returns))
        return [x[1:] for x in sorted(out, key=lambda x: x[0])][:6]

    def forward(self, d, info, depth):
        """Hands a function or an initializer on to another form of it that Darling has"""
        n = self.at(d, "sibling")
        if d.kind not in ("func", "init") or not self.forms or self.at(d) or n > 5:
            return False
        found = self.siblings(d)
        if n >= len(found):
            return False
        tries, given, unused, returns = found[n]
        what = self.full(d).replace("`", "")
        said = f'_unfinished("{what} ignores {", ".join(unused)}"); ' if unused else ""
        if d.kind == "init":
            call = f"{tries}self.init({given})"
        else:
            call = ("return " if signature(d).returns not in ("", "()", "Swift.Void", "Void") else "") + f"{tries}{'self.' if d.up else self.module + '.'}{d.name}({given})"
        self.put(f"{self.attributes(d)}{self.modifiers(d)}{d.head} {{ {said}{call} }}", d, "sibling", depth)
        return True

    # How finished each declaration is

    def finished(self):
        """[(name, argument labels or None, how, line in the interface)]. how: real (follows from the shape, from open source, from macOS's answers, or from hand), kept (hands out what it was given), partly (another form of the function does it, without all arguments),
        neutral (says "unfinished" and answers with nothing), throws (says that it isn't available), missing (ends the program)"""
        by, out = {}, {}
        for t, at in self.lines:
            if at:
                by.setdefault(at[:2], []).append((t, at[2]))
        for d in walk(self.tops):
            if d.kind not in ("func", "init", "subscript", "var", "let") or (d.line, d.name) not in by:
                continue
            text = " ".join(t for t, _ in by[(d.line, d.name)])
            how = "real" if any(p == "donor" for _, p in by[(d.line, d.name)]) else "partly" if any(p == "sibling" for _, p in by[(d.line, d.name)]) and " ignores " in text else "missing" if "_missing(" in text else "throws" if "throw _error(" in text else "neutral" if "_unfinished(" in text else "kept" if "_kept.get(" in text else "real"
            out[(d.line, d.name)] = (self.full(d), [p.label for p in signature(d).params] if d.kind in ("func", "init", "subscript") else None, how, d.line)
        return list(out.values())

    # Writing

    def put(self, text, d, part="body", depth=0):
        for t in text.split("\n"):
            self.lines.append(("  " * depth + t, (d.line, d.name, part) if d else None))

    def at(self, d, part="body"):
        n = self.level.get((d.line, d.name, part), 0)
        return n

    def leave(self, d, why):
        self.left.append({"name": self.full(d), "line": d.line, "kind": d.kind, "why": why, "clients": d.inline})

    def full(self, d):
        up = d.up
        while up and "path" not in up.more:
            up = up.up
        return f"{up.more['path']}.{d.name}" if up else d.more.get("path", d.name)

    def attributes(self, d):
        out = []
        for a in d.attrs:
            name = re.match(r"@[\w.]+", a)[0]
            if name == "@available":
                continue
            if name == "@_originallyDefinedIn":
                m = re.match(r'@_originallyDefinedIn\(module:\s*"(\w+)"', a)
                platforms = [p.strip() for p in a[a.index(",") + 1:-1].split(",")] if "," in a else []
                if any(p.startswith(("macOS", "OSX", "anyAppleOS")) for p in platforms) and not any(x.startswith("@_originally") for x in out):
                    out += ["@available(macOS 10.15, *)", f'@_originallyDefinedIn(module: "{m[1]}", macOS 99.0)']
                continue
            if name == "@_functionBuilder":
                out.append("@resultBuilder")
            if name in KEEP:
                out.append(a)
        if d.kind == "func" and d.up is None and "@_disfavoredOverload" not in out and self.key(d) in self.elsewhere:  # both are visible to whoever imports both: the one that was there first is meant
            out.append("@_disfavoredOverload")
        return " ".join(out) + (" " if out else "")

    def modifiers(self, d, drop=()):
        return " ".join(m for m in d.mods if m not in drop) + (" " if [m for m in d.mods if m not in drop] else "")

    def write(self):
        module = self.module
        self.put(f"// {module}: written by lab/factory/swift/make.py. The names and types are those of macOS's public interface, the bodies are ours; see Kept.swift. Don't change it by hand: what is", None)
        self.put(f"// written by hand belongs in edges/{module}.swift.", None)
        credits = self.notices or []
        for c in credits:
            self.put("// " + c, None)
        for name in self.imports():
            self.put(name, None)
        for d in self.tops:
            if d.kind != "import":
                self.one(d, None, 0)
        own = {d.name for d in self.tops}
        for name in self.needed:
            if name not in own:
                self.put(self.aids[name], None)
        return "\n".join(t for t, _ in self.lines) + "\n"

    def imports(self):
        out = []
        for d in self.tops:
            if d.kind == "import":
                name = d.name.split(".")[0]
                if name in (self.module, "Swift", "SwiftOnoneSupport", "_StringProcessing", "_SwiftConcurrencyShims") or name in self.missing or (self.low and name not in self.low and name != "_Concurrency"):
                    continue
                exported = any(a.startswith("@_exported") for a in d.attrs)
                line = ("@_exported " if exported else "") + f"public import {name}"  # what a public declaration names has to come from a public import
                if line not in out:
                    out.append(line)
        if not self.low and not any(re.search(r"\bimport Foundation$", l) for l in out):
            out.append("public import Foundation")
        return out

    def one(self, d, info, depth):
        """One declaration; info: the type it belongs to, if it is one of ours"""
        if self.full(d) in self.hand or (d.kind in ("func", "init") and self.full(d) + "(" + "".join((p.label if p.label != "_" else "_") + ":" for p in signature(d).params) + ")" in self.hand):
            return
        level, kind = self.at(d), (signature(d).returns if d.kind == "func" else of_type(d) if d.kind == "var" else "")
        if kind.startswith("some ") and 0 < level < 1000:  # another type that could stand for it
            level = 0 if level // 10 < len(self.some(d, kind) or []) else 2
        if level >= 2 or self.at(d, "head") >= 2:
            self.leave(d, self.rules.get((d.line, d.name), "didn't compile"))
            return
        if d.kind == "macro" or d.kind not in ("struct", "class", "enum", "actor", "protocol", "extension") and self.present(d):
            return
        if d.inline and re.search(r"(->|:)\s*(\()?some ", d.head) and d.kind in ("var", "func"):  # applications bring their own copy, and its type is known to them only
            return
        if self.graft(d, info, depth):
            return
        getattr(self, "write_" + d.kind, self.verbatim)(d, info, depth)

    def verbatim(self, d, info, depth):
        self.put(self.attributes(d) + self.modifiers(d) + d.head + (" { " + " ".join(d.body.split()) + " }" if isinstance(d.body, str) else ""), d, depth=depth)

    def write_type(self, d, info, depth):
        path = d.more["path"]
        me = self.infos[path]
        before, above, where = clause(d.head)
        lost = self.without.get((d.line, d.name), set())
        if path in self.there:
            return self.additions(d, me, above, where, lost, depth)
        above = [a for a in above if not self.lost(a, lost)]
        head = before + (" : " + ", ".join(above) if above else "") + (" " + where if where else "")
        self.put(self.attributes(d) + self.modifiers(d) + head + " {", d, "head", depth)
        if d.kind == "protocol":
            for m in d.body:
                self.requirement(m, depth + 1)
        else:
            if me.keeps and not self.heir(me) and self.at(d, "kept") < 1:
                self.put("internal var _kept = _Kept()", d, "kept", depth + 1)
            if any(a.startswith(("@resultBuilder", "@_functionBuilder")) for a in d.attrs) and not self.builds(me):
                self.put("public static func buildBlock() {}", d, "builder", depth + 1)
            made = me.kind in ("struct", "class", "actor") and self.at(d, "make") < 1
            if made:
                self.maker(d, me, depth + 1)
            seen = {}
            for m in d.body:
                self.one(m, me, depth + 1)
        self.put("}", d, "head", depth)
        if d.kind == "protocol" and self.stand_in.get(path):
            self.waiting = getattr(self, "waiting", []) + [(d, path)]
        if d.kind in ("struct", "class", "actor", "enum") and self.at(d, "make") < 1:
            self.pending = getattr(self, "pending", [])
            self.pending.append((d, me))
        if depth == 0:
            self.flush()

    def additions(self, d, me, above, where, lost, depth):
        """What a type that Darling has lacks of macOS's: members and conformances, as an extension"""
        path = d.more["path"]
        above = [] if d.kind == "protocol" else [a for a in above if self.loose(a) not in self.fits.get(path, ()) and not self.lost(a, lost) and not self.is_class(a) and re.sub(r"^Swift\.", "", a) not in ("String", "Int", "UInt", "Int32", "UInt32", "UInt8")]
        before = len(self.lines)
        keeps = Info(path, "there", d)
        if d.kind == "protocol":  # nothing can be asked for in addition: applications' own types wouldn't have it
            for m in d.body:
                if m.kind not in ("associatedtype",) and not self.present(m):
                    self.leave(m, "Darling's own protocol doesn't ask for it")
            return
        out = depth and "nested"
        kept, self.lines = self.lines, []
        for m in d.body:
            if m.kind == "case":
                if not self.present(m):
                    self.leave(m, "Darling's own enumeration doesn't have the case")
            elif m.kind != "deinit":
                self.one(m, keeps, 1)
        members, self.lines = self.lines, kept
        self.waiting_there = getattr(self, "waiting_there", [])
        if members or above:
            block = [(f"extension {self.module}.{path}" + (" : " + ", ".join(above) if above else "") + " {", (d.line, d.name, "head")), *members, ("}", (d.line, d.name, "head"))]
            if depth:
                self.waiting_there += block
            else:
                self.lines += block
        if depth == 0:
            self.lines += self.waiting_there
            self.waiting_there = []
            self.flush()

    write_struct = write_class = write_enum = write_actor = write_protocol = write_type

    def defaults(self, d, path):
        """Bodies for the requirements of a protocol that types conform to without showing how (what fulfils them isn't public in macOS)"""
        wanted = self.stand_in.get(path)
        if not wanted:
            return
        generic = f"extension {self.module}.{path}"
        self.put(generic + " {", None)
        for m in d.body:
            if m.name.strip("`") not in wanted or m.kind not in ("var", "func", "init", "subscript") or self.at(m) >= 2 or self.at(m, "default") >= 1:
                continue
            copy = Decl(m.kind, m.name, [a for a in m.attrs if not a.startswith("@objc")], ["public", *[x for x in m.mods if x != "public"]], m.head, m.body, m.line, Decl("extension", path, [], [], generic, [], 0, None, False, {"path": path}))
            before = len(self.lines)
            getattr(self, "write_" + m.kind)(copy, None, 1)
            self.lines[before:] = [(t, (m.line, m.name, "default")) for t, _ in self.lines[before:]]
        self.put("}", None)

    def lost(self, a, lost):
        a = re.sub(r"@\w+\s+", "", a).strip()
        return any(a == x or a.split(".")[-1].split("<")[0] == x.split(".")[-1].split("<")[0] for x in lost)

    def heir(self, me):
        """Does a class get what is kept from a class above it in the framework?"""
        return me.kind == "class" and any(self.own(a) in self.infos and self.infos[self.own(a)].kind == "class" for a in clause(me.decl.head)[1][:1])

    def builds(self, me):
        """Is a block function of a result builder left?"""
        def there(m):
            return m.kind == "func" and m.name in ("buildBlock", "buildPartialBlock") and self.at(m) < 2 and not (m.inline and re.search(r"->\s*some ", m.head))
        bodies = [me.decl.body] + [d.body for d in self.tops if d.kind == "extension" and self.own(d.name) == me.path and not clause(d.head)[2]]
        return any(there(m) for b in bodies for m in b)

    def flush(self):
        for d, me in getattr(self, "pending", []):
            if d.kind == "class" and self.kin(d):
                continue
            if d.kind == "enum":
                case = next((c for c in d.body if c.kind == "case" and self.at(c) < 2), None)
                if not case:
                    continue
                payload = re.match(r"case\s+`?\w+`?\s*\((.*)\)\s*$", case.head)
                if payload:
                    args = []
                    for p in split(payload[1]):
                        n = find(p, [":"])
                        args.append((p[:n].split()[0] + ": " if n >= 0 and not p.startswith("_") else "") + f'_neutral("{me.path}.{case.name}")')
                    value = f".{case.name}({', '.join(args)})"
                else:
                    value = f".{case.name}"
            else:
                value = "Self(_make: ())" if d.kind == "struct" else "_made() as! Self" if d.kind == "class" else f"{self.module}.{me.path}(_make: ()) as! Self" if not me.generic else f"{d.name}(_make: ()) as! Self"
            self.put(f"extension {self.module}.{me.path}: _Makeable {{ static func _make() -> Self {{ {value} }} }}", d, "make")
        self.pending = []
        for d, path in getattr(self, "waiting", []):
            self.defaults(d, path)
        self.waiting = []

    def maker(self, d, me, depth):
        above = clause(d.head)[1]
        parent = above[0] if above and d.kind == "class" and self.is_class(above[0]) else None
        body = "; ".join(f'self.{n} = _neutral("{me.path}.{n.strip("`")}")' for n, t, k in me.stored if not self.dropped(d, n))
        end = "" if not parent else ("; super.init(_make: ())" if self.own(parent) in self.infos else "; super.init()")
        over = "override " if self.kin(d) else ""
        self.put(f"{over}internal init(_make: Void) {{ {body}{end} }}".replace("{ ; ", "{ "), d, "make", depth)
        if d.kind == "struct" and me.keeps and self.learned:
            self.put("internal init(_make: Void, _ kept: [Swift.String: Any]) { self.init(_make: ()); _kept.values = kept }", d, "make", depth)
        if d.kind == "class":
            self.put(f"{over}internal class func _made() -> Any {{ {d.name}(_make: ()) }}" if "final" not in d.mods or over else f"internal static func _made() -> Any {{ {d.name}(_make: ()) }}", d, "make", depth)

    def kin(self, d):
        """Is the class above it one of those written here?"""
        above = clause(d.head)[1]
        up = self.own(above[0]) if above and d.kind == "class" else ""
        return up in self.infos and self.infos[up].kind == "class" and up not in self.there and self.at(self.infos[up].decl, "make") < 1

    def dropped(self, d, name):
        return any(m.name == name and m.kind in ("var", "let") and self.at(m) >= 2 for m in d.body)

    def write_extension(self, d, info, depth):
        path = d.more["path"]
        me = self.infos.get(path) if path not in self.there else Info(path, "there", self.infos[path].decl if path in self.infos else d)
        before, above, where = clause(d.head)
        lost = self.without.get((d.line, d.name), set())
        there = self.fits.get(path if path in self.there else self.place(path), ())
        kept = [a for a in above if not self.lost(a, lost) and self.loose(a) not in there]
        if (self.there or self.has) and not kept and not any(m.kind in TYPES or not self.present(m) for m in d.body):
            return
        if above and not kept and not d.body:
            self.leave(d, "conformance to " + ", ".join(sorted(lost)))
            return
        self.put(self.attributes(d) + self.modifiers(d) + before + (" : " + ", ".join(kept) if kept else "") + (" " + where if where else "") + " {", d, "head", depth)
        for m in d.body:
            self.one(m, me, depth + 1) if m.kind not in TYPES or m.kind != "extension" else None
        self.put("}", d, "head", depth)
        if depth == 0:
            self.flush()

    def requirement(self, m, depth):
        if self.at(m) >= 2:
            self.leave(m, "requirement that didn't compile")
            return
        block = ""
        if isinstance(m.body, str):
            block = " { " + " ".join(m.body.split()) + " }"
        self.put(self.attributes(m) + self.modifiers(m) + m.head + block, m, depth=depth)

    def write_case(self, d, info, depth):
        raw = self.learned.raw(info.path, d.name.strip("`")) if info and self.learned else None
        kind = next((a for a in clause(info.decl.head)[1] if re.sub(r"^Swift\.", "", a) in ("String", "Int", "UInt", "Int32", "UInt32", "UInt8", "Int8", "Int16", "UInt16", "Int64", "UInt64", "Character")), None) if info else None
        self.put(d.head + (f" = {literal(raw) if isinstance(raw, str) else raw}" if kind and raw is not None and "=" not in d.head else ""), d, depth=depth)

    def write_deinit(self, d, info, depth):
        self.put("deinit {}", d, depth=depth)

    def write_typealias(self, d, info, depth):
        if info and info.kind == "enum" and d.name in SYNTHESIZED and self.raw(info):
            return
        if "@_opaqueReturnTypeOf" in d.head:  # follows from the property or function with that result
            return
        self.put(self.attributes(d) + self.modifiers(d) + d.head, d, depth=depth)

    def raw(self, info):
        return any(re.sub(r"^Swift\.", "", a) in ("String", "Int", "UInt", "Int32", "UInt32", "UInt8", "Int8", "Int16", "UInt16", "Int64", "UInt64", "Character") for a in clause(info.decl.head)[1])

    def some(self, d, returns):
        """The types that can stand for "some P", to be tried one after another: structures of the framework that conform to P, with the types at hand where they need some"""
        parts = [x for x in split(re.sub(r"^some\s+", "", returns), " & ") if x.split(".")[-1] not in ("Sendable", "Copyable", "Escapable", "SendableMetatype")]
        m = re.match(r"([\w.]+)", parts[0]) if parts else None
        if not m:
            return ["Swift.Int"]
        inside = re.search(r"^[\w.]+<(.*)>$", parts[0])
        plain = m[1].split(".")[-1]
        if plain in ("Sequence", "Collection", "BidirectionalCollection", "RandomAccessCollection", "MutableCollection", "RangeReplaceableCollection") and inside:
            return [f"[{split(inside[1])[0]}]"]
        if plain == "AsyncSequence" and inside:
            kinds = split(inside[1])
            return [f"_Concurrency.AsyncStream<{kinds[0]}>"] if len(kinds) < 2 or kinds[1] == "Swift.Never" else [f"_Concurrency.AsyncThrowingStream<{kinds[0]}, {kinds[1]}>"]
        wanted = self.own(m[1])
        if wanted.split(".")[-1] == "View":
            return ["SwiftUI.EmptyView"]
        if not hasattr(self, "conformers"):
            self.conformers = {}
            for i in self.infos.values():
                for a in i.above:
                    self.conformers.setdefault(self.own(re.sub(r"@\w+\s+", "", a)), []).append(i)
        def below(p, seen=()):
            for i in self.conformers.get(p, []):
                if i.kind == "protocol" and i.path not in seen:
                    yield from below(i.path, (*seen, i.path))
                elif i.kind in ("struct", "enum"):
                    yield i
        found = list(dict.fromkeys(i.path for i in below(wanted)))
        inside = re.search(r"<(.*)>$", returns)
        types = [inside[1]] if inside else []
        up = d.up
        while up is not None:
            if up.kind == "extension":
                types += ["Self"]
            types += re.findall(r"[<,]\s*(\w+)", re.match(r"\w+\s+[\w.`]+\s*(<[^{]*?>)?", up.head)[1] or "")
            up = up.up
        out = [f"{self.module}.{p}" for p in found if not self.infos[p].generic]
        for p in found:
            if self.infos[p].generic and "." not in p:
                count = len(split(re.search(r"<(.*?)>", self.infos[p].decl.head)[1]))
                if count == 1:
                    out += [f"{self.module}.{p}<{t}>" for t in dict.fromkeys(types + ["Self"])]
        return out[:12]

    def modifies(self, d, returns):
        """Is it a function of a protocol's extension that gives back "some P" of that protocol? Then the receiver itself will do."""
        up = d.up
        if not up or up.kind != "extension":
            return False
        kinds = {re.sub(r"<.*", "", x).split(".")[-1] for x in split(re.sub(r"^some\s+", "", returns), " & ")}
        name = up.name.split(".")[-1]
        me = self.infos.get(self.own(up.name))
        protocol = me.kind == "protocol" if me else self.there.get(self.own(up.name)) == "protocol" or name in ("View", "Scene")
        return protocol and name in kinds

    def opaque(self, d, returns, what):
        candidates = self.some(d, returns) or []
        n = self.at(d) // 10
        if n >= len(candidates):
            return f"_missing({what})"
        return "return SwiftUI.EmptyView()" if "EmptyView" in candidates[n] else f"_unfinished({what}); return _neutral({what}) as {candidates[n]}"

    # Bodies

    def named(self, d):
        return f'"{self.full(d).strip("`")}"'

    def constant(self, d):
        """What macOS answered for a constant, as source text"""
        if not self.learned or self.at(d, "learned") or not ({"static", "class"} & set(d.mods)):
            return None
        name = self.full(d).replace("`", "")
        value, seen = self.learned.constant(name, of_type(d))
        if value is not None:
            return value
        path = name.rpartition(".")[0] if of_type(d) == "Self" else self.own(of_type(d))
        i = self.infos.get(path)
        if seen is not None and i and i.kind == "struct" and i.keeps and path not in self.there and self.at(i.decl, "make") < 1 and not i.generic:  # what can be seen of it, and that it is another one than the others
            parts = [f'"{p}": {s}' for p, s in sorted(seen.items())] + [f'"": "{name}"']
            return f"{self.module}.{path}(_make: (), [{', '.join(parts)}])"
        return None

    def write_var(self, d, info, depth):
        if d.name.startswith("$"):  # belongs to the property wrapper, which isn't applied here
            self.leave(d, "projected value")
            return
        kind, static, type_, what = d.kind, "static" in d.mods or "class" in d.mods, of_type(d), self.named(d)
        name = d.name
        if info and info.kind == "enum" and name in SYNTHESIZED and (name != "rawValue" or self.raw(info)) and (name != "allCases" or not any("(" in c.head for c in info.decl.body if c.kind == "case")):
            return
        block = accessors(d.body) if isinstance(d.body, str) else None
        if block is None and info and info.kind == "there" and not static:
            block = {"get": "", "set": ""} if kind == "var" else {"get": ""}
        if info and info.kind == "there" and d.up.kind != "extension":
            d = Decl("var", d.name, [a for a in d.attrs if not a.startswith("@NSCopying")], [m for m in d.mods if m not in ("weak", "unowned", "final", "override")], d.head, d.body, d.line, d.up, d.inline, d.more)
        mods = self.modifiers(d, drop=("lazy", "dynamic") + (("nonisolated(unsafe)",) if block else ()))
        head = self.attributes(d) + mods
        if self.at(d) == 1:
            if block is None and not static:
                self.leave(d, "stored property that didn't compile")
                return
            self.put(f"{head}var {name}: {type_} {{ get {{ _missing({what}) }}{' set { }' if block and 'set' in block else ''} }}", d, depth=depth)
            return
        if block is None:
            if static:
                value = self.constant(d)
                generic = info.generic if info else False
                value = value or f"_neutral({what})"
                if generic or (info and info.kind in ("protocol", "there")) or (info is None and d.up and d.up.kind == "extension"):
                    self.put(f"{head}var {name}: {type_} {{ {value} }}", d, "learned" if self.constant(d) else "body", depth)
                else:
                    self.put(f"{head}{kind} {name}: {type_} = {value}", d, "learned" if self.constant(d) else "body", depth)
            elif d.up is None:
                self.put(f"{head}{kind} {name}: {type_} = {self.constant(d) or f'_neutral({what})'}", d, depth=depth)
            else:
                self.put(f"{head}{kind} {name}: {type_}", d, depth=depth)
            return
        get = next((v for k, v in block.items() if k in ("get", "_read", "read", "yielding read", "unsafeAddress", "borrow")), None)
        set_ = next((v for k, v in block.items() if k in ("set", "_modify", "modify", "unsafeMutableAddress", "mutate")), None)
        kept = info is not None and info.keeps and not static
        get = "" if get is None else get
        value, part = self.constant(d), "body"
        if value:
            body, part = value, "learned"
        elif name == "hashValue":
            body = "var h = Hasher(); hash(into: &h); return h.finalize()"
        elif "throws" in get:
            body = f"throw _error({what})" if not type_.startswith("some ") else f"if _no {{ {self.opaque(d, type_, what)} }}; throw _error({what})"
        elif type_.startswith("some "):
            body = self.opaque(d, type_, what)
        elif type_ == "Swift.Never":
            body = "fatalError()"
        elif name in ("description", "debugDescription", "localizedDescription") and info and info.kind == "enum":
            body = '_caseName(self)'
        elif kept and "actor" not in info.kind:
            body = f'_kept.get("{name.strip("`")}", {what})'
        elif not static and info and info.kind == "enum" and self.table(d, info):
            body, part = self.table(d, info), "learned"
        else:
            body = f"_unfinished({what}); return _neutral({what})"
        effects = " ".join(w for w in re.findall(r"async|throws(?:\([^)]*\))?", get))
        change = " ".join(w for w in re.findall(r"\b(?:mutating|nonisolated)\b", get))
        text = f"{(change + ' ') if change else ''}get{' ' + effects if effects else ''} {{ {body} }}"
        if set_ is not None:
            nonmutating = "nonmutating" in (set_ or "")
            keep = f'_kept.keep("{name.strip("`")}", newValue)' if kept and "actor" not in info.kind and not (nonmutating and info.kind == "struct") else ("" if not nonmutating else f"_unfinished({what})")
            text += f" {'nonmutating ' if nonmutating else ''}set {{ {keep} }}"
        self.put(f"{head}var {name}: {type_} {{ {text} }}", d, part, depth)

    write_let = write_var

    def table(self, d, info):
        """A property of an enumeration that macOS gave for each case"""
        values = self.learned.table(self.full(d).replace("`", ""), of_type(d)) if self.learned and not self.at(d, "learned") else None
        if not values:
            return None
        cases = [c for c in info.decl.body if c.kind == "case" and self.at(c) < 2]
        rest = "" if all(c.name.strip("`") in values for c in cases) else f"; default: _unfinished({self.named(d)}); return _neutral({self.named(d)})"
        return "switch self { " + "; ".join(f"case .{c.name}: return {values[c.name.strip('`')]}" for c in cases if c.name.strip("`") in values) + rest + " }"

    def write_subscript(self, d, info, depth):
        s, what = signature(d), self.named(d)
        block = accessors(d.body) or {"get": ""}
        text = f"get {{ _missing({what}) }}" if self.at(d) else f"get {{ _unfinished({what}); return _neutral({what}) }}"
        if any("throws" in v for v in block.values()):
            text = f"get throws {{ throw _error({what}) }}"
        if any(k in ("set", "_modify", "modify") for k in block):
            text += f" set {{ _unfinished({what}) }}" if "nonmutating" not in block.get("set", "") else f" nonmutating set {{ _unfinished({what}) }}"
        self.put(self.attributes(d) + self.modifiers(d) + d.head + " { " + text + " }", d, depth=depth)

    def plain(self, t):
        """A value's type as it is inside of the function: without inout, @escaping and the like"""
        t = re.sub(r"^(?:(?:@escaping|@autoclosure|@Sendable|@_inheritActorContext|@_implicitSelfCapture|@isolated\(any\)|sending|consuming|borrowing|__owned|__shared|inout|isolated|_const)\s+|@[\w.]+(?:<[^>]*>)?\s+)+", "", t)
        return t.strip()

    def write_init(self, d, info, depth):
        s, what = signature(d), self.named(d)
        in_type = d.up and d.up.kind != "extension"
        mods = self.modifiers(d, drop=("convenience",) if in_type else ())
        names = [p.label for p in s.params]
        if info and info.kind == "enum" and names == ["rawValue"] and self.raw(info):
            return
        head = self.attributes(d) + mods + d.head
        if self.at(d) == 1:
            self.put(f"{head} {{ _missing({what}) }}", d, depth=depth)
            return
        given = {}
        for p in s.params:
            t = self.plain(p.type)
            if "inout " in p.type or t.startswith("repeat ") or "each " in p.type:
                continue
            closure = "->" in t and find(t, ["->"]) >= 0
            if closure and "@escaping" not in p.type and not t.endswith("?"):
                continue
            for n in {p.name, p.label} - {"_"}:
                given[n.strip("`")] = (f"`{p.name}`" if p.name in ("true", "false", "self", "in", "is", "default", "for", "where", "as", "repeat", "if", "switch", "case", "return") else p.name, t + ("..." if t.endswith("...") else ""), closure)
        body = []
        if info is None or info.kind in ("enum", "protocol", "there"):
            if self.forward(d, info, depth):
                return
            text = f"self = _neutral({what})"
            if "throws" in s.effects:
                text = f"throw _error({what})"
            elif re.match(r"init\?", d.head):
                text = "return nil"
            if (info is None or info.kind == "there") and d.up and (self.is_class(d.up.more.get("path", d.up.name)) or "convenience" in d.mods) or (d.up and "Self : AnyObject" in d.up.head):
                text = "self.init()"
            self.put(f"{head} {{ _unfinished({what}); {text} }}", d, depth=depth)
            return
        if info.kind == "class" and not in_type:
            self.put(f"{head} {{ self.init(_make: ()) }}", d, depth=depth)
            return
        rules = self.learned.rules(info.path, d) if self.learned and in_type and not self.at(d, "learned") and info.kind in ("class", "struct") else {}
        if names == ["from"] and "Decoder" in s.params[0].type:
            body.append(f"let c = try {s.params[0].name}.container(keyedBy: _Name.self)")
            body += [f'self.{n} = try _decoded(c, "{n.strip("`")}", "{info.path}.{n.strip("`")}")' for n, t, k in info.stored if not self.dropped(info.decl, n)]
        elif info.kind in ("class", "struct", "actor"):
            for n, t, k in info.stored:
                if self.dropped(info.decl, n):
                    continue
                m = given.get(n.strip("`"))
                how, value = rules.get(n.strip("`"), (None, None))
                if how == "is" and value in given and (given[value][1] == t or given[value][1] + "?" == t):
                    m = given[value]
                elif how == "begins with" and not m:
                    body.append(f"self.{n} = {value}")
                    continue
                if m and (m[1] == t or m[1] + "?" == t):
                    body.append(f"self.{n} = {m[0]}")
                elif m:
                    body.append(f'self.{n} = _fit({m[0]}, "{info.path}.{n.strip("`")}")')
                else:
                    body.append(f'self.{n} = _neutral("{info.path}.{n.strip("`")}")')
        above = clause(info.decl.head)[1]
        if info.kind == "class" and in_type and above and self.is_class(above[0]):
            body.append("super.init(_make: ())" if self.own(above[0]) in self.infos else "super.init()")
        if info.keeps and info.kind != "actor":
            for n, (var, t, closure) in given.items():
                if n not in {x[0].strip("`") for x in info.stored}:
                    body.append(f'_kept.keep("{n}", {var})')
            kinds = {m.name.strip("`"): of_type(m) for m in (self.learned.asker.members[info.path] if rules else ()) if m.kind in ("var", "let")}
            for n, (how, value) in sorted(rules.items()):
                if n not in {x[0].strip("`") for x in info.stored} and (how != "is" or value != n) and n in kinds:
                    value = given[value][0] if how == "is" and value in given else value if how == "begins with" else None
                    if value is not None:
                        body.append(f'_kept.keep("{n}", ({value}) as {kinds[n]})')
        self.put(f"{head} {{ {'; '.join(body)} }}", d, "learned" if rules else "body", depth)

    def write_func(self, d, info, depth):
        s, what, name = signature(d), self.named(d), d.name.strip("`")
        if info and info.kind == "enum" and name in SYNTHESIZED:
            return
        head = self.attributes(d) + self.modifiers(d) + d.head
        if self.at(d) == 1:
            self.put(f"{head} {{ _missing({what}) }}", d, depth=depth)
            return
        returns, static = s.returns, "static" in d.mods or "class" in d.mods
        me = {self.module + "." + info.path, info.path, "Self"} if info else {"Self"}
        bare = re.sub(r"<.*>$", "", returns)
        same = next((p for p in s.params if self.plain(p.type) == returns and "inout" not in p.type), None)
        fields = [n for n, t, k in info.stored if not self.dropped(info.decl, n)] if info else []
        if name == "==" and info and info.kind in ("struct", "class"):
            a, b = [p.name for p in s.params]
            tests = [f"_same({a}.{n}, {b}.{n})" for n in fields] + ([f"_same({a}._kept, {b}._kept)"] if info.keeps else [])
            body = " && ".join(tests) or "true"
        elif name == "hash" and s.params and "Hasher" in s.params[0].type and info and info.kind in ("struct", "class"):
            body = "; ".join([f"_hash({n}, into: &{s.params[0].name})" for n in fields] + ([f"_hash(_kept, into: &{s.params[0].name})"] if info.keeps else []))
        elif name == "encode" and s.params and "Encoder" in s.params[0].type and info and info.kind in ("struct", "class"):
            body = f"var c = {s.params[0].name}.container(keyedBy: _Name.self)" + "".join(f'; try _encoded({n}, "{n.strip("`")}", &c)' for n in fields)
        elif name in BUILDER and same is not None:
            body = f"return {same.name}"
        elif name in BUILDER and returns.startswith("[") and s.params:
            t = self.plain(s.params[0].type)
            if len(s.params) == 1 and t.rstrip(".") == returns and t.endswith("..."):
                body = f"return Swift.Array({s.params[0].name}.joined())"
            elif len(s.params) == 1 and t == f"[{returns}]":
                body = f"return Swift.Array({s.params[0].name}.joined())"
            elif len(s.params) == 1 and t == returns + "?":
                body = f"return {s.params[0].name} ?? []"
            elif len(s.params) == 2 and all(self.plain(p.type) == returns for p in s.params):
                body = f"return {s.params[0].name} + {s.params[1].name}"
            elif len(s.params) == 1 and returns == f"[{t}]":
                body = f"return [{s.params[0].name}]"
            elif len(s.params) == 1 and t.endswith("...") and returns == f"[{t[:-3]}]":
                body = f"return {s.params[0].name}"
            else:
                body = f"return _neutral({what})"
        elif self.forward(d, info, depth):
            return
        elif "rethrows" not in s.effects and "throws" in s.effects:
            body = f"throw _error({what})" if not returns.startswith("some ") else f"if _no {{ {self.opaque(d, returns, what)} }}; throw _error({what})"
        elif returns in ("", "()", "Swift.Void", "Void"):
            body = f"_unfinished({what})"
        elif not static and info and (returns in me or bare in me) and info.kind != "protocol" and "->" not in returns:
            body = f"_unfinished({what}); return self" if returns == "Self" or not info.generic else f"_unfinished({what}); return _fit(self, {what})"
        elif not static and returns == "Self":
            body = f"_unfinished({what}); return self"
        elif returns.startswith("some ") and not static and self.at(d) < 10 and self.modifies(d, returns):
            body = f"_unfinished({what}); return self"
        elif re.match(r"some .*\bView\b", returns) and not static:
            body = f"_unfinished({what}); return SwiftUI.EmptyView()"
        elif returns.startswith("some "):
            body = self.opaque(d, returns, what)
        elif same is not None and name not in ("<",):
            body = f"_unfinished({what}); return {same.name}"
        elif returns == "Swift.Never":
            body = f"_missing({what})"
        else:
            body = f"_unfinished({what}); return _neutral({what})"
        self.put(f"{head} {{ {body} }}", d, depth=depth)

    def write_operator(self, d, info, depth):
        self.put(self.modifiers(d, drop=("public",)) + d.head, d, depth=depth)

    write_precedencegroup = verbatim
