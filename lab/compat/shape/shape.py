#!/usr/bin/env python3
"""shape.py: does what Darling has fit the shape of macOS's public interfaces? The names alone say little: an app that was built for a Mac calls a method with the values where macOS wants them,
so a method with another kind of value gets rubbish, and a constant with another number means something else. Nothing is run; both processors, all frameworks, in seconds.

shape.py methods FACTS ROOT [OVER...] [--needs FOLDER]   methods of Darling whose values are of another kind, superclasses and protocols that differ
shape.py headers FACTS TREE [--needs FOLDER]             constants with another number and C functions with other kinds of values, in Darling's own headers (its libraries are built with them)
FACTS comes from facts.py. ROOT is libexec/darling of a build; files in an OVER folder count before it. --needs: the surveyed apps (demand/needs), to rank by the apps that send a message.
TSV=file writes every finding, one per line. ARCH=arm64 looks at the other processor.  LLVM=folder with llvm-objdump, CLANG=clang.

Findings about methods, worst first:
  other     a fraction where a whole number is meant, a structure where a pointer is, no answer where one is expected: the app gets rubbish
  narrow    the answer is read wider than it is written, or an argument is read wider than it was given: rubbish in the upper half
  cut       an argument is read narrower than it was given: NSNotFound turns into -1
  object    an object where a number is meant, or the other way round
  parent    the class doesn't inherit from what it should
  protocol  the class doesn't say that it follows a protocol, so Swift's casts and conformsToProtocol: fail"""
import collections, concurrent.futures, json, os, re, subprocess, sys, tempfile
from pathlib import Path

ARCH, SIZE = os.environ.get("ARCH", "x86_64"), {"b": 1, "i1": 1, "i2": 2, "i4": 4, "i8": 8, "id": 8, "cls": 8, "sel": 8, "ptr": 8}
CODES = {"c": "i1", "C": "i1", "B": "b", "s": "i2", "S": "i2", "i": "i4", "I": "i4", "l": "i4", "L": "i4", "q": "i8", "Q": "i8", "f": "f4", "d": "f8", "v": "v", "@": "id", "#": "cls", ":": "sel", "*": "ptr"}
WORST = ["other", "narrow", "cut", "object", "parent", "protocol"]


def decode(code):
    """The kinds in an Objective-C type code: [answer, self, _cmd, arguments...]"""
    out, i = [], 0

    def one(i):
        while code[i] in "rnNoORVA+j":
            i += 1
        c = code[i]
        if c == "^":
            return "ptr", one(i + 1)[1] if code[i + 1] != "?" else i + 2
        if c == "@":
            if code[i + 1:i + 2] == "?":
                i += 1
                if code[i + 1:i + 2] == "<":
                    depth = 0
                    while True:
                        i += 1
                        depth += (code[i] == "<") - (code[i] == ">")
                        if not depth:
                            break
                return "ptr", i + 1
            if code[i + 1:i + 2] == '"':
                return "id", code.index('"', i + 2) + 1
            return "id", i + 1
        if c in "{(":
            end = {"{": "}", "(": ")"}[c]
            i += 1
            while code[i] not in "=" + end:
                i += 1
            if code[i] == end:
                return "?", i + 1
            i, inside = i + 1, []
            while code[i] != end:
                if code[i] == '"':
                    i = code.index('"', i + 1) + 1
                k, i = one(i)
                inside.append(k)
            return ("{" + "".join(k.strip("{}") for k in inside) + "}" if c == "{" and "?" not in "".join(inside) else "?"), i + 1
        if c == "[":
            depth = 0
            while True:
                depth += (code[i] == "[") - (code[i] == "]")
                i += 1
                if not depth:
                    return "?", i
        if c == "b":
            return "?", re.compile(r"\d*").match(code, i + 1).end()
        return CODES.get(c, "?"), i + 1
    while i < len(code):
        k, i = one(i)
        i = re.compile(r"[-+]?\d*").match(code, i).end()
        out.append(k)
    return out


