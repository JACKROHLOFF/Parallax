#!/usr/bin/env python3
"""frozen.py NEEDS [MODULE...]: which Swift types travel by value, according to the applications, and what Darling declares.

A struct or enumeration of a library is either @frozen, and then an application carries it in registers, or its size is the library's own business, and then it goes by address. Whoever takes one for the other reads garbage or
ends: `NSCursor.columnResize(directions: [.left, .right])` ended TablePro. No declaration and no name says which it is. But an application that handles a type of unknown size must ask the library how large it is, by the name of
the type's metadata accessor. So:
  an application hands a T over to a function and never asks for T's metadata: T is frozen on macOS (a result alone proves nothing: it can be passed on unseen)
  all of several applications that do so ask for T's metadata: T isn't frozen (likely: a frozen type is asked for too where it fills a generic parameter)
Darling's side comes from its modules, as the compiler describes them (swift-api-digester). Kept in LAB/scratch/abi/MODULE.json until the module changes.

Prints the types where the two disagree, the proven ones first. FEW=1: also those that only one application speaks about. LIST=1: the evidence for all types."""
import collections, json, os, pathlib, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

HERE = pathlib.Path(__file__).resolve().parent; LAB = pathlib.Path(os.environ.get("LAB", "/srv/lab"))
TOOLS = (LAB / "swift-compiler/usr/bin").resolve(); KEPT = LAB / "scratch/abi"
sys.path.insert(0, str(HERE.parents[1] / "factory/swift")); sys.path.insert(0, str(HERE.parent / "demand"))
from unwritten import after_generics, closing, split  # noqa: E402


def demangled(names):
    names = list(names)
    return dict(zip(names, subprocess.run([str(TOOLS / "swift-demangle"), "--compact"], input="\n".join(n[1:] for n in names), capture_output=True, text=True).stdout.split("\n")))


def plain(text):
    """A parameter's type without what is said about how it is handed over"""
    text = re.sub(r"^[\w$]+: ", "", text.strip()) if re.match(r"^[\w$]+: ", text.strip()) else text.strip()
    while m := re.match(r"(?:__owned|__shared|sending|isolated|@\w+(?:\([^)]*\))?) ", text): text = text[m.end():]
    return text


def arrow(said):
    """Where the function's own ` -> ` is: the first outside of all brackets"""
    deep = 0
    for i, c in enumerate(said):
        if c in "([{<": deep += 1
        elif c in ")]}" or c == ">" and said[i - 1] != "-": deep -= 1
        elif c == "-" and not deep and said[i:i + 3] == "-> ": return i
    return -1


def by_value(said):
    """The types that a caller of this function hands over as they are, not inside another type; and those that it gets"""
    said = re.sub(r"^static ", "", said)
    # a protocol's own functions and defaults are only passed on by an application's conformance, whatever goes through them
    if re.match(r"(?:dispatch thunk|async function pointer|type metadata|nominal type|protocol|default arg|property desc|method desc|enum case|associated|base conf|witness|metaclass|class metadata|value|opaque|reflection|key path|partial|closure|lazy|variable init)", said): return set(), set()
    if m := re.search(r"\.(getter|setter|modify|read) : (.+)$", said):
        both = {plain(m[2])} if "->" not in m[2] else set()
        return (both, set()) if m[1] == "setter" else (set(), both) if m[1] == "getter" else (set(), set())
    end = arrow(said)
    if end < 0: return set(), set()
    head = re.sub(r"(?: async)?(?: throws(?:\([^)]*\))?)? *$", "", said[:end]); deep = 0
    for at in range(len(head) - 1, -1, -1):  # the parameters are the last brackets before it
        if head[at] == ")": deep += 1
        elif head[at] == "(":
            deep -= 1
            if not deep: break
    else: return set(), set()
    good = lambda all: {t for t in all if t and "->" not in t and not t.startswith(("inout ", "Swift.")) and not t.endswith(("?", "]", "..."))}
    return good({plain(p) for p in split(head[at + 1:-1])}), good({plain(said[end + 3:])})


def evidence(needs, protocols=frozenset()):
    """type -> (applications that hand one over without asking for its size, applications that ask)"""
    apps = {}
    for file in pathlib.Path(needs).glob("*.json"):
        d = json.loads(file.read_text()); apps[file.stem] = {n for kind in ("hard", "weak") for names in d.get(kind, {}).values() for n in names if n.startswith("_$s")}
    said = demangled(set().union(*apps.values())); of = lambda t: (m := re.match(r"(?:static )?\(extension in \w+\):([\w.]+)\.\w+", t)) and m[1] in protocols
    handles = {n: (set(), set()) if of(t) else by_value(t) for n, t in said.items()}
    asks = {n: m[1] for n, t in said.items() if (m := re.match(r"(?:type metadata accessor|nominal type descriptor) for (.+)$", t))}  # generic types, and all types inside others, are asked for by their descriptor
    without, with_it, example = collections.defaultdict(set), collections.defaultdict(set), {}
    for app, names in apps.items():
        asked = {asks[n] for n in names if n in asks}; asked |= {re.sub(r"<.*>$", "", t) for t in asked}
        for n in names:
            for t in handles[n][0]:
                known = t in asked or re.sub(r"<.*>$", "", t) in asked
                (with_it if known else without)[t].add(app)
                if not known: example[t] = said[n]
    return without, with_it, example


