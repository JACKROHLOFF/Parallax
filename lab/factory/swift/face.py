"""face.py: reads the public interface of a Swift framework (NAME.swiftinterface of a macOS SDK) into a tree of declarations: names, types, attributes. What bodies stand in it (functions that
Apple gives applications a copy of) is thrown away here: nothing but declarations goes on to the generator, whose bodies are our own. The interface files stay out of the repository.

  python3 face.py FILE     says what is in it"""
import re, sys
from collections import Counter
from dataclasses import dataclass, field

MODIFIERS = {"public", "open", "internal", "package", "fileprivate", "private", "static", "final", "class", "mutating", "nonmutating", "nonisolated", "convenience", "required", "override", "indirect", "dynamic", "weak", "unowned",
             "lazy", "prefix", "postfix", "infix", "optional", "isolated", "consuming", "borrowing", "distributed", "__consuming", "sending", "unsafe"}
KINDS = {"struct", "class", "enum", "actor", "protocol", "extension", "func", "init", "var", "let", "subscript", "typealias", "associatedtype", "case", "deinit", "operator", "precedencegroup", "macro", "import"}
TYPES = {"struct", "class", "enum", "actor", "protocol", "extension"}
PAIR = {"(": ")", "[": "]", "{": "}"}


@dataclass
class Decl:
    kind: str
    name: str
    attrs: list
    mods: list
    head: str               # from the keyword on, without attributes, modifiers and body
    body: object = None     # None, the text of an accessor block, or a list of declarations
    line: int = 0
    up: object = None
    inline: bool = False    # applications carry their own copy: the library needn't have it
    more: dict = field(default_factory=dict)

    @property
    def path(self):
        return (self.up.path + "." if self.up and self.up.path else "") + self.name if self.kind != "extension" or not self.up else self.name


def closing(s, i):
    """The place of the bracket that closes the one at i; strings are skipped."""
    stack = []
    while i < len(s):
        c = s[i]
        if c == '"':
            if s.startswith('"""', i):
                i = s.index('"""', i + 3) + 3
                continue
            i += 1
            while s[i] != '"':
                if s[i] == "\\" and s[i + 1] == "(":
                    i = closing(s, i + 1)
                elif s[i] == "\\":
                    i += 1
                i += 1
        elif c in PAIR:
            stack.append(PAIR[c])
        elif stack and c == stack[-1]:
            stack.pop()
            if not stack:
                return i
        i += 1
    raise ValueError("no end: " + s[:200])


def find(s, what, start=0, angle=True):
    """The first of the characters or words `what` outside of all brackets; -1 if there is none."""
    i, depth = start, 0
    while i < len(s):
        c = s[i]
        if depth == 0 and any(s.startswith(w, i) for w in what):
            return i
        if c in "([{":
            i = closing(s, i)
        elif c == '"':
            i += 1
            while s[i] != '"':
                i += 2 if s[i] == "\\" else 1
        elif angle and c == "<" and not s[i - 1].isspace():
            depth += 1
        elif angle and c == ">" and depth and s[i - 1] != "-":
            depth -= 1
        i += 1
    return -1


def bare(text):
    """Source text without its comments; lines stay where they are"""
    out, i, n = [], 0, len(text)
    while i < n:
        c = text[i]
        if c == '"':
            if text.startswith('"""', i):
                e = text.index('"""', i + 3) + 3
            else:
                e = i + 1
                while e < n and text[e] != '"' and text[e] != "\n":
                    if text[e] == "\\" and text[e + 1] == "(":
                        depth, e = 1, e + 2
                        while depth:
                            depth += (text[e] == "(") - (text[e] == ")")
                            e += 1
                        continue
                    e += 2 if text[e] == "\\" else 1
                e += 1
            out.append(text[i:e])
            i = e
        elif text.startswith("//", i):
            i = text.find("\n", i) if "\n" in text[i:] else n
        elif text.startswith("/*", i):
            e, depth = i + 2, 1
            while depth and e < n:
                if text.startswith("/*", e): depth += 1; e += 2
                elif text.startswith("*/", e): depth -= 1; e += 2
                else: e += 1
            out.append("\n" * text.count("\n", i, e))
            i = e
        else:
            out.append(c)
            i += 1
    return "".join(out)


def split(s, by=","):
    out, i = [], 0
    while s:
        n = find(s, [by])
        if n < 0:
            out.append(s)
            break
        out.append(s[:n])
        s = s[n + len(by):]
    return [x.strip() for x in out if x.strip()]


