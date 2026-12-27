#!/usr/bin/env python3
"""demand_face.py MODULE [MODULE...]: the interface of a Swift framework of macOS, as far as surveyed apps use it, read out of the names that the apps bind (compat/demand). No Mac and no SDK is needed for that.

A Swift name carries the whole declaration: types, labels, constraints, throws and async. So the names that 219 apps ask for are a piece of the interface, and build.py can write the framework from it as it does from
macOS's own file. That the result fits needs no trust: a declaration that was read wrongly gives another name, and build.py (or mac-suite/tools/swiftmodule.py) counts which names are there.

OUT (default LAB/factory/share/faces) gets MODULE.swiftinterface; run  FACES=OUT build.py MODULE.  NAMES=FILE: more names, one in a line. Without a survey entry a type is written only if another one speaks of it.
What a name doesn't say is said in the file as "// GUESS:" and counted: the constraint of an opaque result (hints), values of default arguments, raw values, whether an async property throws (then it is declared so,
which fits both). "learn MODULE" takes from the compiler's words about the last attempt what it can (other Swift names, constraints), so that make-by-demand.sh goes round by itself.
hints/MODULE.json: {"opaque": {"Type.member": "SwiftUI.View"}, "head": {"Type": "<A> where A : P"}, "swift": {"SKErrorCode": "SKError.Code"}, "add": {"Type": ["public let x: Int"]}, "drop": ["Type.member"]}."""
import collections, json, os, re, subprocess, sys, tarfile
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
LAB = Path(os.environ.get("LAB", "/srv/lab"))
OUT = Path(os.environ.get("OUT") or LAB / "factory/share/faces")
NOMINAL = {"Structure": "struct", "Class": "class", "Enum": "enum", "Protocol": "protocol", "TypeAlias": "typealias"}
BOUND = {"BoundGenericStructure", "BoundGenericClass", "BoundGenericEnum", "BoundGenericProtocol", "BoundGenericOtherNominalType"}
# The names under which Swift knows types of C and Objective-C whose binary name is another
SWIFT = {"NSNotificationName": "Foundation.NSNotification.Name", "NSAttributedStringKey": "Foundation.NSAttributedString.Key", "NSErrorUserInfoKey": "Swift.String", "OS_dispatch_queue": "Dispatch.DispatchQueue",
         "OS_dispatch_data": "Dispatch.__DispatchData", "NSZone": "ObjectiveC.NSZone", "CGImageRef": "CoreGraphics.CGImage", "NSRunLoopMode": "Foundation.RunLoop.Mode", "NSURLSession": "Foundation.URLSession"}
LETTERS = "ABCDEFGHIJ"


class Node:
    __slots__ = ("kind", "text", "index", "kids")

    def __init__(self, kind, text, index): self.kind, self.text, self.index, self.kids = kind, text, index, []

    def one(self, *kinds): return next((k for k in self.kids if k.kind in kinds), None)

    def walk(self):
        yield self
        for k in self.kids: yield from k.walk()


class Unknown(Exception): pass


def own_name(depth, i):
    """What a function's own parameter is called here; the name of it is in no binary"""
    return f"{'TUVWXY'[i] if i < 6 else f'T{i}_'}{depth or ''}"


def trees(names):
    said = subprocess.run([str(LAB / "swift-compiler/usr/bin/swift-demangle"), "--expand"], input="\n".join(names), capture_output=True, text=True).stdout
    for block in said.split("Demangling for ")[1:]:
        lines = block.splitlines(); stack = []
        for line in lines[1:]:
            m = re.match(r'( *)kind=(\w+)(?:, text="(.*)")?(?:, index=(\d+))?$', line)
            if not m: break
            node, depth = Node(m[2], m[3], int(m[4]) if m[4] else None), len(m[1]) // 2
            del stack[depth:]
            if stack: stack[-1].kids.append(node)
            stack.append(node)
        if stack: yield lines[0], stack[0]


def demand(modules):
    """Every Swift name that a surveyed app binds and whose text speaks of one of the modules: {name: apps}"""
    out = collections.defaultdict(set)
    word = {m: re.compile(rf"{len(m)}{m}") for m in modules}
    for file in sorted((HERE.parents[1] / "compat/demand").glob("needs-*.tar.xz"))[-1:]:
        with tarfile.open(file) as archive:
            for member in archive:
                if not member.name.endswith(".json"): continue
                app = json.load(archive.extractfile(member))
                for part in ("hard", "weak"):
                    for home, names in app.get(part, {}).items():
                        near = home.rsplit("/", 1)[-1].removeprefix("libswift").removesuffix(".dylib")
                        for n in names:
                            if n.startswith("_$s") and (near in modules or any(w.search(n) for w in word.values())): out[n].add(Path(member.name).stem)
    if extra := os.environ.get("NAMES"):
        for n in Path(extra).read_text().split(): out[n].add("-")
    return out


def load(name):
    f = HERE / f"hints/{name}.json"
    return json.loads(f.read_text()) if f.exists() else {}


def store(name, hints):
    (HERE / "hints").mkdir(exist_ok=True); (HERE / f"hints/{name}.json").write_text(json.dumps(hints, indent=1, sort_keys=True) + "\n")


