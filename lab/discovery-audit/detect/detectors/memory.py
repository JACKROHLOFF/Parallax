"""Made and never let go. Only for files that count references by hand."""
import collections, re
from kit import detector, lead, title, place, names

MAKES = re.compile(r"(?:^|[;{}])\s*(?:const\s+|__block\s+)?[A-Za-z]\w*(?:\s*<[^<>;=]*>)?[\s*]+([a-zA-Z]\w*)\s*=\s*(\[\[?\s*\w+\s+alloc\s*\][^;]*|\[[^;=]*\s(?:copy|mutableCopy|retain)\s*\]|\[\s*\w+\s+new\s*\]|(?:CF|CG|CT|IO|CV|CM|Sec|LS)\w*?(?:Create|Copy)\w*\s*\([^;]*);")
MAKER = re.compile(r"\balloc\s*\]|\scopy\s*\]|\smutableCopy\s*\]|\sretain\s*\]|\snew\s*\]|Create\w*\s*\(|Copy\w*\s*\(")
KEEPS = r"(?:\[\s*(?:\(\w+\)\s*)?{v}\s+(?:release|autorelease|invalidate|drain|close)\b|\[[^\];]*\b{v}\b[^\];]*\]\s*autorelease\]|\bCF(?:Release|MakeCollectable|AutoRelease|Autorelease|BridgingRelease)\s*\([^;]*\b{v}\b|\w*[rR]elease\w*\s*\([^;]*\b{v}\b|\breturn\b[^;]*\b{v}\b|=\s*(?:\([^)]*\)\s*)?{v}\s*[;,)]|\w*(?:free|Free|destroy|Destroy|Close|consume)\w*\s*\([^;]*\b{v}\b|&\s*{v}\b|[?:]\s*{v}\b|\b{v}\s*=\s*\[\s*{v}\s+autorelease|initWith\w*NoCopy|[\w\])]\s*=[^;=]*\b{v}\b|(?:RELEASE|DESTROY|AUTORELEASE)\s*\(\s*{v}\b|setReleasedWhenClosed|(?<![\w\[])(?!(?:CF|CG|CT|IO|CV|CM|NS|Sec|strlen|mem|if|while|for|switch|sizeof|objc_)\w*\s*\()[A-Za-z_]\w*\s*\([^;]*\b{v}\b)"


def kept(v, rest):
    """Does any statement after it hand V on, give it back or let it go?"""
    word, keeps = re.compile(rf"\b{re.escape(v)}\b"), re.compile(KEEPS.replace("{v}", re.escape(v)))
    return any(word.search(s) and keeps.search(s + ";") for s in rest.split(";"))


def counts_by_hand(c, path):
    if path not in c.hand: c.hand[path] = any(re.search(r"\s(?:release|autorelease|retain)\s*\]", m.body) for m in c.src_methods(path)) or path.endswith(".c")
    return c.hand[path]


@detector("never-released", "An object is made in a method and neither released, returned nor kept", learned="runtime-json-never-freed")
def local(c):
    for x in c.src.live + c.src.functions:
        if not x.path.endswith((".m", ".mm", ".c")) or not MAKER.search(x.body) or not c.src.ours(x.path) or not counts_by_hand(c, x.path): continue
        for m in MAKES.finditer(x.body):
            if re.match(r"[\s;{}]*(?:OSStatus|CVReturn|CGLError|int|kern_return_t|IOReturn|BOOL|Boolean|CGError)\b", m[0]): continue  # the object comes by another way
            v = m[1]; rest = x.body[m.end():]; line = x.line + x.body[:m.start(1)].count("\n")
            if v.startswith("s_") or re.search(rf"\bstatic\b[^;]*\b{v}\b", x.body) or re.match(r"\s*(?:return|else|goto)\b", m[0].lstrip(";{} \n")) or "autorelease" in m[2] or re.search(r"\bstatic\b", m[0]) or kept(v, rest): continue
            if re.search(r"NSAutoreleasePool|\[NSThread|NSLock|Runloop", m[2]) and not rest.strip(): continue
            meth = hasattr(x, "cls"); yield lead(title(x) if meth else x.name, f"`{v}` = `{re.sub(chr(10) + '|  +', ' ', m[2])[:70]}`", f"{x.path}:{line}", c.use.method(x.cls, x.name) if meth else c.use.symbol(x.name), detail=v)


@detector("field-never-released", "An object keeps something retained in a field and its dealloc doesn't let go of it", learned="runtime-file-handles-never-closed")
def field(c):
    held, frees, dealloc, where = collections.defaultdict(dict), collections.defaultdict(str), {}, {}
    for m in c.src.live:
        if not counts_by_hand(c, m.path): continue
        for v, how in re.findall(r"(?<![\w>.])(_\w+)\s*=\s*(\[[^;]*\s(?:retain|copy|mutableCopy)\s*\]|\[\[\s*\w+\s+alloc\s*\][^;]*\]|\[\s*\w+\s+new\s*\])\s*;", m.body):
            if "autorelease" not in how: held[m.cls].setdefault(v, (m, how))
        if m.name in ("-dealloc", "-finalize", "-invalidate", "-_invalidate"): frees[m.cls] += m.body; dealloc[m.cls] = m
        frees[m.cls + " all"] += m.body if re.search(r"release\s*\]", m.body) else ""
    for cls, fields in held.items():
        if cls + " all" not in frees or cls not in dealloc and re.search(r"Application$|Workspace$|Server$|Manager$|Center$", cls): continue
        up, chain = c.src.above.get(cls), ""
        for _ in range(6): chain += frees.get(up, ""); up = c.src.above.get(up)
        if any(re.match(r"\+(?:shared|default|system|main|current|standard)", o.name) for o in c.of.get(cls, ())): continue  # one for the whole program
        for v, (m, how) in fields.items():
            if names(v, chain) or "ColorSpace" in v: continue
            if names(v, frees[cls]) or re.search(rf"\[\s*{v}\s+(?:auto)?release\s*\]", frees[cls + " all"]) or re.search(rf"set{v[1:2].upper()}{v[2:]}:\s*nil|self\.{v[1:]}\s*=\s*nil", frees[cls]): continue
            if re.match(r'\+', m.name) or v.startswith('__') or re.search(r"shared|default|singleton", m.name, re.I): continue
            yield lead(f"{cls}.{v}", f"kept in {title(m)} by `{how[:60]}`, " + ("not in its dealloc" if cls in dealloc else "the class has no dealloc"), place(m), c.use.symbol("OBJC_CLASS_$_" + cls))