def spelled(text):
    """Module::Name, new in Swift 6.4, as older compilers write it"""
    text = re.sub(r"\.\s*[A-Za-z_]\w*::", ".", text)
    return re.sub(r"\b([A-Za-z_]\w*)::", r"\1.", text)


def attributes(s):
    """The attributes and modifiers before a declaration, and what follows"""
    attrs, mods = [], []
    while True:
        s = s.lstrip()
        if s.startswith("@"):
            m = re.match(r"@[\w.]+", s)
            end = m.end()
            if end < len(s) and s[end] == "<":  # a result builder or property wrapper with types of its own
                depth = 0
                while True:
                    depth += (s[end] == "<") - (s[end] == ">" and s[end - 1] != "-")
                    end += 1
                    if not depth:
                        break
            if end < len(s) and s[end] == "(":
                end = closing(s, end) + 1
            attrs.append(s[:end])
            s = s[end:]
            continue
        m = re.match(r"([A-Za-z_]+)(\((?:set|unsafe|safe|nonsending|isolated|let|wmo|unowned|unchecked)[^)]*\))?(?=\s)", s)
        if m and m[1] in MODIFIERS and not (m[1] == "class" and not re.match(r"class\s+(func|var|let|subscript|final|override)\b", s)) and not (m[1] == "unsafe" and not re.match(r"unsafe\s+\w", s)):
            mods.append(m[0])
            s = s[m.end():]
            continue
        return attrs, mods, s


def true(condition, features):
    """Is a #if of the interface true for our compiler?"""
    c = re.sub(r"compiler\(>=\s*([\d.]+)\)", lambda m: str(tuple(map(int, m[1].split("."))) <= (6, 3)), condition)
    c = re.sub(r"swift\(>=\s*([\d.]+)\)", "True", c)
    c = re.sub(r"\$(\w+)", lambda m: str(m[1] in features), c)
    c = re.sub(r"hasAttribute\(\w+\)|hasFeature\(\w+\)|canImport\(\w+\)", "True", c)
    c = re.sub(r"arch\((\w+)\)", lambda m: str(m[1] in ("arm64", "x86_64")), c)
    c = re.sub(r"os\((\w+)\)", lambda m: str(m[1] == "macOS"), c)
    c = re.sub(r"targetEnvironment\(\w+\)|DEBUG|_ptrauth\(\w+\)|_runtime\((?!_ObjC)\w+\)", "False", c)
    c = re.sub(r"_runtime\(_ObjC\)|_endian\(little\)", "True", c)
    c = re.sub(r"\b(?!True\b|False\b)[A-Z][A-Z0-9_]{3,}\b", "False", c)  # flags of somebody's build
    c = c.replace("&&", " and ").replace("||", " or ").replace("!", " not ")
    try:
        return bool(eval(c, {"__builtins__": {}}))
    except Exception:
        print("condition not understood:", condition, file=sys.stderr)
        return False


FEATURES = {"AsyncAwait", "Sendable", "Actors", "MarkerProtocol", "GlobalActors", "AsyncSequenceMarkerProtocol", "ConcurrentFunctions", "RethrowsProtocol", "BuiltinJob", "InheritActorContext", "ImplicitSelfCapture", "UnavailableFromAsync",
            "NoAsyncAvailability", "PrimaryAssociatedTypes2", "UnsafeInheritExecutor", "SpecializeAttributeWithAvailability", "BuiltinTaskRunInline", "RetroactiveAttribute", "NoncopyableGenerics", "NoncopyableGenerics2", "TypedThrows",
            "ParameterPacks", "VariadicGenerics", "Macros", "FreestandingMacros", "AttachedMacros", "ExtensionMacros", "MoveOnly", "MoveOnlyResilientTypes", "ConformanceSuppression", "OptionalIsolatedParameters", "SendingArgsAndResults",
            "IsolatedAny", "IsolatedAny2", "AssociatedTypeImplements", "SynthesizedConformances", "NonescapableTypes", "LifetimeDependence", "Lifetimes", "ValueGenerics", "ValueGenericsNameLookup", "InlineArrayTypeSugar", "IsolatedConformances",
            "NonisolatedNonsendingByDefault", "ExecutionAttribute", "ABIAttribute", "ABIAttributeSE0479", "AddressableParameters", "AddressableTypes", "CoroutineAccessors", "MemorySafetyAttributes", "AlwaysInheritActorContext",
            "BorrowingSwitch", "BitwiseCopyable", "BitwiseCopyable2", "IsolatedDeinit", "ObjCImplementation", "RawLayout", "UnsafeInheritExecutor", "AsyncExecutionBehaviorAttributes", "NonescapableAccessorOnTrivial", "Extern", "ExtensionMacroAttr"}


