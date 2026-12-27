#!/usr/bin/env python3
"""facts.py GEN > facts.json: the shape of macOS's public interfaces, read from GEN, a checkout of github.com/madsmtm/objc2-generated.

That project (MIT, Apache 2.0 or Zlib) translates the headers of Apple's public SDK into Rust by machine. Here only facts are taken from it, no text: for each class its superclass
and protocols; for each method, C function and block the kinds of its values (a number of which size, an object, a structure); the numbers of the constants.
Nothing of it is kept in our repository; get.sh fetches it. shape.py compares Darling with it.

A kind is one word: v nothing, b yes-or-no, i1 i2 i4 i8 whole numbers by size, f4 f8 fractions, id cls sel ptr, {kinds} a structure, ? unknown."""
import json, os, re, sys
from collections import defaultdict
from pathlib import Path

PLAIN = {"bool": "b", "Bool": "b", "Boolean": "i1", "c_char": "i1", "c_schar": "i1", "c_uchar": "i1", "i8": "i1", "u8": "i1", "c_short": "i2", "c_ushort": "i2", "i16": "i2", "u16": "i2", "unichar": "i2",
         "c_int": "i4", "c_uint": "i4", "i32": "i4", "u32": "i4", "OSStatus": "i4", "FourCharCode": "i4", "c_long": "i8", "c_ulong": "i8", "c_longlong": "i8", "c_ulonglong": "i8", "i64": "i8", "u64": "i8",
         "isize": "i8", "usize": "i8", "NSInteger": "i8", "NSUInteger": "i8", "c_float": "f4", "f32": "f4", "c_double": "f8", "f64": "f8", "CGFloat": "f8", "()": "v", "Sel": "sel", "AnyClass": "cls",
         "CGPoint": "{f8f8}", "CGSize": "{f8f8}", "CGRect": "{f8f8f8f8}", "NSPoint": "{f8f8}", "NSSize": "{f8f8}", "NSRect": "{f8f8f8f8}", "CGVector": "{f8f8}", "CGAffineTransform": "{f8f8f8f8f8f8}",
         "NSRange": "{i8i8}", "c_void": "v", "AnyObject": "obj", "AnyProtocol": "obj", "Self": "obj", "NSZone": "opaque"}
NUMBER = {"NSIntegerMax": 2**63 - 1, "NSIntegerMin": -2**63, "NSUIntegerMax": 2**64 - 1, "NSNotFound": 2**63 - 1, "c_uint::MAX": 2**32 - 1, "c_int::MAX": 2**31 - 1, "u32::MAX": 2**32 - 1, "c_ulong::MAX": 2**64 - 1,
          "c_long::MAX": 2**63 - 1, "usize::MAX": 2**64 - 1, "u64::MAX": 2**64 - 1, "i64::MAX": 2**63 - 1, "u16::MAX": 65535}


def split(text):
    """At the commas that are not inside of brackets."""
    out, depth, at, last = [], 0, 0, ""
    for i, c in enumerate(text):
        if c in "<([{":
            depth += 1
        elif c in ")]}" or c == ">" and last != "-":
            depth -= 1
        elif c == "," and depth == 0:
            out.append(text[at:i])
            at = i + 1
        last = c
    return [t.strip() for t in out + [text[at:]] if t.strip()]


def close(text, at):
    """Where the bracket at `at` closes."""
    depth = 0
    for i in range(at, len(text)):
        depth += (text[i] == "(") - (text[i] == ")")
        if not depth:
            return i
    raise ValueError("a bracket stays open")


