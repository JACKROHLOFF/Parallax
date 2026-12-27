#!/usr/bin/env python3
"""hoist.py OUT INCLUDE_FOLDER... -- SOURCE...: rewrites modern Objective-C for the old runtime that GNUstep's libobjc has.

The old runtime wants every instance variable in the class's @interface. Darling's newer code has them in the @implementation or in a class
extension, or leaves them to the compiler (@property without @synthesize), and it writes dictionary[key]. This makes copies in which they stand in the @interface: of
the sources in OUT/src, of the headers that change in OUT/include, both to be looked at first. The line numbers of the sources stay.
Prints the new names of the sources, one a line."""
import functools, os, re, sys

here = os.path.dirname(os.path.realpath(__file__)) + "/"; out = sys.argv[1]; cut = sys.argv.index("--"); folders = [f.rstrip("/") for f in sys.argv[2:cut]]; sources = sys.argv[cut + 1:]

@functools.lru_cache(None)
def blank(text):
    """The text with comments and strings blanked, every character in its place"""
    keep = lambda m: re.sub(r"[^\n]", " ", m.group(0))
    return re.sub(r'//[^\n]*|/\*.*?\*/|@?"(?:\\.|[^"\\\n])*"', keep, text, flags=re.S)

def braces(text, at):
    depth = 0
    for i in range(at, len(text)):
        depth += {"{": 1, "}": -1}.get(text[i], 0)
        if depth == 0:
            return i
    return -1

headers = {}
for folder in folders:
    for root, _, names in os.walk(folder):
        for n in names:
            if n.endswith(".h") and not any(os.path.exists(os.path.join(f, os.path.relpath(os.path.join(root, n), folder))) for f in folders[:folders.index(folder)]):   # the first folder that has it counts
                headers[os.path.join(root, n)] = open(os.path.join(root, n), errors="replace").read()
code = {s: open(s, errors="replace").read() for s in sources if s.endswith(".m") and not s.startswith(here)}   # the stand-ins are written for the old runtime
beside = {}
for s in code:   # private headers beside the sources
    for n in re.findall(r'^\s*#(?:import|include) "([^"/]+\.h)"', code[s], re.M):
        p = os.path.join(os.path.dirname(s), n)
        if os.path.exists(p):
            beside[p] = open(p, errors="replace").read()

PRIMARY = r"@interface\s+%s\b(?:\s*<[^>{}()]*(?:<[^>]*>[^>{}()]*)*>)?\s*:\s*\w+[^\n{]*"
variables = {}   # class: text of its hoisted variables
def take(text):
    """Takes the variables out of implementations and extensions, leaving the newlines"""
    while True:
        b = blank(text)
        m = re.search(r"@implementation\s+(\w+)\s*\{|@interface\s+(\w+)\s*\(\s*\)\s*(?:<[^>]*>\s*)?\{", b)
        if not m:
            return text
        end = braces(b, m.end() - 1)
        variables.setdefault(m.group(1) or m.group(2), []).append(text[m.end():end])
        text = text[:m.end() - 1] + re.sub(r"[^\n]", "", text[m.end() - 1:end + 1]) + text[end + 1:]

changed = {p: take(t) for p, t in {**code, **beside}.items()}
every = list(headers.values()) + list(changed.values())
where = {}   # class: the texts that have its @interface or an extension of it
for t in every:
    for name in set(re.findall(r"@interface\s+(\w+)", blank(t))):
        where.setdefault(name, []).append(t)

def subscripts(text):
    """names[key] of a variable that is declared as a dictionary or an array, which the old runtime has no word for"""
    b = blank(text)
    if "[" not in b or not re.search(r"\bNS(?:Mutable)?(?:Dictionary|Array)\b", b):
        return text
    def kind(name, before):
        last = None   # the declaration that is nearest above
        for last in re.finditer(r"\b([A-Za-z]\w*)(?:<[^;={}()]*>)?\s*\*(?:\s*const\b)?\s*%s\b\s*(\[)?" % name, b[:before]):
            pass
        found = last and not last.group(2) and re.fullmatch(r"NS(?:Mutable)?(Dictionary|Array)", last.group(1))
        return found and found.group(1)
    pieces, at = [], 0
    for m in re.finditer(r"(?<![\w.>*])(\w+)\[", b):
        is_a = m.start() >= at and kind(m.group(1), m.start())
        if not is_a or re.search(r"\*\s*(?:const\s+)?$", b[:m.start()]):
            continue
        depth, end = 0, m.end() - 1
        while end < len(b):
            depth += {"[": 1, "]": -1}.get(b[end], 0)
            if depth == 0:
                break
            end += 1
        inner, keyed = text[m.end():end], is_a == "Dictionary"
        store = re.match(r"\s*=(?!=)([^;]*);", b[end + 1:])
        if store:
            value = text[end + 1 + store.start(1):end + 1 + store.end(1)]
            new, stop = "[%s %s:%s %s:%s];" % (m.group(1), "setObject" if keyed else "replaceObjectAtIndex", value if keyed else inner, "forKey" if keyed else "withObject", inner if keyed else value), end + 1 + store.end()
        else:
            new, stop = "[%s %s:%s]" % (m.group(1), "objectForKey" if keyed else "objectAtIndex", inner), end + 1
        pieces += [text[at:m.start()], new]; at = stop
    return "".join(pieces) + text[at:]