def parse(text, features=FEATURES):
    lines, tops, notes = text.split("\n"), [], []

    def block(i, up, end):
        """Reads declarations from line i until the line that closes the block"""
        out, waiting, state = [], [], []  # state: for each open #if [taken now, was one taken]
        while i < len(lines):
            line = lines[i].strip()
            if not line or line.startswith("//"):
                i += 1
                continue
            if line.startswith("#if"):
                v = true(line[3:].strip(), features)
                state.append([v, v])
                i += 1
                continue
            if line.startswith("#elseif"):
                v = not state[-1][1] and true(line[7:].strip(), features)
                state[-1] = [v, v or state[-1][1]]
                i += 1
                continue
            if line.startswith("#else"):
                state[-1] = [not state[-1][1], True]
                i += 1
                continue
            if line.startswith("#endif"):
                state.pop()
                i += 1
                continue
            skipping = any(not s[0] for s in state)
            if line == "}" and end:
                return out, i + 1
            # A declaration's text goes on while a bracket is open
            whole, first = lines[i], i
            while True:
                try:
                    n = find(whole, ["{"], angle=False)
                    break
                except (ValueError, IndexError):
                    i += 1
                    whole += "\n" + lines[i]
            while n < 0 and i + 1 < len(lines) and not whole.lstrip().startswith(("case ", "import ", "@")):  # sources that people wrote: a head over several lines
                follows = next((l.strip() for l in lines[i + 1:i + 4] if l.strip()), "")
                if not (re.search(r"(\bwhere|,|->|&|\(|:)$", whole.rstrip()) or re.match(r"(where\b|\{|->|throws\b|rethrows\b|async\b)", follows)):
                    break
                i += 1
                whole += "\n" + lines[i]
                try:
                    n = find(whole, ["{"], angle=False)
                except (ValueError, IndexError):
                    pass
            attrs, mods, rest = attributes(spelled(whole[:n] if n >= 0 else whole))
            if not rest.strip() and n < 0:  # attributes on lines of their own
                if not skipping:
                    waiting += attrs
                i += 1
                continue
            attrs, waiting = waiting + attrs, []
            m = re.match(r"([A-Za-z_]+)", rest)
            kind = m[1] if m else "?"
            if kind not in KINDS:
                notes.append((first + 1, rest[:120]))
                i += 1
                continue
            d = Decl(kind, "", attrs, mods, " ".join(rest.split()), None, first + 1, up)
            if n >= 0:
                try:
                    stop = closing(whole, n)
                    inner = whole[n + 1:stop]
                    i += 1
                except (ValueError, IndexError):
                    if kind in TYPES:
                        inner = None
                    else:
                        while True:
                            i += 1
                            whole += "\n" + lines[i]
                            if lines[i].strip().startswith("}"):
                                try:
                                    stop = closing(whole, n)
                                    break
                                except (ValueError, IndexError):
                                    pass
                        inner = whole[n + 1:stop]
                        i += 1
                if kind in TYPES:
                    if inner is None:
                        d.body, i = block(i + 1, d, True)
                    else:
                        d.body = []
                else:
                    d.body = inner.strip()
            else:
                i += 1
                if kind in TYPES:
                    d.body = []
            named(d)
            d.inline = any(a.startswith("@_alwaysEmitIntoClient") for a in attrs)
            if not skipping:
                parts = split(d.head[5:]) if kind == "case" else []
                if len(parts) > 1:  # case a, b, c
                    for part in parts:
                        out.append(Decl(kind, "", list(attrs), list(mods), "case " + part, None, d.line, up))
                        named(out[-1])
                else:
                    out.append(d)
        return out, i

    tops, _ = block(0, None, False)
    return tops, notes


def named(d):
    try:
        name(d)
    except TypeError:
        raise ValueError(f"line {d.line}: no name in {d.kind} {d.head[:200]}")