def homes():
    """Which framework's headers declare a type of C or Objective-C (Darling's SDK): {name: framework}"""
    keep = LAB / "factory/c-types.json"
    if keep.exists(): return json.loads(keep.read_text())
    sdk, out = LAB / "src/darling-work/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk/System/Library/Frameworks", {}
    word = re.compile(r"^\s*@interface\s+(\w+)\s*(?::|<)|^\s*@protocol\s+(\w+)\s*(?:<[^>]*>)?\s*$|\b\w+_(?:ENUM|OPTIONS|CLOSED_ENUM|ERROR_ENUM)\s*\([^,()]*,\s*(\w+)\s*\)|^\s*}\s*(\w+)\s*;|^\s*typedef\s[^;{(]*?\b(\w+)(?:\s+[A-Z_]+(?:\([^)]*\))?)*\s*;", re.M)
    for folder in sorted(sdk.glob("*.framework/Headers"), key=lambda f: (f.parent.stem not in ("Foundation", "CoreGraphics", "CoreMedia", "AVFoundation", "AppKit"), f)):
        for h in (h for h in folder.rglob("*.h") if h.is_file() and folder.parent.stem != "Kernel"):
            for m in word.finditer(h.read_text(errors="replace")):
                out.setdefault(next(g for g in m.groups() if g), folder.parent.stem)
    keep.write_text(json.dumps(out)); return out


def learn(module):
    """What the compiler said about the last attempt (LAB/factory/MODULE/report.json), as hints for the next one. True if there is something new"""
    f = LAB / f"factory/{module}/report.json"
    if not f.exists(): return False
    said, hints, common = json.loads(f.read_text()).get("left", []), load(module), load("common")
    before = json.dumps([hints, common], sort_keys=True)
    for x in said:
        why, owner = x["why"], x["name"].rsplit(".", 1)[0]
        if m := re.search(r"'(\w+)' has been renamed to '([\w.]+)'", why): common.setdefault("swift", {})[m[1]] = m[2]
        if m := re.search(r"'\w+' requires that '([A-J]\d*)' (?:inherit from|conform to) '(\w+)'", why):  # the type's own parameter
            hints.setdefault("need", {}).setdefault(owner, []); need = f"{m[1]} : {m[2]}"
            if need not in hints["need"][owner]: hints["need"][owner].append(need)
        if m := re.search(r"type '([A-J]\d*)' does not conform to protocol '(\w+)'", why):
            hints.setdefault("need", {}).setdefault(owner, []); need = f"{m[1]} : {m[2]}"
            if need not in hints["need"][owner]: hints["need"][owner].append(need)
        if m := re.search(r"requires that '([\w.]+)' inherit from '(\w+)'", why):
            if not re.fullmatch(r"[A-J]\d*", m[1]) and "<" not in m[1]: hints.setdefault("base", {})[m[1]] = m[2]
        if m := re.search(r"'(\w+)' is not a member type of type '([A-J]\d*)'", why):
            text = (OUT / f"{module}.swiftinterface").read_text(); who = {q[1] for q in re.finditer(r"^public protocol (\w+)[^{]*\{(.*?)^\}", text, re.M | re.S) if re.search(rf"associatedtype {m[1]}\b", q[2])}
            if len(who) == 1:
                need = f"{m[2]} : {next(iter(who))}"
                if need not in hints.setdefault("need", {}).setdefault(owner, []): hints["need"][owner].append(need)
        if "mean this to be a convenience initializer" in why and owner not in hints.setdefault("convenience", []): hints["convenience"].append(owner)
    hints = {k: v for k, v in hints.items() if v}
    if json.dumps([hints, common], sort_keys=True) == before: return False
    if hints: store(module, hints)
    store("common", common); return True


class Type:
    def __init__(self, path, kind): self.path, self.kind, self.params, self.bases, self.members, self.apps, self.open = path, kind, 0, {}, {}, set(), False