def judge(want, have, answer):
    """want: macOS, have: Darling. None if they fit."""
    if want == have or "?" in want + have or answer and want == "v":
        return None
    w, h = SIZE.get(want), SIZE.get(have)
    if w is None or h is None:
        # structures of the same size of the same sort of values are passed the same way
        return None if want.strip("{}") == have.strip("{}") else "other"
    objects = {"id", "cls", "sel", "ptr"}
    if w == h:
        pointer = (want in objects) + (have in objects)
        return "object" if pointer == 1 or {want, have} & {"sel"} and pointer == 2 and "id" in (want, have) else None
    if answer:
        return "narrow" if h < w else None
    return "narrow" if h > w else "cut"


def image(path):
    """[(class, sign, selector, code)], {class: superclass}, {class: protocols} of one library"""
    tool = Path(os.environ["LLVM"]) / "llvm-objdump" if "LLVM" in os.environ else "llvm-objdump"
    text = subprocess.run([str(tool), "--macho", "--arch", ARCH, "--objc-meta-data", str(path)], capture_output=True, text=True, errors="replace").stdout
    methods, parents, protocols, code, cls, state = [], {}, collections.defaultdict(set), "", None, ""
    new = False
    for line in text.split("\n"):
        s = line.strip()
        if s.startswith("types "):
            code = s.split(" ", 2)[2] if s.count(" ") > 1 else ""
        elif s.startswith("imp ") and (m := re.search(r"([-+])\[(\w+)(?:\([^)]*\))? ([^\]]+)\]", s)):
            methods.append((m[2], m[1], m[3], code))
        elif m := re.match(r"[0-9a-f]{8,} 0x[0-9a-f]+ _OBJC_CLASS_\$_(\w+)", s):
            cls, state = m[1], ""
        elif m := re.match(r"[0-9a-f]{8,} 0x[0-9a-f]+ __OBJC_\$_CATEGORY_(\w+?)_\$_", s):
            cls, state = m[1], ""
        elif s.startswith(("Contents of", "Meta Class")):
            state = "meta" if s.startswith("Meta") else ""
            cls = cls if state else None
        elif s.startswith("superclass ") and cls and state != "meta" and (m := re.search(r"_OBJC_CLASS_\$_(\w+)", s)):
            parents[cls] = m[1]
        elif s.startswith("baseProtocols ") or s.startswith("protocols "):
            state = state if state == "meta" else "protocols"
        elif s.startswith("cls ") and (m := re.search(r"_OBJC_CLASS_\$_(\w+)", s)):
            cls = m[1]
        elif state == "protocols" and s.startswith("isa "):
            new = True  # the next name is a protocol's, those after it are its methods'
        elif state == "protocols" and new and (m := re.match(r"name 0x[0-9a-f]+ (\w+)", s)) and cls:
            protocols[cls].add(m[1])
            new = False
        elif s.startswith(("ivars ", "weakIvarLayout", "baseProperties")) and state == "protocols":
            state = ""
    return methods, parents, protocols


def libraries(root, over):
    found = {}
    for base in [root, *over]:
        for folder in ("System/Library/Frameworks", "System/Library/PrivateFrameworks", "usr/lib", "System/iOSSupport"):
            for d, inside, names in os.walk(base / folder):
                inside[:] = [i for i in inside if i not in ("Headers", "Resources", "Modules", "python2.7", "ruby")]
                for n in names:
                    p = Path(d) / n
                    if (n.endswith(".dylib") or "." not in n) and not p.is_symlink() and p.stat().st_size > 8000:
                        found[str(p.relative_to(base))] = p
    return found


def senders(folder):
    count = collections.defaultdict(set)
    if folder:
        for f in Path(folder).glob("*.json"):
            app = json.loads(f.read_text())
            for n in app.get("sent", []):
                count[n].add(f.stem)
            for part in ("hard", "weak"):
                for names in app.get(part, {}).values():
                    for n in names:
                        count[n.removeprefix("_")].add(f.stem)
    return count