def name(d):
    h = d.head
    if d.kind in ("struct", "class", "enum", "actor", "protocol", "typealias", "associatedtype", "macro", "precedencegroup"):
        d.name = re.match(r"\w+\s+(`[^`]+`|\w+)", h)[1]
    elif d.kind == "extension":
        d.name = re.match(r"extension\s+([\w.`]+)", h)[1]
    elif d.kind in ("var", "let"):
        d.name = re.match(r"\w+\s+(`[^`]+`|\$?\w+)", h)[1]
    elif d.kind == "func":
        d.name = re.match(r"func\s*(`[^`]+`|\w+|[^\s\w(]+)", h)[1]
    elif d.kind == "case":
        d.name = re.match(r"case\s+(`[^`]+`|\w+)", h)[1]
    elif d.kind == "operator":
        d.name = h.split()[1]
    elif d.kind == "import":
        d.name = h.split()[-1]
    else:
        d.name = d.kind


@dataclass
class Param:
    label: str
    name: str
    type: str
    default: str


@dataclass
class Signature:
    generics: str
    params: list
    effects: str
    returns: str
    where: str


def signature(d):
    """The parts of a func, init or subscript"""
    h = d.head
    i = len(d.kind) if d.kind != "func" else h.index(d.name, 4) + len(d.name)
    if d.kind == "init" and h[i:i + 1] in ("?", "!"):
        i += 1
    generics = ""
    rest = h[i:].lstrip()
    if rest.startswith("<"):
        depth = 0
        for n, c in enumerate(rest):
            depth += (c == "<") - (c == ">" and rest[n - 1] != "-")
            if not depth:
                break
        generics, rest = rest[:n + 1], rest[n + 1:].lstrip()
    stop = closing(rest, 0)
    params = []
    for p in split(rest[1:stop]):
        n = find(p, [":"])
        names = p[:n].split()
        while names and names[0].startswith("@"):
            names = names[1:]
        kind = p[n + 1:].strip()
        e = find(kind, [" = "])
        default = kind[e + 3:].strip() if e >= 0 else ""
        kind = kind[:e].strip() if e >= 0 else kind
        params.append(Param(names[0], names[-1], kind, default))
    rest = rest[stop + 1:].strip()
    w = find(rest, [" where "], angle=True) if " where " in rest else (0 if rest.startswith("where ") else -1)
    where = rest[w:].strip() if w >= 0 else ""
    rest = rest[:w] if w >= 0 else rest
    a = find(rest, ["->"])
    returns = rest[a + 2:].strip() if a >= 0 else ""
    effects = rest[:a].strip() if a >= 0 else rest.strip()
    return Signature(generics, params, effects, returns, where)


def of_type(d):
    """The type of a var or let"""
    h = d.head
    n = find(h, [":"])
    t = h[n + 1:].strip()
    e = find(t, [" = "])
    return t[:e].strip() if e >= 0 else t


def accessors(body):
    """Which accessors a block names: {"get": effects, "set": ...}; a body that is code counts by its accessors, or as a getter"""
    if body is None:
        return None
    out, s = {}, body
    if re.match(r"^((?:nonmutating|mutating|__consuming|consuming|borrowing|nonisolated|@\w+(?:\([^)]*\))?)\s+)*(get|set|_read|_modify|read|modify|yielding|unsafeAddress|unsafeMutableAddress|borrow|mutate)\b", s) is None:
        return {"get": ""}
    while s.strip():
        s = s.lstrip()
        m = re.match(r"((?:(?:nonmutating|mutating|__consuming|consuming|borrowing|nonisolated|yielding|@\w+(?:\([^)]*\))?)\s+)*)(\w+)(\s*\(\w+\))?((?:\s+(?:async|throws(?:\([^)]*\))?|reasync|rethrows))*)", s)
        if not m:
            break
        out[m[2]] = (m[1].strip() + " " + m[4].strip()).strip()
        s = s[m.end():].lstrip()
        if s.startswith("{"):
            s = s[closing(s, 0) + 1:]
    return out


def walk(decls):
    for d in decls:
        yield d
        if isinstance(d.body, list):
            yield from walk(d.body)


if __name__ == "__main__":
    for f in sys.argv[1:]:
        tops, notes = parse(open(f).read())
        every = list(walk(tops))
        print(f.split("/")[-1], dict(Counter(d.kind for d in every).most_common()), "not understood:", notes[:5])
        for d in every:
            if d.kind in ("func", "init", "subscript"):
                signature(d)
            elif d.kind in ("var", "let"):
                of_type(d), accessors(d.body if isinstance(d.body, str) else None)
