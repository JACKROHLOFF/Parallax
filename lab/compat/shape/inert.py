#!/usr/bin/env python3
"""inert.py FACTS TREE [--needs FOLDER]: which documented properties does Darling keep, but nobody ever looks at them? The app sets one, reads it back and finds what it set, and nothing on the screen or
elsewhere is different: the gap that is hardest to see. Reads Darling's own source: a setter puts its value into variables of the object; if nothing but the getter, the ways in and out of the object (init, copy, coder,
dealloc) and the setter itself uses these variables, and nobody asks the getter, the property has no effect.
OUT=file  "-[Class setX:]" a line, for the witness (which then says "hollow" when an app sets one)    TSV=file    TOP=n
A property can be meant for the app alone (tag, representedObject, identifier): those are in KEPT with a reason, or its documentation says that it only holds something."""
import collections, json, os, re, subprocess, sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from shape import senders  # noqa: E402

FOLDERS = ("src/external/cocotron", "src/external/foundation/src", "src/external/corefoundation", "src/external/metal", "src/frameworks", "src/private-frameworks", "src/external/swift/overlays", "src/external/OpenSwiftUI/Sources")
KEPT = re.compile(r"^set(?:Tag|RepresentedObject|Identifier|UserInfo|Delegate|DataSource|Name|Context|.*ContextInfo|Private\w*):$")  # for the app itself, or asked for by a general way
PLUMBING = re.compile(r"^(?:init|dealloc|copyWithZone|mutableCopyWithZone|encodeWithCoder|awakeFrom|\.cxx|description|debugDescription|hash|isEqual|finalize|_init|new)")
SIGNATURE = re.compile(r"^([-+])\s*(?:\([^{;]*?\)\s*)?((?:\w+\s*:\s*(?:\([^{;]*?\)\s*)?\w+\s*)+(?:,\s*\.\.\.)?|\w+)\s*(?:;\s*)?\{", re.M)


PROPERTY = re.compile(r"@property\s*(\([^)]*\))?\s*(?:\w+\s+)?([\w<>, ]+?[\s*]+)(\w+)\s*(?:[A-Z_]+\([^;]*\)\s*|[A-Z_]+\s*)*;")


def written_out(text):
    """The macros that make a getter and a setter, as the methods that they make."""
    pair = r"\n- (id) \1 { return \2; }\n- (void) \3: (id) value { \2 = value; }\n"
    text = re.sub(r"^NS_EXTRA_SYNTHESIZE_\w+\(\s*\w+\s*,\s*\w+\s*,\s*(\w+)\s*,[^,\n]+,\s*(\w+)\s*,\s*(\w+):\s*\)", pair.replace(r"\1", "@").replace(r"\2", r"\1").replace("@", r"\2"), text, flags=re.M)
    text = re.sub(r"^STORED_NUMBER\([^,\n]+,[^,\n]+,\s*(\w+)\s*,\s*(\w+)\s*,[^\n]*\)", r"\n- (id) \1 { return _stored_\1; }\n- (void) \2: (id) value { _stored_\1 = value; }\n", text, flags=re.M)
    return re.sub(r"^STORED_\w+\([^,\n]+,\s*(\w+)\s*,\s*(\w+)\s*[,)][^\n]*", r"\n- (id) \1 { return _stored_\1; }\n- (void) \2: (id) value { _stored_\1 = value; }\n", text, flags=re.M)


def properties(text):
    """[(class, name)] of the properties that can be set, for the compiler makes their methods where nobody wrote any"""
    text = re.sub(r"/\*.*?\*/|//[^\n]*", "", text, flags=re.S)
    for part in re.finditer(r"@interface\s+(\w+)(.*?)^\s*@end", text, re.S | re.M):
        for m in PROPERTY.finditer(part[2]):
            if "readonly" not in (m[1] or "") and "class" not in (m[1] or ""):
                yield part[1], m[3]


def methods(text):
    """[(class, sign, selector, body)] of one file, comments out"""
    text = written_out(re.sub(r"/\*.*?\*/|//[^\n]*", "", text, flags=re.S))
    for part in re.finditer(r"@implementation\s+(\w+)(.*?)^\s*@end", text, re.S | re.M):
        body, marks = part[2], list(SIGNATURE.finditer(part[2]))
        for m, after in zip(marks, marks[1:] + [None]):
            words = re.findall(r"(\w+)\s*:", re.sub(r"\([^()]*(?:\([^()]*\)[^()]*)*\)", "", m[2]))
            yield part[1], m[1], ":".join(words) + ":" if words else m[2].strip(), body[m.end():after.start() if after else len(body)]