class Face:
    def __init__(self, module):
        self.module, self.types, self.beyond, self.free, self.uses, self.left, self.guesses = module, {}, collections.defaultdict(dict), {}, set(), collections.Counter(), 0
        self.implied, self.hashed = {}, set()
        there = LAB / f"factory/{module}/there.swiftinterface"
        self.called_there = {m[1]: [x.split(":")[0].strip() for x in m[2].split(",")] for m in re.finditer(r"\b(?:struct|class|enum|actor) (\w+)<([^<>]*(?:<[^<>]*>[^<>]*)*)>", there.read_text())} if there.exists() else {}
        self.conforms, self.assoc, self.defaults, self.isasync, self.hints = {}, {}, collections.defaultdict(set), set(), {}
        common = load("common"); self.hints = load(module)
        self.hosts = set()  # types of other modules that ours hang on
        self.swift = {**SWIFT, **common.get("swift", {}), **self.hints.get("swift", {})}

    # Who a node is

    def root(self, n):
        """The module that a declaration stands in"""
        while n:
            if n.kind == "Module": return n.text
            if n.kind == "Extension": return n.kids[0].text
            n = n.kids[0] if n.kids else None

    def path(self, n):
        """(module, [names]) of a nominal type"""
        if n.kind == "Type" or n.kind in BOUND: return self.path(n.kids[0])
        if n.kind == "Extension": return self.path(n.kids[1])
        if n.kind not in NOMINAL: raise Unknown(n.kind)
        a, name = n.kids[0], n.kids[1]
        if name.kind == "RelatedEntityDeclName": return "__C", [name.one("Identifier").text.removesuffix("Code")]  # the struct that Swift makes of an enumeration of error codes
        if name.kind != "Identifier": raise Unknown(name.kind)
        if a.kind == "Module": return a.text, [name.text]
        m, p = self.path(a)
        return m, p + [name.text]

    def own(self, n):
        """The name under which one of our types is kept, and its path; None for others. One that hangs on another module's type (AttributeScopes.SpeechAttributes) keeps that one's full name in front"""
        n = self.bare(n)
        if n.kind not in NOMINAL or self.root(n) != self.module: return None, None
        m, p = self.path(n)
        if m != self.module:
            up = self.bare(n.kids[0].kids[1] if n.kids[0].kind == "Extension" else n.kids[0]); around, q = self.own(up) if n.kids[0].kind != "Extension" or self.root(up) == self.module else (None, None)
            if q: return f"{around}.{p[-1]}", [*q, p[-1]]
            p = [self.ty_name(up), p[-1]]
            self.hosts.add(p[0])
        return ".".join(p), p

    def note(self, tree):
        """Every type of our module that is mentioned anywhere gets declared; how many parameters it has"""
        for n in tree.walk():
            if n.kind in NOMINAL and n.kids and n.kids[0].kind != "Identifier" and n.kind != "TypeAlias":
                try: m, _ = self.path(n); t, p = self.own(n)
                except Unknown: continue
                if t: self.types.setdefault(t, Type(p, NOMINAL[n.kind]))
                elif m == "__C" and (home := homes_of().get(_[0])): self.uses.add(home)
                elif m not in (self.module, "__C", "__ObjC"): self.uses.add(m)
            if n.kind in BOUND:
                try: t, p = self.own(n)
                except Unknown: continue
                if t:
                    self.types.setdefault(t, Type(p, NOMINAL.get(n.kids[0].kids[0].kind, "struct"))).params = len(n.one("TypeList").kids)

            if n.kind in BOUND and n.kids[0].kids[0].kind == "Structure" and n.kids[0].kids[0].kids[-1].text in ("Set", "Dictionary") and self.root(n) == "Swift" and (t := self.own(n.kids[1].kids[0])[0]): self.hashed.add(t)
        self.members_of(tree)

    def members_of(self, tree):
        """T.Value says that a protocol which T follows has an associated type Value, even if no app names it by itself"""
        needs = collections.defaultdict(set)
        for n in tree.walk():
            if n.kind == "DependentGenericConformanceRequirement" and n.kids[0].kids[0].kind == "DependentGenericParamType":
                if t := self.own(n.kids[1])[0]: x = n.kids[0].kids[0]; needs[(x.kids[0].index, x.kids[1].index)].add(t)
            if n.kind in ("Function", "Variable", "Allocator", "Subscript") and n.kids[0].kind == "Protocol" and (t := self.own(n.kids[0])[0]): needs[(0, 0)].add(t)
            if n.kind == "Extension" and self.bare(n.kids[1]).kind == "Protocol" and (t := self.own(n.kids[1])[0]): needs[(0, 0)].add(t)
        for n in tree.walk():
            if n.kind != "DependentMemberType": continue
            ref, base = n.kids[1], n.kids[0].kids[0]; name = ref.one("Identifier").text
            if ref.one("Type"): who = {self.own(ref.one("Type"))[0]} - {None}
            else: who = needs.get((base.kids[0].index, base.kids[1].index), set()) if base.kind == "DependentGenericParamType" else set()
            if len(who) == 1: self.implied.setdefault(next(iter(who)), set()).add(name)

    # Types in Swift's own writing

    def levels(self, ctx):
        """The names of the generic parameters of each level around a declaration, outermost first. A protocol has one, Self"""
        if ctx.kind == "Extension": ctx = ctx.kids[1]
        while ctx.kind == "Type" or ctx.kind in BOUND: ctx = ctx.kids[0]
        if ctx.kind not in NOMINAL: return []
        if ctx.kind == "Protocol": return [["Self"]]
        out = self.levels(ctx.kids[0])
        m, p = self.path(ctx)
        t = self.types.get(self.own(ctx)[0])
        if t and t.params: out = out + [self.named(t, len(out))]
        elif m != self.module and (known := self.hints.get("generic", {}).get(".".join(p)) or GENERIC.get(f"{m}.{'.'.join(p)}")): out = out + [known]
        return out

    def named(self, t, depth):
        """The parameters of one of our types: as Darling's own sources call them, if they have it, otherwise by letters"""
        known = self.called_there.get(t.path[-1], [])
        return known if len(known) == t.params else [f"{LETTERS[i]}{depth or ''}" for i in range(t.params)]

    def param(self, n, levels):
        d, i = n.kids[0].index, n.kids[1].index
        if d < len(levels):
            if i >= len(levels[d]): raise Unknown("parameter beyond its type")
            return levels[d][i]
        return own_name(d - len(levels), i)

    def ty(self, n, levels, place=""):
        k = n.kind
        if k == "Type": return self.ty(n.kids[0], levels, place)
        if k in BOUND:
            name, args = self.ty(n.kids[0], levels), [self.ty(a, levels) for a in n.kids[1].kids]
            if name == "Swift.Optional": return (f"({args[0]})?" if re.search(r"->|^any |^some | & ", args[0]) else args[0] + "?")
            return f"{name}<{', '.join(args)}>"
        if k == "Protocol": return "any " + self.ty_name(n)
        if k in NOMINAL:
            if n.kids[0].kind in BOUND or n.kids[0].kind == "Type": return self.ty(n.kids[0], levels) + "." + n.kids[1].text
            if n.kids[0].kind in NOMINAL and any(x.kind in BOUND for x in n.kids[0].walk()): return self.ty(n.kids[0], levels) + "." + n.kids[1].text
            return self.ty_name(n)
        if k == "DependentGenericParamType": return self.param(n, levels)
        if k == "DependentMemberType": return self.ty(n.kids[0], levels) + "." + n.kids[1].one("Identifier").text
        if k == "Tuple":
            return "(" + ", ".join(self.element(e, levels) for e in n.kids) + ")"
        if k in ("Metatype", "ExistentialMetatype"):
            inner = self.ty([x for x in n.kids if x.kind != "MetatypeRepresentation"][0], levels); return (f"({inner})" if " " in inner else inner) + (".Type")
        if k in ("ProtocolList", "ProtocolListWithAnyObject", "ProtocolListWithClass"):
            if k == "ProtocolListWithAnyObject": names = [self.ty_name(p.kids[0]) for p in n.kids[0].kids[0].kids] + ["Swift.AnyObject"]
            elif k == "ProtocolListWithClass": names = [self.ty(n.kids[1], levels)] + [self.ty_name(p.kids[0]) for p in n.kids[0].kids[0].kids]
            else: names = [self.ty_name(p.kids[0]) for p in n.kids[0].kids]
            return "any " + " & ".join(names) if names else "Any"
        if k == "ConstrainedExistential":
            base = self.ty(n.kids[0], levels).removeprefix("any "); args = [self.ty(r.kids[1], levels) for r in n.kids[1].kids if r.kind == "DependentGenericSameTypeRequirement"]
            return f"any {base}<{', '.join(args)}>"
        if k in ("FunctionType", "NoEscapeFunctionType", "ObjCBlock", "EscapingObjCBlock", "CFunctionPointer", "AutoClosureType", "EscapingAutoClosureType", "UncurriedFunctionType"):
            args, back, marks = self.signature(n, levels)
            text = f"{marks['front']}({', '.join(args)}) {marks['middle']}-> {back}"
            if k == "CFunctionPointer": text = "@convention(c) " + text
            if "ObjCBlock" in k: text = "@convention(block) " + text
            if "AutoClosure" in k: text = "@autoclosure " + text.replace("() ", "() ", 1)
            if place == "argument" and k in ("FunctionType", "EscapingObjCBlock", "EscapingAutoClosureType"): text = "@escaping " + text
            return text
        if k == "InOut": return "inout " + self.ty(n.kids[0], levels)
        if k == "Owned": return "__owned " + self.ty(n.kids[0], levels, place)
        if k == "Shared": return "__shared " + self.ty(n.kids[0], levels, place)
        if k == "Sending": return "sending " + self.ty(n.kids[0], levels, place)
        if k == "Isolated": return "isolated " + self.ty(n.kids[0], levels, place)
        if k == "DynamicSelf": return "Self"
        if k == "OpaqueReturnType": return "some ?"
        if k == "BuiltinTypeName": raise Unknown("builtin type")
        raise Unknown(k)

    def ty_name(self, n):
        m, p = self.path(n)
        if m in ("__C", "__ObjC"): return self.swift.get(".".join(p), ".".join(p))
        return ("" if m == self.module else m + ".") + ".".join(f"`{x}`" if x in ("Type", "Protocol", "self", "default") else x for x in p)

    def element(self, e, levels, place=""):
        name, t = e.one("TupleElementName"), e.one("Type")
        text = self.ty(t, levels, place) + ("..." if e.one("VariadicMarker") else "")
        if e.one("VariadicMarker") and (m := re.match(r"Swift\.Array<(.*)>\.\.\.$", text)): text = m[1] + "..."
        return f"{name.text}: {text}" if name else text

    def signature(self, n, levels):
        """([types of the arguments], result, {marks}) of a function type"""
        marks = {"front": "", "middle": ""}
        for x in n.kids:
            if x.kind == "ConcurrentFunctionType": marks["front"] += "@Sendable "
            elif x.kind == "GlobalActorFunctionType": marks["front"] = "@" + self.ty(x.kids[0], levels) + " " + marks["front"]
            elif x.kind == "IsolatedAnyFunctionType": marks["front"] += "@isolated(any) "
            elif x.kind == "AsyncAnnotation": marks["middle"] = "async " + marks["middle"]
            elif x.kind == "ThrowsAnnotation": marks["middle"] += "throws "
            elif x.kind == "TypedThrowsAnnotation": marks["middle"] += f"throws({self.ty(x.kids[0], levels)}) "
            elif x.kind == "SendingResultFunctionType": marks["back"] = "sending "
            elif x.kind not in ("ArgumentTuple", "ReturnType"): raise Unknown(x.kind)
        given = n.one("ArgumentTuple").kids[0].kids[0]
        args = [self.element(e, levels, "argument") for e in given.kids] if given.kind == "Tuple" else [self.ty(given, levels, "argument")]
        return args, marks.get("back", "") + self.ty(n.one("ReturnType").kids[0], levels), marks

    def where(self, sign, levels):
        """(own parameters, [requirements]) of a generic signature. ~Copyable and the like stay in it"""
        counts = [x.index for x in sign.kids if x.kind == "DependentGenericParamCount"]
        own = [own_name(d, i) for d, c in enumerate(counts) for i in range(c)]
        out = []
        for r in sign.kids:
            if r.kind == "DependentGenericConformanceRequirement": out.append(f"{self.ty(r.kids[0], levels)} : {self.ty(r.kids[1], levels).removeprefix('any ')}")
            elif r.kind == "DependentGenericSameTypeRequirement": out.append(f"{self.ty(r.kids[0], levels)} == {self.ty(r.kids[1], levels)}")
            elif r.kind == "DependentGenericLayoutRequirement": out.append(f"{self.ty(r.kids[0], levels)} : Swift.AnyObject")
            elif r.kind == "DependentGenericInverseConformanceRequirement": out.append(f"{self.ty(r.kids[0], levels)} : ~Swift.{'Copyable' if not r.kids[1].index else 'Escapable'}")
            elif r.kind != "DependentGenericParamCount": raise Unknown(r.kind)
        return own, out

    # Declarations

    def place(self, ctx):
        """Where a declaration belongs: the text of the extension's head or the path of our own type, and the levels of parameters around it"""
        if ctx.kind == "Module": return ("free", None), []
        levels = self.levels(ctx)
        if ctx.kind == "Extension":
            m, p = self.path(ctx.kids[1]); need = []
            if sign := ctx.one("DependentGenericSignature"): need = self.where(sign, levels)[1]
            head = self.ty_name(self.bare(ctx.kids[1]))
            return ("beyond", (head, tuple(need))), levels
        return ("own", self.own(ctx)[0]), levels

    def bare(self, n):
        while n.kind == "Type" or n.kind in BOUND: n = n.kids[0]
        return n

    def put(self, where, key, text, **more):
        kind, home = where
        into = self.free if kind == "free" else self.types[home].members if kind == "own" else self.beyond[home]
        old = into.get(key, {})
        into[key] = {**old, **more, "text": text or old.get("text")}
        return into[key]

    def called(self, name):
        if name.kind == "Identifier": return f"`{name.text}`" if name.text in ("default", "in", "is", "self", "init", "repeat", "return", "import", "protocol", "extension", "operator", "for", "case", "switch", "where", "public", "private", "internal", "func", "var", "let", "class", "struct", "enum", "true", "false", "nil", "as", "if", "else", "do", "try", "throw", "while", "break", "continue") else name.text
        if name.kind in ("InfixOperator", "PrefixOperator", "PostfixOperator"): return name.text
        raise Unknown(name.kind)

    def opaque(self, where, name, back):
        if "some ?" not in back: return back, ""
        spot = f"{where[1] if where[0] == 'own' else where[1][0] if where[0] == 'beyond' else ''}.{name}".lstrip(".")
        if known := self.hints.get("opaque", {}).get(spot): return back.replace("some ?", "some " + known), ""
        self.guesses += 1
        around = where[1] if where[0] == "own" else where[1][0] if where[0] == "beyond" else ""
        isproto = where[0] == "beyond" and (around in self.types and self.types[around].kind == "protocol" or around in PROTOCOLS)
        return back.replace("some ?", "some " + (around if isproto else "SwiftUI.View")), "  // GUESS: what the opaque result conforms to"

    def function(self, n, static=False, requirement=False, asynced=False):
        """Function, Allocator, Constructor, Variable, Subscript"""
        ctx = n.kids[0]; where, levels = self.place(ctx)
        if n.kind in ("Function", "Allocator", "Constructor", "Subscript"):
            name = self.called(n.kids[1]) if n.kind == "Function" else {"Subscript": "subscript"}.get(n.kind, "init")
            labels, t, own, need = n.one("LabelList"), n.one("Type").kids[0], [], []
            if t.kind == "DependentGenericType": own, need = self.where(t.kids[0], levels); t = t.kids[1].kids[0]
            args, back, marks = self.signature(t, levels)
            names = [x.text if x.kind == "Identifier" else "_" for x in labels.kids] if labels and labels.kids else ["_"] * len(args)
            if len(names) != len(args): raise Unknown("labels")
            key = (name, tuple(names), tuple(args), back, tuple(need), static)
            seen, words = set(), []
            for i, (l, a) in enumerate(zip(names, args)):
                inner = f"_{i}" if l == "_" or l in seen or l in ("in", "for", "is", "as", "where", "if", "self", "default", "repeat", "inout", "var", "let", "protocol", "extension", "import", "return", "case", "switch", "while", "class", "struct", "func", "operator") else l
                seen.add(l); words.append(f"{l}: {a}" if inner == l and n.kind != "Subscript" else f"{l} {inner}: {a}" if not (n.kind == "Subscript" and l == "_") else f"_{i}: {a}")
            generic, clause = f"<{', '.join(own)}>" if own else "", f" where {', '.join(need)}" if need else ""
            operator = n.kind == "Function" and n.kids[1].kind != "Identifier"
            guess = ""
            if n.kind == "Function":
                back, guess = self.opaque(where, name, back)
                mods = "static " if static else ""
                text = (words, f"{mods}func {name}{' ' if operator else ''}{generic}(", f") {marks['middle']}-> {back}{clause}")
            elif n.kind == "Subscript": text = (words, f"{'static ' if static else ''}subscript{generic}(", f") -> {back}{clause}")
            else:
                fails = "?" if back.endswith("?") and not (where[0] == "beyond" and where[1][0] == "Swift.Optional") else ""
                text = (words, f"init{fails}{generic}(", f") {marks['middle'].strip()}{clause}".rstrip() if marks["middle"] or clause else ")")
            return where, key, text, {"kind": n.kind, "static": static, "guess": guess, "requirement": requirement, "args": args}
        if n.kind == "Variable":
            name, t = self.called(n.kids[1]), n.one("Type")
            if t.kids[0].kind == "DependentGenericType": t = t.kids[0].kids[1]
            back, guess = self.opaque(where, name, self.ty(t, levels))
            return where, (name, static), ([], f"{'static ' if static else ''}var {name}: {back}", ""), {"kind": "Variable", "static": static, "guess": guess, "requirement": requirement}
        raise Unknown(n.kind)

    def read(self, symbol, tree, apps):
        """One name: what it says about the interface"""
        n, static, requirement = tree.kids[0], False, False
        if len(tree.kids) > 1 and tree.kids[0].kind in ("AsyncFunctionPointer", "DispatchThunk", "MethodDescriptor", "ObjCAttribute", "NonObjCAttribute"):  # what stands before a declaration: Tu, Tj, Tq
            marks = {k.kind for k in tree.kids[:-1]}; n = tree.kids[-1]
        else: marks = set()
        if n:
            while n.kind in ("AsyncFunctionPointer", "DispatchThunk", "MethodDescriptor"): marks.add(n.kind); n = n.kids[0]
        if n.kind in ("TypeMetadataAccessFunction", "NominalTypeDescriptor", "TypeMetadata", "ProtocolDescriptor", "ClassMetadataBaseOffset", "MetadataInstantiationCache", "FullTypeMetadata", "Metaclass", "ProtocolRequirementsBaseDescriptor", "MethodLookupFunction", "TypeMangling"):
            if (t := self.own(n.kids[0])[0]) in self.types: self.types[t].apps |= apps
            return
        if n.kind in ("ProtocolConformanceDescriptor", "ProtocolWitnessTable", "GenericProtocolWitnessTable", "ProtocolWitnessTableAccessor"):
            c = n.kids[0]; t, need = c.kids[0].kids[0], []
            if c.kids[-1].text != self.module: return
            levels = self.levels(self.bare(t)) if self.bare(t).kind in NOMINAL else []
            if t.kind == "DependentGenericType": need = self.where(t.kids[0], self.levels(self.bare(t.kids[1])))[1]; t = t.kids[1]
            sign = c.one("DependentGenericSignature")
            if sign: need = self.where(sign, self.levels(self.bare(t)))[1]
            who, what = self.ty_name(self.bare(t)), self.ty_name(self.bare(c.kids[1]))
            self.conforms.setdefault((who, what), set()).update(need)
            return
        if n.kind in ("AssociatedTypeDescriptor", "AssociatedConformanceDescriptor", "BaseConformanceDescriptor", "DefaultAssociatedConformanceAccessor", "DefaultAssociatedTypeMetadataAccessor"):
            if n.kind == "AssociatedTypeDescriptor":
                ref = n.kids[0]; m, p = self.path(ref.kids[1])
                if m == self.module: self.assoc.setdefault(".".join(p), {}).setdefault(ref.kids[0].text, set())
            elif n.kind == "AssociatedConformanceDescriptor":
                m, p = self.path(n.kids[0]); refs = [x for x in n.kids[1].walk() if x.kind == "DependentAssociatedTypeRef"]
                if m == self.module and len(refs) == 1: self.assoc.setdefault(".".join(p), {}).setdefault(refs[0].one("Identifier").text, set()).add(self.ty_name(self.bare(n.kids[2])))
            elif n.kind == "BaseConformanceDescriptor":
                m, p = self.path(n.kids[0])
                if m == self.module: self.conforms.setdefault((".".join(p), self.ty_name(self.bare(n.kids[1]))), set())
            return
        if n.kind == "EnumCase":
            f = n.kids[0]
            if self.root(f.kids[0]) != self.module: return
            t = f.one("Type").kids[0]; levels = self.levels(f.kids[0])
            if t.kind == "DependentGenericType": t = t.kids[1].kids[0]
            back = t.one("ReturnType").kids[0].kids[0]; name = self.called(f.kids[1]); payload = ""
            if back.kind == "FunctionType":
                args, _, _ = self.signature(back, levels); labels = f.one("LabelList")
                names = [x.text if x.kind == "Identifier" else None for x in labels.kids] if labels and labels.kids else [None] * len(args)
                payload = "(" + ", ".join(f"{l}: {a}" if l else a for l, a in zip(names, (a.removeprefix("@escaping ") for a in args))) + ")"
            self.types[self.own(f.kids[0])[0]].members[("case", name)] = {"case": f"case {name}{payload}", "apps": apps}
            return
        if n.kind == "OpaqueTypeDescriptor" or n.kind == "OpaqueTypeDescriptorAccessor": n = n.kids[0].kids[0]
        if n.kind == "DefaultArgumentInitializer":
            f, number = n.kids[0], n.kids[1].index
            if f.kind == "Static": static, f = True, f.kids[0]
            if self.root(f.kids[0]) != self.module: return
            where, key, text, more = self.function(f, static)
            self.put(where, key, text, **more).setdefault("defaults", set()).add(number)
            return
        if n.kind == "PropertyDescriptor": n = n.kids[0]
        if n.kind == "Static": static, n = True, n.kids[0]
        access = set()
        if n.kind in ("Getter", "Setter", "ModifyAccessor", "ReadAccessor", "Modify2Accessor", "Read2Accessor"): access = {"set"} if n.kind in ("Setter", "ModifyAccessor", "Modify2Accessor") else {"get"}; n = n.kids[0]
        if n.kind == "Static": static, n = True, n.kids[0]
        if n.kind not in ("Function", "Allocator", "Constructor", "Variable", "Subscript"): raise Unknown(n.kind)
        if n.kids[0].kind not in ("Module", "Extension", *NOMINAL): raise Unknown("within " + n.kids[0].kind)
        if self.root(n.kids[0]) != self.module: return
        where, key, text, more = self.function(n, static)
        got = self.put(where, key, text, **more)
        got.setdefault("access", set()).update(access); got.setdefault("apps", set()).update(apps)
        if "AsyncFunctionPointer" in marks: got["async"] = True
        if marks & {"DispatchThunk", "MethodDescriptor"}:
            got["requirement"] = True
            if where[0] == "own": self.types[where[1]].open = True

    # Writing it down

    def value(self, t):
        """A value for a default argument, of which the name only says that there is one"""
        t = t.removeprefix("__owned ").removeprefix("sending ").removeprefix("@escaping ")
        if t.endswith("?"): return "nil"
        if t.startswith("Swift.Dictionary"): return "[:]"
        if re.match(r"Swift\.(Array|Set)<", t): return "[]"
        if (own := self.types.get(t)) and (self.is_a(t, "Swift.OptionSet") or self.is_a(t, "Swift.SetAlgebra")): return "[]"
        return {"Swift.Bool": "false", "Swift.String": '""', "Swift.Int": "0", "Swift.Double": "0", "Swift.Float": "0", "CoreGraphics.CGFloat": "0", "Foundation.Locale": "Foundation.Locale.current", "Foundation.Bundle": "Foundation.Bundle.main"}.get(t, ".init()" if not re.search(r"->|^any ", t) else "{ fatalError() }")

    def is_a(self, who, what): return (who, what) in self.conforms

    def tell(self, d, protocol=False, owner=None):
        if "case" in d: return d["case"]
        words, head, tail = d["text"]; words = list(words); guess = d.get("guess", "")
        for i in sorted(d.get("defaults", ())):
            if i < len(words) and "=" not in words[i]:
                self.guesses += 1; words[i] += " = " + self.value(d["args"][i]); guess = guess or "  // GUESS: default argument"
        line = head + ", ".join(words) + tail
        if d["kind"] in ("Allocator", "Constructor") and owner in self.hints.get("convenience", []): line = "convenience " + line
        if d["kind"] in ("Variable", "Subscript"):
            get = "get" + (" async throws" if d.get("async") else "")
            line += " { " + (get + " set" if "set" in d.get("access", ()) else get) + " }"
        return (guess.strip() + "\n" if guess else "") + ("" if protocol else "public ") + line

    ASKED = {"Swift.Equatable": [("==", "public static func == (_0: {0}, _1: {0}) -> Swift.Bool")], "Swift.Hashable": [("hash", "public func hash(into _0: inout Swift.Hasher)"), ("hashValue", "public var hashValue: Swift.Int {{ get }}")],
             "Swift.Encodable": [("encode", "public func encode(to _0: any Swift.Encoder) throws")], "Swift.Decodable": [("init", "public init(from _0: any Swift.Decoder) throws")]}

    def asked(self):
        """What a conformance asks for stands in macOS's interface as well, and the generator writes it only then"""
        out = []
        for who, t in self.types.items():
            if t.kind == "protocol": continue
            here = {what: need for (w, what), need in self.conforms.items() if w == who}
            if "Swift.Hashable" in here and "Swift.Equatable" not in here: here["Swift.Equatable"] = here["Swift.Hashable"]
            for what, need in here.items():
                for name, line in self.ASKED.get(what, []):
                    if any(k[0] == name and (name != "init" or k[1] == ("from",)) for k in t.members): continue
                    if t.kind == "class" and name == "init": line = line.replace("public init", "public convenience init")
                    full = f"{who}<{', '.join(self.named(t, 0))}>" if t.params else who
                    out.append(f"extension {who}{' where ' + ', '.join(sorted(need)) if need else ''} {{ {line.format(full)} }}")
        return out

    def text(self):
        out, drop = [], set(self.hints.get("drop", []))
        needs = collections.defaultdict(list)  # a constraint belongs to the type that has the parameter, which can be one further out
        for name, some in self.hints.get("need", {}).items():
            while "." in name and not (name in self.types and self.types[name].params): name = name.rsplit(".", 1)[0]
            needs[name] += [x for x in some if x not in needs[name]]
        nested = collections.defaultdict(list)
        for t in self.types.values(): nested[".".join(t.path[:-1])].append(t)
        for parent in list(nested):
            if parent and parent not in self.types and parent not in self.hosts:  # a namespace of which only the inner types are spoken of
                p = parent.split("."); self.types[parent] = Type(p, "enum"); nested[".".join(p[:-1])].append(self.types[parent])

        def level(t, depth=0):
            pad, name, n = "  " * depth, ".".join(t.path), 0
            outer = sum(1 for i in range(1, len(t.path)) if (q := self.types.get(".".join(t.path[:i]))) and q.params)
            bases = [what for (who, what), need in self.conforms.items() if who == name and not need and t.kind == "protocol"]
            raw = next((d for k, d in t.members.items() if k == ("rawValue", False)), None)
            hasraw = t.kind == "enum" and any(k[0] == "case" for k in t.members) and (raw or self.is_a(name, "Swift.RawRepresentable"))
            if hasraw: bases.insert(0, re.search(r": (.*)$", raw["text"][1])[1] if raw else "Swift.String"); self.guesses += 1
            if name in self.hints.get("base", {}): bases.insert(0, self.hints["base"][name])
            params = f"<{', '.join(self.named(t, outer))}>" if t.params and t.kind != "protocol" else ""
            head = self.hints.get("head", {}).get(name)
            kind = ("final class" if not t.open else "open class") if t.kind == "class" else t.kind
            out.append(f"{pad}public {kind} {self.called(Node('Identifier', t.path[-1], None))}{head if head else params}{' : ' + ', '.join(bases) if bases else ''}{' where ' + ', '.join(needs[name]) if needs.get(name) and params else ''} {{".replace("public open", "open"))
            inherited = {a for b in bases for a in (*self.assoc.get(b, ()), *self.implied.get(b, ()))}
            for a in sorted(self.implied.get(name, set()) - set(self.assoc.get(name, {})) - inherited): out.append(f"{pad}  associatedtype {a}")
            for a, need in self.assoc.get(name, {}).items(): out.append(f"{pad}  associatedtype {a}{' : ' + ', '.join(sorted(need)) if need else ''}")
            if t.kind == "struct" and self.is_a(name, "Swift.SetAlgebra") and not self.is_a(name, "Swift.OptionSet"):
                self.guesses += 1; self.conforms.setdefault((name, "Swift.OptionSet"), set())
                if ("rawValue", False) not in t.members: out.extend([pad + "  // GUESS: an option set, kept as a word", pad + "  public let rawValue: Swift.UInt", pad + "  public init(rawValue: Swift.UInt)"])
            for line in self.hints.get("add", {}).get(name, []): out.append(f"{pad}  {line}")
            for key, d in sorted(t.members.items(), key=lambda x: ("case" not in x[1], x[0][0], str(x[0]))):
                if f"{name}.{key[1] if key[0] == 'case' else key[0]}" in drop: continue
                if t.kind == "protocol" and "text" in d or "case" in d: out.append(f"{pad}  {self.tell(d, True, name)}")
                elif hasraw and (key[0] == "rawValue" or key[0] == "init" and key[1] == ("rawValue",)): out.append(f"{pad}  {self.tell(d, False, name)}")
                else: out.append(f"{pad}  {self.tell(d, False, name)}")
            for inner in nested.get(name, []) if name else []: level(inner, depth + 1)
            out.append(pad + "}")

        for t in nested.get("", []): level(t)
        for host in sorted(self.hosts):
            if nested.get(host): out.append(f"extension {host} {{"); [level(t, 1) for t in nested[host]]; out.append("}")
        for key, d in self.free.items(): out.append(self.tell(d))
        for (head, need), members in self.beyond.items():
            out.append(f"extension {head}{' where ' + ', '.join(need) if need else ''} {{")
            out += ["  " + self.tell(d) for key, d in members.items() if f"{head}.{key[0]}" not in drop]; out.append("}")
        for t in sorted(self.hashed): self.conforms.setdefault((t, "Swift.Hashable"), set())
        out += self.asked()
        for (who, what), need in self.conforms.items():
            t = self.types.get(who)
            if t and t.kind == "protocol" and not need or f"{who} : {what}" in drop: continue
            out.append(f"extension {who} : {what}{' where ' + ', '.join(sorted(need)) if need else ''} {{}}")
        body = "\n".join(out)
        used = sorted((self.uses | set(re.findall(r"(?<![\w.])([A-Z]\w+)\.", body)) & KNOWN | set(self.hints.get("import", []))) - {self.module, "Swift", "__C"})
        return "// swift-interface-format-version: 1.0\n// Read out of the names that surveyed apps bind (demand_face.py), not taken from an SDK\n" + "".join(f"import {m}\n" for m in used) + "import Swift\n" + body + "\n"


