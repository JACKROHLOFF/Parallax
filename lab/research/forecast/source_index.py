#!/usr/bin/env python3
"""source_index.py OUT.json TREE... [--written FOLDER]: which Objective-C methods does Darling's source have, and which of them do nothing? Nothing is built or run, about 30 seconds.

TREE       a Darling source tree with our patches laid in (see README.md: how the tree of this research was put together)
--written  the factory's generated frameworks, unpacked (factory/objc/written/NAME.tar.xz -> FOLDER/NAME)

OUT.json: {"above": {class: class above}, "methods": {"-[Class selector]": [kind, file:line]}, "placeholders": [classes that only forward every message to a stub], "functions": {C function: [kind, file:line]}}
Kinds:  real   has a body that does something          says    does nothing and says so in the log ("Stub called", NSUnimplementedMethod, STUB)
        empty  returns nothing or a fixed nil, 0 or NO  kept    a property that the compiler writes: it keeps its value (whether anybody looks at it: compat/shape/inert.py)
A method that is meant to be empty, for others to override, is "empty" too: what that means is for the reader of a finding."""
import collections, json, re, sys
from pathlib import Path

SIGNATURE = re.compile(r"^([-+])\s*(?:\([^{;]*?\)\s*)?((?:\w*\s*:\s*(?:\((?:[^(){;]|\([^(){;]*(?:\([^()]*\))?[^(){;]*\))*\)\s*)?(?:__unused\s+)?\w+\s*)+(?:,\s*\.\.\.)?|\w+)\s*(?:__attribute__\s*\(\(.*?\)\)\s*|NS_\w+(?:\([^)]*\))?\s*)*;?\s*\{", re.M)
PROPERTY = re.compile(r"@property\s*(\([^)]*\))?\s*([^;{}]*?)\s*;", re.S)
COMMENT = re.compile(r"/\*.*?\*/|//[^\n]*", re.S)
SAYS = re.compile(r"Stub called|STUB|[uU]nimplemented|not implemented|DarlingStub")
NOTHING = re.compile(r"^(?:\s|;|\(void\)\s*\w+\s*;|return\s*;|return\s*\(?\s*(?:nil|NULL|Nil|0(?:\.0*)?f?|NO|FALSE|false|NSZeroRect|NSZeroSize|NSZeroPoint|CGRectZero|CGSizeZero|CGPointZero|@\"\"|\(\w[\w ]*\*?\)\s*0)\s*\)?\s*;)*$")
SKIP = re.compile(r"/(?:dev-stubs|tests?|Tests|examples?|\.git|donors)/")


def blank(text):
    """Comments out, places kept"""
    return COMMENT.sub(lambda m: re.sub(r"[^\n]", " ", m[0]), text)


def body_at(text, start):
    """The text between the brace that ends at start and its partner"""
    deep, i, n = 1, start, len(text)
    while i < n:
        c = text[i]
        if c in "\"'":
            j = i + 1
            while j < n and text[j] != c and text[j] != "\n":
                j += 2 if text[j] == "\\" else 1
            i = j
        elif c == "{": deep += 1
        elif c == "}":
            deep -= 1
            if not deep: return text[start:i]
        i += 1
    return text[start:]


def selector(words):
    """The name out of a method's head: after each colon stands one word that is the value's name, what follows it belongs to the next part"""
    names = re.sub(r"\((?:[^()]|\((?:[^()]|\([^()]*\))*\))*\)", " ", re.sub(r"\b__unused\b", "", words))
    parts = names.split(":")
    if len(parts) == 1: return words.strip()
    out = [parts[0].strip()]
    for p in parts[1:-1]:
        w = p.split()
        out.append(w[1] if len(w) > 1 else "")
    return ":".join(out) + ":"


def kind(body):
    if NOTHING.match(body): return "empty"
    if SAYS.search(body):
        rest = re.sub(r"[^\n;{}]*(?:Stub called|STUB|[uU]nimplemented|not implemented|DarlingStub)[^\n;]*;?", "", body)
        rest = re.sub(r"(?:if\s*\([^)]*\)|static\s+\w+[^;]*;|dispatch_once[^;]*;|[{}])", "", rest)
        if NOTHING.match(rest) or len(rest.strip()) < 60: return "says"
    return "real"


FUNCTION_STUB = re.compile(r"^(?!static)[\w*][\w \t*]*?\b(\w+)\s*\([^;{}]*\)\s*\{\s*(?:if\s*\(\s*verbose\s*\)\s*)?(?:puts|printf|NSLog)\s*\(\s*@?\"(?:STUB|Stub)[^\n]*\)\s*;\s*(?:return[^;]*;)?\s*\}", re.M)


FUNCTION = re.compile(r"^(?!static\b|typedef\b|if\b|else\b|return\b)[A-Za-z_][\w \t*]*?[\s*](\w+)\s*\([^;{}()]*(?:\([^()]*\)[^;{}()]*)*\)\s*\{", re.M)