@functools.lru_cache(None)
def ancestors(name):
    """The properties that a class's ancestors declare: a second, writable declaration has no variable of its own"""
    props = set()
    for _ in range(20):
        parent = None
        for t in map(blank, where.get(name, [])):
            m = re.search(PRIMARY % name, t)
            if m:
                parent = re.search(r":\s*(\w+)", re.sub(r"<[^>]*>", lambda g: " " * len(g.group(0)), m.group(0))).group(1)
                break
        if not parent:
            break
        name = parent
        for t in map(blank, where.get(name, [])):
            m = re.search(PRIMARY % name, t)
            if m:
                props |= set(re.findall(r"@property[^;]*?(\w+)\s*(?:API_\w+\([^;]*\)|NS_\w+(?:\([^;]*\))?)?\s*;", t[m.end():t.find("@end", m.end())]))
    return props

def synthesize(text):
    """What the compiler would do for a @property that nobody implements"""
    b = blank(text)
    for m in reversed(list(re.finditer(r"@implementation\s+(\w+)(?!\s*\()[^\n]*", b))):
        name, end = m.group(1), b.find("@end", m.end()); body = b[m.end():end]; lines = ""
        done = set(re.findall(r"\w+", " ".join(re.findall(r"@(?:synthesize|dynamic)([^;]*);", body)))) | ancestors(name)
        for t in map(blank, where.get(name, [])):
            for i in re.finditer(PRIMARY % name + r"|@interface\s+%s\s*\(\s*\)" % name, t):
                for attributes, kind, prop in re.findall(r"@property\s*(\([^)]*\))?\s*([^;]*?[\s*])(\w+)\s*(?:API_\w+\([^;]*\)|NS_\w+(?:\([^;]*\))?)?\s*;", t[i.end():t.find("@end", i.end())]):
                    getter = re.search(r"getter\s*=\s*(\w+)", attributes); getter = getter.group(1) if getter else prop
                    if prop in done or "class" in re.findall(r"\w+", attributes):
                        continue
                    has = re.search(r"^\s*-\s*\([^)]*\)\s*%s\s*(?:\{|$)" % getter, body, re.M)
                    setter = re.search(r"^\s*-\s*\(\s*void\s*\)\s*set%s\s*:" % (prop[0].upper() + prop[1:]), body, re.M)
                    if has and (setter or "readonly" in attributes):
                        continue
                    done.add(prop)
                    lines += " @synthesize %s = _%s;" % (prop, prop)
                    if not re.search(r"\b_%s\b" % prop, " ".join(variables.get(name, []))) and not re.search(PRIMARY % name + r"\s*\{[^}]*\b_%s\b" % prop, t):
                        variables.setdefault(name, []).append("\n    %s%s_%s;\n" % ("__weak " if re.search(r"\bweak\b", attributes) else "", re.sub(r"\b(nullable|nonnull|null_\w+)\b", "", kind), prop))
        text = text[:m.end()] + lines + text[m.end():]
    return text

for s in code:
    changed[s] = subscripts(synthesize(changed[s]))
for name, texts in variables.items():   # into the @interface, wherever that is
    for place in (changed, headers):
        for p, t in place.items():
            b = blank(t); m = name in b and re.search(PRIMARY % name, b)
            if not m:
                continue
            if p.startswith(here):
                place = None
                break
            inside = " @protected " + " ".join(texts)
            at = re.match(r"\s*\{", b[m.end():])
            place[p] = t[:m.end() + at.end()] + inside + t[m.end() + at.end():] if at else t[:m.end()] + " {" + inside + "}" + t[m.end():]
            place = None
            break
        if place is None:
            break

def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if not os.path.exists(path) or open(path, errors="replace").read() != text:
        open(path, "w").write(text)

for folder in folders:
    for p, t in headers.items():
        if p.startswith(folder + "/") and t != open(p, errors="replace").read():
            write(os.path.join(out, "include", os.path.relpath(p, folder)), t)
for p in beside:
    write(os.path.join(out, "src", os.path.basename(p)), changed[p])
for s in sources:
    if s in code:
        p = os.path.join(out, "src", os.path.basename(s)); write(p, '#line 1 "%s"\n' % s + changed[s]); print(p)
    else:
        print(s)