class Facts:
    def __init__(self):
        self.alias, self.structs, self.classes = {}, {}, {}
        self.protocols, self.categories = {}, {}  # a protocol and those it includes; a category (a trait of its own in Rust) and its class
        self.conforms, self.methods, self.functions, self.constants, self.statics = defaultdict(set), {}, {}, {}, {}
        self.exprs = []

    def kind(self, t, deep=0):
        t = t.strip().removeprefix("crate::")
        if deep > 12 or not t:
            return "?"
        if t in PLAIN:
            return PLAIN[t]
        if m := re.fullmatch(r"Option<(.*)>", t, re.S):
            return self.kind(m[1], deep + 1)
        if t.startswith(("Retained<", "Allocated<", "CFRetained<", "DispatchRetained<", "ProtocolObject<")):
            return "id" if not t.startswith("CFRetained<") else "ptr"
        if t.startswith(("unsafe extern", "extern")):
            return "ptr"
        if t.startswith("["):
            return "ptr"  # an array in an argument
        if m := re.match(r"(?:&(?:'\w+ )?(?:mut )?|\*mut |\*const |NonNull<)(.*)", t, re.S):
            inside = m[1].rstrip(">") if t.startswith("NonNull") else m[1]
            to = self.kind(inside, deep + 1) if not inside.startswith(("&", "*", "NonNull", "Option", "[")) else "ptr"
            return "cls" if to == "cls" else "id" if to in ("obj", "id") else "ptr"
        name = t.split("<")[0].split("::")[-1]
        if name in PLAIN:
            return PLAIN[name]
        if name in self.alias:
            return self.kind(self.alias[name], deep + 1)
        if name in self.structs:
            fields = self.structs[name]
            kinds = [self.kind(f, deep + 1) for f in fields] if fields is not None else ["?"]
            return "?" if "?" in "".join(kinds) or not kinds else "{" + "".join(k.strip("{}") for k in kinds) + "}"
        if name in self.classes or name in self.protocols or name in ("Object", "Retained", "ProtocolObject", "ObjectType", "KeyType", "NSObject"):
            return "obj"
        if name in ("Block", "DynBlock", "RcBlock", "SendableBlock"):
            return "opaque"
        return "?"

    def names(self, text):
        """First pass: what is a class, a structure, another name for a type."""
        for m in re.finditer(r"extern_class!\((.*?)\n\);", text, re.S):
            name, above = re.search(r"pub struct (\w+)", m[1]), re.search(r"super\(([^)]*)\)", m[1])
            if name:
                own = re.search(r'name = "([^"]+)"', m[1])
                self.classes[name[1]] = [own[1] if own else name[1], [a.split("<")[0].strip() for a in split(above[1])] if above else ["NSObject"]]
        for m in re.finditer(r"pub unsafe trait (\w+)(?:\s*:\s*([^{]*?))?\s*\{", text):
            if "Sealed" in (m[2] or ""):
                self.categories[m[1]] = ""
            else:
                self.protocols[m[1]] = [p.strip().split("<")[0] for p in (m[2] or "").split("+") if p.strip() and p.strip() not in ("MainThreadOnly", "Send", "Sync", "ClassType", "Sized")]
        for m in re.finditer(r"^pub type (\w+)(?:<[^>]*>)? = (.*?);", text, re.S | re.M):
            self.alias.setdefault(m[1], m[2])
        for m in re.finditer(r"^pub struct (\w+)\(pub (.*?)\);", text, re.S | re.M):
            self.alias.setdefault(m[1], m[2])
        for m in re.finditer(r"#\[repr\(C[^)]*\)\][^{;]*?pub struct (\w+) \{(.*?)\n\}", text, re.S):
            fields = re.sub(r"//[^\n]*|#\[[^\]]*\]", "", m[2])
            self.structs.setdefault(m[1], None if "_inner" in fields or "[" in fields else [f.split(":", 1)[1] for f in split(fields) if ":" in f])

    def read(self, text, framework):
        """Second pass: methods, functions, constants."""
        text = re.sub(r"^impl<[^{;]*\n\{", lambda m: re.sub(r"\s*\n\s*", " ", m[0]), text, flags=re.M)  # a header over several lines: the classes that hold two kinds of things
        for m in re.finditer(r"unsafe impl(?:<.*?>)? (\w+)(?:<.*?>)? for (\w+)(?:<.*?>)? \{\}", text):
            if m[1] in self.categories:
                self.categories[m[1]] = self.categories[m[1]] or m[2]
            elif m[1] not in ("Send", "Sync"):
                self.conforms[m[2]].add(m[1])
        where = [(m.start(), m[2] or m[3], bool(m[3])) for m in re.finditer(r"^(?:impl(<.*?>)? (\w+)(?:<.*?>)? \{|    pub (?:unsafe )?trait (\w+))", text, re.M)]
        i = 0
        for m in re.finditer(r"#\[unsafe\(method\(([^)]*)\)\)\]((?:\s*#\[(?:[^\[\]]|\[[^\]]*\])*\]|\s*//[^\n]*)*)\s*(?:pub )?(?:unsafe )?fn \w+", text):
            at = text.index("(", m.end())
            end = close(text, at)
            stop = text.index(";", end)
            inside, back = text[at + 1:end], re.sub(r"\bwhere\b.*", "", text[end + 1:stop], flags=re.S).strip().removeprefix("->").strip()
            while i + 1 < len(where) and where[i + 1][0] < m.start():
                i += 1
            if not where or where[i][0] > m.start():
                continue
            owner = where[i][1]
            protocol = owner in self.protocols
            args = [a.split(":", 1) for a in split(re.sub(r"//[^\n]*|#\[[^\]]*\]", "", inside))]
            on = args and re.match(r"(&|mut |)self$|this$|self$", args[0][0].strip())
            kinds = [self.kind(a[1]) for a in args if len(a) > 1 and a[0].strip() not in ("self", "this", "mtm")]
            selector, back = m[1], back or "()"
            if selector.endswith(":_"):
                selector = selector[:-1]
                kinds.append("ptr")
                good = split(re.fullmatch(r"Result<(.*)>", back, re.S)[1])[0] if back.startswith("Result<") else back
                back = "bool" if good == "()" else good
            if selector.count(":") != len(kinds):
                continue
            before = text[max(0, m.start() - 400):m.start()]
            optional = "#[optional]" in before.rsplit(";", 1)[-1]
            self.methods.setdefault((owner, "-" if on else "+", selector), [self.kind(back) if back != "()" else "v", kinds, framework, protocol, optional])
        for m in re.finditer(r'extern "C(?:-unwind)?" \{(.*?)\n\s*\}', text, re.S):
            for f in re.finditer(r"\bfn (\w+)\(", m[1]):
                if re.search(r"[<:,(&] *(unsafe extern \S+ )?$", m[1][:f.start()]):
                    continue
                end = close(m[1], f.end() - 1)
                back = m[1][end + 1:m[1].index(";", end)].strip().removeprefix("->").strip()
                args = [a.split(":", 1)[1] for a in split(re.sub(r"//[^\n]*|#\[[^\]]*\]", "", m[1][f.end():end])) if ":" in a]
                self.functions.setdefault(f[1], [self.kind(back) if back else "v", [self.kind(a) for a in args], framework, "..." in m[1][f.end():end]])
            for s in re.finditer(r"pub static (?:mut )?(\w+): (.*?);", m[1], re.S):
                self.statics.setdefault(s[1], [self.kind(s[2]), framework])
        for owner, body in re.findall(r"^impl (\w+) \{(.*?)\n\}", text, re.S | re.M) + re.findall(r"^    impl (\w+): \w+ \{(.*?)\n    \}", text, re.S | re.M):
            for c in re.finditer(r'#\[doc\(alias = "(\w+)"\)\]((?:\s*#\[(?:[^\[\]]|\[[^\]]*\])*\])*)\s*(?:pub )?const (\w+)(?:: Self)? = (.*?);', body, re.S):
                self.exprs.append((c[1], owner, c[3], c[4], framework))
        for c in re.finditer(r"^pub const (\w+): (\w+) = (.*?);", text, re.S | re.M):
            self.exprs.append((c[1], "", c[1], c[3], framework))

    def settle(self):
        """The numbers of the constants; some are written with the names of others."""
        known, by = dict(NUMBER), {}
        for _ in range(6):
            for name, owner, short, expr, framework in self.exprs:
                if name in by:
                    continue
                e = re.sub(r"\s+as (_|\w+)", "", expr.strip())
                e = re.sub(r"\bSelf\((.*)\)$", r"\1", e)
                e = re.sub(r"\b(\w+)::(\w+)\.(?:0|bits\(\))", lambda m: str(known.get((m[1] if m[1] != "Self" else owner, m[2]), "?")), e)
                e = re.sub(r"\b[A-Za-z_]\w*(?:::\w+)?(?:\.0)?\b", lambda m: str(known.get(m[0].removesuffix(".0"), "?")) if not re.fullmatch(r"0x[0-9a-fA-F_]+", m[0]) else m[0], e)
                if not re.fullmatch(r"[-+*/|&<>()~! 0-9a-fA-Fx_]+", e):
                    continue
                try:
                    v = eval(e.replace("!", "~"), {"__builtins__": {}})
                except Exception:
                    continue
                if isinstance(v, int):
                    known[name] = known[(owner, short)] = by[name] = v
                    self.constants[name] = [v, framework, owner]