def main():
    args = sys.argv[1:]
    written = args.pop(args.index("--written") + 1) if "--written" in args else None
    out, *trees = [a for a in args if a != "--written"]
    above, methods, placeholders, written_out, functions, implemented, macros, real_functions = {}, {}, set(), set(), {}, collections.defaultdict(list), set(), set()
    better = {"real": 3, "kept": 2, "says": 1, "empty": 0}

    def add(name, k, where):
        if name not in methods or better[k] > better[methods[name][0]]: methods[name] = [k, where]

    def read(root, p, home):
        raw = p.read_text(errors="replace")
        if "@interface" not in raw and "@implementation" not in raw and "STUB" not in raw and "@protocol" not in raw and "#define" not in raw and p.suffix == ".h": return
        text, where = blank(raw), f"{home}{p.relative_to(root)}"
        line = lambda at: text.count("\n", 0, at) + 1
        for part in re.finditer(r"@interface\s+(\w+)\s*(?:<[^>]*>\s*)?(?::\s*(\w+))?(.*?)^\s*@end", text, re.S | re.M):
            if part[2]: above.setdefault(part[1], part[2])
            for m in PROPERTY.finditer(part[3]):
                words = re.findall(r"\w+", re.sub(r"\b[A-Z][A-Z_]{3,}\w*(?:\([^)]*\))?", "", re.sub(r"<[^>]*>", "", m[2])))
                if (block := re.search(r"\^\s*(?:\w+\s+)?(\w+)\s*\)", m[2])): words = [block[1]]
                if not words: continue
                traits, name = m[1] or "", words[-1]
                sign = "+" if re.search(r"\bclass\b", traits) else "-"
                getter = re.search(r"getter\s*=\s*(\w+)", traits); setter = re.search(r"setter\s*=\s*(\w+:)", traits)
                props[part[1]].append((sign, getter[1] if getter else name, None if "readonly" in traits else setter[1] if setter else f"set{name[0].upper()}{name[1:]}:", f"{where}:{line(part.start(3) + m.start())}"))
        if p.suffix == ".h":
            for m in re.finditer(r"^[ \t]*#[ \t]*define[^\n]*\\\n(?:[^\n]*\\\n)*[^\n]*", text, re.M): macros.update(re.findall(r"\w+", m[0]))
            return
        for part in re.finditer(r"@implementation\s+(\w+)(.*?)(?:^\s*@end|\Z)", text, re.S | re.M):
            implemented[part[1]].append(where)
            (placeholders if "DarlingStubMethodSignature" in part[2] else written_out).add(part[1])
            at = part.start(2)
            for m in SIGNATURE.finditer(part[2]):
                add(f"{m[1]}[{part[1]} {selector(m[2])}]", kind(body_at(text, at + m.end())), f"{where}:{line(at + m.start())}")
            for m in re.finditer(r"@dynamic\s+([^;]+);", part[2]):
                for n in re.findall(r"\w+", m[1]):
                    for s in (n, f"set{n[0].upper()}{n[1:]}:"): add(f"-[{part[1]} {s}]", "real", f"{where}:{line(at + m.start())}")
            # macros that write a getter and a setter
            for m in re.finditer(r"^(?:NS_EXTRA_SYNTHESIZE_\w+|STORED_\w+|\w*SYNTHESIZE\w*)\(([^\n]*)\)", part[2], re.M):
                for n in re.findall(r"\b(set\w+)\b", m[1]): add(f"-[{part[1]} {n}:]", "kept", f"{where}:{line(at + m.start())}")
                for n in re.findall(r"\b(\w+)\b", m[1]): add(f"-[{part[1]} {n}]", "kept", f"{where}:{line(at + m.start())}")
        for m in re.finditer(r"^[ \t]*#[ \t]*define[^\n]*(?:\\\\\n[^\n]*)*", text, re.M): macros.update(re.findall(r"\w+", m[0]))
        real_functions.update(m[1] for m in FUNCTION.finditer(text) if not SAYS.search(body_at(text, m.end())[:400]))
        for m in FUNCTION_STUB.finditer(text): functions.setdefault(m[1], ["says", f"{where}:{line(m.start())}"])

    props = collections.defaultdict(list)
    for i, tree in enumerate([*trees, *([written] if written else [])]):
        root = Path(tree)
        home = "written/" if written and tree == written else ""
        for p in sorted(root.rglob("*")):
            if p.suffix in (".m", ".mm", ".h", ".c", ".cpp", ".cc") and not SKIP.search(f"/{p.relative_to(root)}") and p.is_file(): read(root, p, home)
    for cls, some in props.items():
        if cls not in implemented: continue
        for sign, getter, setter, where in some:
            for s in (getter, setter):
                if s and f"{sign}[{cls} {s}]" not in methods: methods[f"{sign}[{cls} {s}]"] = ["kept", where]
    Path(out).write_text(json.dumps({"above": above, "classes": sorted(implemented), "methods": methods, "placeholders": sorted(placeholders - written_out), "functions": {k: v for k, v in functions.items() if k not in real_functions}, "macros": sorted(macros)}))
    print(f"{len(implemented)} classes, {len(methods)} methods:", dict(collections.Counter(k for k, _ in methods.values())), f"; {len(placeholders)} placeholder classes, {len(functions)} C functions that only say so")


if __name__ == "__main__": main()