GENERIC = {"Swift.Array": ["Element"], "Swift.Optional": ["Wrapped"], "Swift.Set": ["Element"], "Swift.Dictionary": ["Key", "Value"], "SwiftUI.ModifiedContent": ["Content", "Modifier"], "SwiftUI.Binding": ["Value"],
           "Foundation.AttributeDynamicLookup": []}
PROTOCOLS = {"SwiftUI.View", "SwiftUI.Scene", "SwiftUI.WidgetConfiguration", "SwiftUI.ToolbarContent", "SwiftUI.CustomizableToolbarContent", "SwiftUI.Commands", "SwiftUI.Gesture", "SwiftUI.Shape", "SwiftUI.TableColumnContent", "SwiftUI.TableRowContent", "SwiftUI.TabContent"}
KNOWN = {"Foundation", "CoreGraphics", "SwiftUI", "Combine", "CoreMedia", "AppKit", "Dispatch", "ObjectiveC", "UniformTypeIdentifiers", "CoreText", "CoreVideo", "AVFoundation", "Metal", "QuartzCore"}


@lru_cache(None)
def homes_of(): return homes()


def missing(module):
    """Which of the names that apps want the built module exports; what is left, with the reason that the factory gives"""
    folder, arch = LAB / "factory" / module, os.environ.get("ARCH") or os.uname().machine
    nm = LAB / "swift-compiler/usr/bin/llvm-nm"; have = set()
    root = Path(os.environ.get("PARTS") or LAB / "parts-dev") / "libexec/darling"
    built = [p for p in (*(root / f"System/Library/Frameworks/{module}.framework").glob(f"Versions/*/{module}"), root / f"usr/lib/swift/libswift{module}.dylib", *folder.glob(f"*.{arch}.o"), *folder.glob("*.dylib"), folder / module, folder / f"libswift{module}.dylib") if p.is_file()]
    for p in built: have |= set(subprocess.run([str(nm), "--defined-only", "-g", "-j", *([] if p.suffix == ".o" else [f"--arch={arch}"]), str(p)], capture_output=True, text=True).stdout.split())
    want = mine_of(module)
    lost = [s for s in want if s not in have]; apps = set().union(*want.values()) if want else set()
    whole = [a for a in apps if not any(a in want[s] for s in lost)]
    print(f"{module}: {len(want) - len(lost)} of {len(want)} names that apps want, {len(whole)} of {len(apps)} apps get all; from {len(built)} files")
    if os.environ.get("SHOWN"):
        text = subprocess.run([str(LAB / "swift-compiler/usr/bin/swift-demangle"), "--compact"], input="\n".join(lost), capture_output=True, text=True).stdout.splitlines()
        for s, t in sorted(zip(lost, text), key=lambda x: (-len(want[x[0]]), x[1]))[:int(os.environ["SHOWN"])]: print(f"  {len(want[s]):3} {t[:220]}")