def main():
    gen, f = Path(sys.argv[1]), Facts()
    files = [(p, re.sub(r"^\s*///[^\n]*\n", "", p.read_text(), flags=re.M)) for p in sorted(gen.rglob("*.rs"))]
    skip = {"UIKit", "WatchKit", "TVMLKit", "TVUIKit", "TVServices", "CarPlay", "ClockKit", "HealthKitUI", "MessageUI", "Messages"}
    files = [(p, t) for p, t in files if p.relative_to(gen).parts[0] not in skip]
    for _, t in files:
        f.names(t)
    for p, t in files:
        f.read(t, p.relative_to(gen).parts[0])
    f.settle()
    json.dump({"classes": {k: [v[0], v[1], sorted(f.conforms[k])] for k, v in f.classes.items()}, "protocols": f.protocols,
               "methods": [[f.categories.get(k[0]) or k[0], *k[1:], *v] for k, v in f.methods.items()], "functions": f.functions,
               "constants": f.constants, "statics": f.statics}, sys.stdout)
    unknown = sum("?" in [m[0], *m[1]] for m in f.methods.values())
    print(f"{len(f.classes)} classes, {len(f.methods)} methods ({unknown} with a kind that isn't understood), {len(f.functions)} functions, {len(f.constants)} constants of {len(f.exprs)}, {len(f.statics)} variables", file=sys.stderr)


if __name__ == "__main__":
    main()