def words():
    """What the compiler has to know to read any of Darling's modules: the build's own flags for one that uses SwiftUI"""
    import build as b
    given, out = b.compile_words("TipKit")[0], []
    for a, c in zip(given, given[1:] + [""]):
        if a in ("-I", "-F", "-Fsystem", "-sdk", "-target", "-resource-dir", "-module-cache-path", "-Xcc", "-swift-version"): out += [a, c]
        elif re.match(r"-[IF]\S", a) and (not out or out[-1] != a): out.append(a)
    for f in b.folders(): out += list(f)
    for w in b.every_map(): out += ["-Xcc", w]
    more = re.findall(r"(-fmodule-map-file=\S+|-I\s*\S*OpenSwiftUI\S*)", (b.BUILD / "src/external/swift/openswiftui-test-flags.rsp").read_text())  # SwiftUI's own C parts
    for w in more: out += ["-Xcc", w] if "-Xcc" not in w else [w]
    maps = [x for w in b.maps() for x in (["-Xcc", "-ivfsoverlay", "-Xcc"] if w == "-vfsoverlay" else [w])]
    return ["-I", str(b.OURS), *["-iframework" if w == "-Fsystem" else w for w in out], "-I", str(b.MODULES), *maps], [b.OURS, b.MODULES]


def described(module, flags, places):
    """type -> whether Darling declares it frozen, from the module as the compiler reads it; None for a protocol"""
    file = next((f for p in places if (f := p / f"{module}.swiftmodule").exists()), None)
    if not file: return {}
    KEPT.mkdir(parents=True, exist_ok=True); to = KEPT / f"{module}.json"; stamp = KEPT / f"{module}.stamp"; now = f"{file} {file.stat().st_mtime}"
    if (own := LAB / "factory" / module / f"{module}.abi.json").exists() and file.parts[-3] == "modules": to = own  # the factory has the compiler write it
    elif not (stamp.exists() and stamp.read_text() == now and to.exists() and to.stat().st_size):
        tool = KEPT / "swift-api-digester"  # the compiler does another job under this name
        if not tool.exists(): tool.symlink_to((TOOLS / "swift-frontend").resolve())
        got = subprocess.run([str(tool), "-dump-sdk", "-abi", "-avoid-location", "-module", module, "-o", str(to), *flags], capture_output=True, text=True, timeout=300, cwd=LAB / "devbuild")
        if "Failed to load" in got.stderr or not to.exists() or not to.stat().st_size:
            print(f"{module}: the compiler can't read it: {next((l for l in got.stderr.split(chr(10)) if 'error:' in l), '')[:200]}", file=sys.stderr); return {}
        stamp.write_text(now)
    found = {}
    def walk(node):
        if node.get("kind") == "TypeDecl" and node.get("declKind") in ("Struct", "Enum") and node.get("usr", "").startswith("s:"): found["_$s" + node["usr"][2:] + "Ma"] = "Frozen" in node.get("declAttributes", [])
        for c in node.get("children", []): walk(c)
        if node.get("kind") == "TypeDecl" and node.get("declKind") == "Protocol": found["_$s" + node["usr"][2:-1] + "V" + "Ma"] = None  # read as a structure, only for its name
    walk(json.loads(to.read_text())["ABIRoot"])
    names = demangled(found); return {names[n].split("type metadata accessor for ", 1)[-1]: f for n, f in found.items()}


def main(needs, *modules):
    without, with_it, example = evidence(needs); few = bool(os.environ.get("FEW")); base = lambda t: re.sub(r"<.*>$", "", t)
    flags, places = words()
    if not modules:
        spoken = {m for t in without.keys() | with_it.keys() for m in re.findall(r"^(\w+)\.|extension in (\w+)", t) for m in m if m}
        modules = sorted(m for m in spoken if any((p / f"{m}.swiftmodule").exists() for p in places) and m not in ("Swift", "__C"))
    with ThreadPoolExecutor(int(os.environ.get("JOBS") or 3)) as pool: declared = {t: f for d in pool.map(lambda m: described(m, flags, places), modules) for t, f in d.items()}
    without, with_it, example = evidence(needs, {t for t, f in declared.items() if f is None})
    proven, likely, right = [], [], 0
    for t, frozen in declared.items():
        if frozen is None: continue
        no, yes = set().union(*(without[x] for x in without if base(x) == t)) if t in {base(x) for x in without} else set(), set().union(*(with_it[x] for x in with_it if base(x) == t)) if t in {base(x) for x in with_it} else set()
        if no and not frozen and len(no) * 5 >= len(yes): proven.append((len(no), t, example.get(t) or next((example[x] for x in example if base(x) == t), ""), sorted(no)))
        elif frozen and not no and len(yes) >= (1 if few else 4): likely.append((len(yes), t, "", sorted(yes)))
        elif no or yes: right += 1
    for title, rows in (("FROZEN on macOS, not here: whoever calls it passes a value where an address is expected", proven), ("frozen here, and every application asks for its size: perhaps not frozen on macOS", likely)):
        rows.sort(key=lambda r: (-r[0], r[1])); print(f"{len(rows)} {title}")
        for n, t, e, apps in rows: print(f"  {n:4} {t}   {e[:150]}   {' '.join(apps[:4])}")
    print(f"{right} types agree with what the applications show, {len(declared)} types in {len(modules)} modules read")


if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(__doc__)
    if os.environ.get("LIST"):
        without, with_it, example = evidence(sys.argv[1])
        for t in sorted(without.keys() | with_it.keys(), key=lambda t: -len(without[t])): print(f"{len(without[t]):4} {len(with_it[t]):4} {t[:90]:90} {example.get(t, '')[:110]}")
    else: main(*sys.argv[1:])