def methods(facts, root, over, needs):
    with concurrent.futures.ThreadPoolExecutor() as pool:
        images = dict(zip(libs := libraries(root, over), pool.map(image, libs.values())))
    classes, rows = {k: v for k, v in facts["classes"].items()}, []
    # an app may override or answer through any class: a macOS method is known by its class and all classes below it
    want = {(classes.get(o, [o])[0], sign, sel): (back, args, fw) for o, sign, sel, back, args, fw, protocol, _ in facts["methods"] if not protocol}
    asked = {(sign, sel): (back, args, fw, o) for o, sign, sel, back, args, fw, protocol, _ in facts["methods"] if protocol}
    above = {v[0]: v[1] for v in classes.values()}
    parents, protos, seen = {}, collections.defaultdict(set), 0
    for lib, (ms, ps, cs) in images.items():
        parents.update(ps)
        for c, p in cs.items():
            protos[c] |= p
    for lib, (ms, _, _) in images.items():
        for cls, sign, sel, code in ms:
            fact = next((want[(c, sign, sel)] for c in [cls, *above.get(cls, []), *up(cls, parents)] if (c, sign, sel) in want), None)
            if not fact or not code:
                continue
            seen += 1
            try:
                have = decode(code)
            except (IndexError, ValueError):
                continue
            back, args, fw = fact
            wrong = [(j, "answer", back, have[0]) for j in [judge(back, have[0], True)] if j] + [(j, f"argument {i + 1}", w, h) for i, (w, h) in enumerate(zip(args, have[3:])) if (j := judge(w, h, False))]
            for j, place, w, h in wrong:
                rows.append((j, len(needs.get(sel, ())), Path(lib).name, f"{sign}[{cls} {sel}]", f"{place}: {w}, not {h}"))
    for rust, (cls, chain, follows) in classes.items():
        if cls not in parents:
            continue
        mine = up(cls, parents)
        for a in chain:
            if a not in mine and a in parents:
                rows.append(("parent", len(needs.get("OBJC_CLASS_$_" + cls, ())), "", cls, f"should inherit from {a}, has {' '.join(mine)}"))
                break
        have, todo = set(), [p for c in [cls, *mine] for p in protos.get(c, ())]
        while todo:  # a protocol brings those it includes
            p = todo.pop()
            if p not in have:
                have.add(p)
                todo += [named(q) for q in facts["protocols"].get(p, ())]
        for p in map(named, follows):
            if p not in have and p != "NSObject":
                rows.append(("protocol", len(needs.get("OBJC_CLASS_$_" + cls, ())), "", cls, p))
    return rows, f"{seen} methods of Darling have a known shape on macOS"


def named(p):
    """Rust gives a protocol that is called like a class another name."""
    return NAMES.get(p, p)


NAMES = {"NSObjectProtocol": "NSObject", "NSAccessibilityElementProtocol": "NSAccessibilityElement", "NSTextAttachmentCellProtocol": "NSTextAttachmentCell"}


def up(cls, parents):
    out = []
    while cls in parents and parents[cls] not in out:
        cls = parents[cls]
        out.append(cls)
    return out


def main():
    args = sys.argv[1:]
    folder = args.pop(args.index("--needs") + 1) if "--needs" in args else None
    args = [a for a in args if a != "--needs"]
    if len(args) < 3:
        sys.exit(__doc__)
    facts, needs = json.loads(Path(args[1]).read_text()), senders(folder)
    if args[0] == "methods":
        rows, said = methods(facts, Path(args[2]).resolve(), [Path(a).resolve() for a in args[3:]], needs)
    else:
        import headers
        rows, said = headers.compare(facts, Path(args[2]).resolve(), needs)
    rows = sorted(set(rows), key=lambda r: ((WORST + [r[0]]).index(r[0]), -r[1], r[2:]))
    if "TSV" in os.environ:
        Path(os.environ["TSV"]).write_text("".join("\t".join(map(str, r)) + "\n" for r in rows))
    print(said)
    for kind, n in collections.Counter(r[0] for r in rows).items():
        print(f"\n{kind}: {n}, {sum(r[1] > 0 for r in rows if r[0] == kind)} of them used by surveyed apps")
        for r in [r for r in rows if r[0] == kind][:int(os.environ.get("TOP", "12"))]:
            print(f"  {r[1]:3} apps  {r[3]}  {r[4]}" + (f"  ({r[2]})" if r[2] else ""))


if __name__ == "__main__":
    main()