def mine_of(module):
    """The demanded names whose declaration stands in the module itself"""
    want, f = demand({module}), Face(module); out = {}
    for s, t in trees(want):
        n = t.kids[-1]
        while n.kids and n.kind not in NOMINAL and n.kind not in ("Module", "Extension", "ProtocolConformance"): n = n.kids[0]
        if (n.kids[-1].text if n.kind == "ProtocolConformance" else f.root(n)) == module: out[s] = want[s]
    return out


def main(*modules):
    if modules[0] == "missing": return [missing(m) for m in modules[1:]]
    if modules[0] == "learn":  # learn MODULE: writes the interface again if the last attempt taught something; says 0 then, 3 if not
        if not learn(modules[1]): sys.exit(3)
        modules = modules[1:2]
    OUT.mkdir(parents=True, exist_ok=True)
    want = demand(set(modules)); forest = dict(trees(want))
    for module in modules:
        f = Face(module); mine = {s: t for s, t in forest.items() if f"{module}\"" and any(n.kind == "Module" and n.text == module for n in t.walk())}
        for t in mine.values(): f.note(t)
        names, bad = 0, []
        for s, t in mine.items():
            try: f.read(s, t, want[s]); names += 1
            except Unknown as e: f.left[str(e)] += 1; bad.append(s)
        text = f.text(); (OUT / f"{module}.swiftinterface").write_text(text)
        print(f"{module}: {names} of {len(mine)} names read, {len(f.types)} types, {text.count(chr(10))} lines, {f.guesses} guesses" + (f"; not understood: {dict(f.left)}" if f.left else ""), flush=True)
        if os.environ.get("BAD"): print("\n".join(bad))


if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(__doc__)
    main(*sys.argv[1:])