def main():
    args = sys.argv[1:]
    folder = args.pop(args.index("--needs") + 1) if "--needs" in args else None
    args = [a for a in args if a != "--needs"]
    facts, tree, needs = json.loads(Path(args[0]).read_text()), Path(args[1]), senders(folder)
    names = {k: v[0] for k, v in facts["classes"].items()}
    want = {(names.get(o, o), sel): fw for o, sign, sel, _, _, fw, protocol, _ in facts["methods"] if not protocol and sign == "-"}
    everything, uses, asked, kept, homes = [], collections.defaultdict(set), collections.Counter(), {}, {}
    for f in FOLDERS:
        for p in (tree / f).rglob("*"):
            if p.suffix in (".m", ".mm", ".swift", ".c", ".h") and "/tests/" not in str(p) and "/Tests/" not in str(p) and p.is_file():
                text = p.read_text(errors="replace")
                kept.update(dict.fromkeys(properties(text)))
                if p.suffix in (".m", ".mm"):
                    everything += [(str(p.parent), *m) for m in methods(text)]
                if p.suffix != ".h":
                    code = re.sub(r"/\*.*?\*/|//[^\n]*", "", text, flags=re.S)
                    asked.update(re.findall(r"(?<=[\s\])])(\w+)\](?!\s*=)", code) + re.findall(r"\.(\w+)\b(?!\s*=[^=]|\()", code) + re.findall(r"@selector\((\w+)\)|@\"(\w+)\"", code) and [x for x in re.findall(r"(?<=[\s\])])(\w+)\]", code)] + re.findall(r"\.(\w+)\b(?!\s*=[^=]|\()", code) + re.findall(r"@selector\((\w+)\)", code) + re.findall(r"@\"(\w+)\"", code))
    # What the compiler makes: a property that nobody wrote a setter for is kept in _name, in every folder that has a part of its class.
    written = {(cls, sel) for _, cls, _, sel, _ in everything}
    for where, cls, *_ in everything:
        homes.setdefault(cls, set()).add(where)
    for cls, name in kept:
        setter = "set" + name[0].upper() + name[1:] + ":"
        if (cls, setter) not in written:
            everything += [(where, cls, "-", setter, f"_{name} = value;") for where in homes.get(cls, ())]
    for where, cls, sign, sel, body in everything:
        for v in set(re.findall(r"(?<![\w.])(_\w+|self->\w+)\b", body)):
            uses[where, v.removeprefix("self->")].add((cls, sel))
    rows = {}
    for where, cls, sign, sel, body in everything:
        named = re.match(r"set[A-Z]\w*:$", sel) is not None  # else a method like sendActionOn:, which keeps what it is given all the same
        if sign != "-" or ":" not in sel or KEPT.match(sel) or PLUMBING.match(sel) or (cls, sel) not in want:
            continue
        stored = {v for v in re.findall(r"(?<![\w.\[])(_\w+|self->\w+)\s*=[^=]", body)} | set(re.findall(r"&\s*(_\w+)", body)) | set(re.findall(r"\bNS_EXTRA\([^)]*\)->(\w+)\s*=", body))
        told = set(re.findall(r"(?<![\w@])([A-Za-z_]\w*)\s*\((?!\s*\^)", body)) - {"NS_EXTRA", "if", "while", "for", "switch", "return", "sizeof", "objc_storeWeak", "objc_storeStrong", "objc_setProperty_nonatomic_copy", "fabs", "MAX", "MIN", "BOOL", "id", "selector", "synchronized", "CFRetain", "CFRelease", "CFEqual", "NSEqualRects", "NSEqualSizes", "NSEqualPoints"}
        if told:
            continue  # it tells somebody by a function
        if not stored or re.search(r"\[\s*(?:self|super|_\w+|\w+)\s+(?!retain|copy|release|autorelease|isEqual|mutableCopy|will\w*ForKey|did\w*ForKey)\w+", body) and len(re.findall(r"\[", re.sub(r"\[[^\[\]]*\b(?:retain|copy|release|autorelease|isEqual\w*:[^\]]*|willChangeValueForKey:[^\]]*|didChangeValueForKey:[^\]]*)\]", "", body))) > 0:
            continue  # it tells somebody
        getter = sel[3].lower() + sel[4:-1] if named else sel.replace(":", "")
        getters = {getter, "is" + sel[3:-1], sel[3:-1], "_" + getter} if named else {getter}
        users = {(c, s) for v in stored for c, s in uses[where, v.removeprefix("self->")]} - {(cls, sel)}
        users = {(c, s) for c, s in users if s not in getters and not PLUMBING.match(s)}
        if not users and not any(asked[g] for g in getters):
            rows[f"-[{cls} {sel}]"] = (want[cls, sel], len(needs.get(sel, ())))
    order = sorted(rows.items(), key=lambda r: (-r[1][1], r[0]))
    setters = sum(sign == "-" and re.match(r"set[A-Z]\w*:$", sel) is not None and (cls, sel) in want for _, cls, sign, sel, _ in everything)
    print(f"{setters} documented properties can be set, {len(rows)} of them are only kept: nobody in Darling looks at them")
    print("by framework:", ", ".join(f"{f} {n}" for f, n in collections.Counter(r[0] for r in rows.values()).most_common(12)))
    for k, (fw, n) in order[:int(os.environ.get("TOP", "40"))]:
        print(f"  {n:3} apps  {fw:14} {k}")
    if "OUT" in os.environ:
        Path(os.environ["OUT"]).write_text("".join(k + "\n" for k, _ in order))
    if "TSV" in os.environ:
        Path(os.environ["TSV"]).write_text("".join(f"{fw}\t{k}\t{n}\n" for k, (fw, n) in order))


main()
