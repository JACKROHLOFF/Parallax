#!/usr/bin/env python3
"""unwritten.py NEEDS [MODULE...]: what the factory only wrote as a shell, and which applications ask for it: the list of what to write next. About 4 s for all modules.

A function that the factory has written has a name and a type like macOS's. Its body may do the work, or say so and give a neutral answer (HOLLOW), or throw (THROWS), or, where there is no neutral answer, end the program
(ENDS). And it may hand the work on to a better function of the same name, which isn't there, so that it calls itself for ever (ENDLESS): that is seen in the compiled code. Each name that a surveyed application asks for (scratch/needs) is found in the written source and counted. loud.py finds functions that end the program without a condition; those here do it only for the types that have
no neutral answer, which no disassembly shows: `List(…, editActions: .move)` ended MediaMate, and nothing had said so before.

MOST=40: how many lines; ONLY=ENDLESS|ENDS|HOLLOW|THROWS; APPS=1: all the applications."""
import collections, json, os, pathlib, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

LAB = pathlib.Path(os.environ.get("LAB", "/srv/lab"))
DEMANGLE = LAB / "swift-compiler/usr/bin/swift-demangle"
KNOWN = {"Bool", "String", "Substring", "Int", "UInt", "Double", "Float", "CGFloat", "Void", "()", "Any", "Data", "Date", "URL", "UUID", "Locale", "Never?", "Character", "TimeInterval", "Int8", "Int16", "Int32", "Int64", "UInt8", "UInt16",
         "UInt32", "UInt64", "CGPoint", "CGSize", "CGRect", "CGAffineTransform", "IndexPath", "IndexSet", "AttributedString", "Set", "Array", "Dictionary", "Name", "Duration", "Error", "Any.Type"}


def closing(text, at):
    """Where the bracket that opens at `at` closes; strings don't contain brackets here"""
    deep = 0
    for i in range(at, len(text)):
        if text[i] in "([{": deep += 1
        elif text[i] in ")]}":
            deep -= 1
            if not deep: return i
    return len(text)


def split(text):
    """The parts between commas that aren't inside brackets"""
    out, deep, last = [], 0, 0
    for i, c in enumerate(text):
        if c in "([{<": deep += 1
        elif c in ")]}" or c == ">" and text[i - 1:i] != "-": deep -= 1
        elif c == "," and not deep: out.append(text[last:i]); last = i + 1
    return [x.strip() for x in [*out, text[last:]] if x.strip()]


def after_generics(text, at):
    """Past `<…>`, if there is one"""
    if text[at:at + 1] != "<": return at
    deep = 0
    for i in range(at, len(text)):
        if text[i] == "<": deep += 1
        elif text[i] == ">" and text[i - 1] != "-":
            deep -= 1
            if not deep: return i + 1
    return len(text)


def verdict(line, made):
    """What the body of a written function does"""
    body = line[line.find("{"):] if "{" in line else ""
    if "_missing(" in body: return "ENDS"
    if "throw _error(" in body: return "THROWS"
    if not ("_unfinished(" in body or re.search(r"\bself = _neutral\(", body)): return ""
    if "return _neutral(" not in body and "self = _neutral(" not in body: return "HOLLOW"
    if "self = _neutral(" in body: return "HOLLOW" if "itself" in made else "ENDS"
    sort = re.search(r"(?:->|: )\s*((?:\((?:[^()]|\([^()]*\))*\)|\[[^{]*\]|[^{(]*?)[?]?)\s*(?:where [^{]*)?\{", line)
    kind = (sort[1] if sort else "").strip()
    name = re.sub(r"<.*", "", kind).split(".")[-1].strip()
    if kind.endswith(("?", "]")) or name in KNOWN or name in made: return "HOLLOW"
    return "ENDS?" if name else "HOLLOW"


def written(module):
    """(type, member, labels) -> verdicts of the lines that declare it"""
    file = LAB / "factory" / module / f"{module}Written.swift"
    if not file.exists(): return {}
    text = file.read_text()
    made = {x.split(".")[-1] for x in re.findall(r"^extension ([\w.]+): _Makeable", text, re.M)}
    found, inside, deep = collections.defaultdict(set), [], 0
    for line in text.split("\n"):
        bare = re.sub(r"`", "", line).strip()
        kind = re.match(r"(?:@\S+(?:\([^)]*\))?\s+)*(?:(?:public|final|open|indirect|nonisolated|package)\s+)*(?:struct|class|enum|actor|protocol|extension)\s+([\w.]+)", bare)
        said = re.search(r"\b(init|subscript|func\s+(\S+?)|(?:var|let)\s+(\w+))(?=[?!]?[<(:\s])", bare.split("{")[0]) if not kind else None
        if said and inside:
            member = said[2] or said[3] or said[1]
            if said[3]: labels = None
            else:
                at = after_generics(bare, said.end()) if bare[said.end():said.end() + 1] == "<" else said.end()
                at = bare.find("(", at - 1)
                labels = tuple(re.sub(r"^(?:@\S+(?:\([^)]*\))?\s+|isolated\s+)*", "", p).split(":")[0].split()[0] for p in split(bare[at + 1:closing(bare, at)])) if at >= 0 else ()
                if member == "subscript": labels = tuple(l if len(p.split(":")[0].split()) > 1 else "_" for l, p in zip(labels, split(bare[at + 1:closing(bare, at)])))
            if labels and not re.match(r"[\w$]", member): labels = ("_",) * len(labels)  # an operator's name says nothing about its parameters' names
            of = inside[-1][0].split(".")[-1]
            found[(of, member, labels)].add(verdict(bare, made | ({"itself"} if of in made else set())))
        opens = line.count("{") - line.count("}")
        if kind and opens > 0: inside.append((kind[1], deep))
        deep += opens
        while inside and deep <= inside[-1][1]: inside.pop()
    return found


def key(said, module):
    """The same three from a demangled name"""
    said = re.sub(r"^(?:static |dispatch thunk of |(?:property|method) descriptor for |default argument \d+ of |async function pointer to )+", "", said)
    said = re.sub(r"^\(extension in \w+\):", "", said)
    m = re.match(r"((?:[\w$]+(?:<[^>]*>)?\.)*)([\w$]+|[-+*/%=<>!&|^~?]+(?: (?:infix|prefix|postfix))?)", said)
    if not m: return None
    path = re.sub(r"<[^>]*>", "", m[1]).rstrip(".").split(".")
    member, rest = m[2], said[m.end():]
    if not path or not path[-1]: return None
    if member == "subscript": rest = rest.removeprefix(".getter : ").removeprefix(".setter : ")
    elif re.match(r"\.(getter|setter|modify|read)\b", rest): return (path[-1], member, None)
    at = after_generics(rest, 0)
    if rest[at:at + 1] != "(": return None
    member = {"__allocating_init": "init"}.get(member, member)
    return (path[-1], member.split(" ")[0], tuple((m[1] if (m := re.match(r"(\w+): ", p)) else "_") for p in split(rest[at + 1:closing(rest, at)])))


def defines(module):
    files = [str(f) for f in (LAB / "factory" / module).glob(f"{module}Written.x86_64.o")]
    return set(subprocess.run([str(DEMANGLE.with_name("llvm-nm")), "--defined-only", "-gjU", *files], capture_output=True, text=True, errors="replace").stdout.split()) if files else set()


def endless(module):
    """Functions that call themselves before anything has been decided"""
    found, name, done = set(), None, True
    for file in (LAB / "factory" / module).glob(f"{module}Written.x86_64.o"):
        for line in subprocess.run([str(DEMANGLE.with_name("llvm-objdump")), "-dr", "--no-show-raw-insn", str(file)], capture_output=True, text=True, errors="replace").stdout.split("\n"):
            if m := re.match(r"[0-9a-f]+ <(.+)>:$", line): name, done = m[1], False
            elif done: continue
            elif "X86_64_RELOC_BRANCH" in line and line.split()[-1] == name or (m := re.search(r"(?:call|jmp)q?\s+0x[0-9a-f]+ <(.+)>$", line.strip())) and m[1] == name: found.add(name); done = True
            elif re.search(r"\bj(?!mp)[a-z]+\b", line) or "\tret" in line: done = True
    return found


def main(needs, *modules):
    all_modules = modules or sorted(p.parent.name for p in (LAB / "factory").glob("*/*Written.swift"))
    asked = collections.defaultdict(set)  # name -> apps
    for file in pathlib.Path(needs).glob("*.json"):
        d = json.loads(file.read_text())
        for kind in ("hard", "weak"):
            for names in d.get(kind, {}).values():
                for n in names:
                    if n.startswith("_$s"): asked[n].add(file.stem)
    names = sorted(asked)
    said = subprocess.run([str(DEMANGLE), "--compact"], input="\n".join(n[1:] for n in names), capture_output=True, text=True).stdout.split("\n")
    rows, sums = [], collections.Counter()
    tables = {m: written(m) for m in all_modules}
    # Many a name is Darling's own work and looks like a written one (String.init): only what the compiled written source defines counts
    with ThreadPoolExecutor(4) as pool: defined, circles = dict(zip(tables, pool.map(defines, tables))), dict(zip(tables, pool.map(endless, tables)))
    users = collections.defaultdict(lambda: (set(), set()))
    unseen = collections.defaultdict(set)  # what the factory wrote and this can't find in its source: its own blind spots
    for name, text in zip(names, said):
        mine = [m for m in tables if name in defined[m]]
        if mine and not re.search(r"descriptor for|metadata|witness|metaclass|value buffer|keypath|variable initialization|enum case|\.(?:getter|setter|modify|read)\b|deinit|default argument|\bunsafe\w*Addressor|type of|lazy|associated", text) and not any((k := key(text, m)) and k in tables[m] for m in mine):
            unseen[text] = asked[name]
        for m in tables:
            if name in circles[m]: rows.append(("ENDLESS", len(asked[name]), text, sorted(asked[name]))); sums["ENDLESS"] += 1
        for m in {w for w in re.findall(r"\b(\w+)\.", text) + re.findall(r"extension in (\w+)", text)} & tables.keys():
            k = key(text, m)
            if k and name in defined[m] and (v := tables[m].get(k)):
                v = v - {""} if len(v - {""}) == len(v) else set()  # one of them does the work: which one it is, is not known
                if v: users[(m, k)][0].update(asked[name]); users[(m, k)][1].update(v)
    for (m, (of, member, labels)), (apps, v) in users.items():
        what = max(v, key=["HOLLOW", "THROWS", "ENDS?", "ENDS"].index)
        rows.append((what, len(apps), f"{m}.{of}.{member}" + ("" if labels is None else "(" + "".join(l + ":" for l in labels) + ")"), sorted(apps))); sums[what] += 1
    if os.environ.get("UNSEEN"):
        for text, apps in sorted(unseen.items(), key=lambda x: -len(x[1]))[:int(os.environ.get("MOST") or 40)]: print(f"UNSEEN {len(apps):4} {text[:200]}")
    if unseen: print(f"{len(unseen)} functions that the factory wrote and applications ask for couldn't be found in its source, so nothing is said about them (UNSEEN=1 lists them)")
    order = {"ENDLESS": -1, "ENDS": 0, "ENDS?": 1, "THROWS": 2, "HOLLOW": 3}
    rows.sort(key=lambda r: (order[r[0]], -r[1], r[2])); only, most = os.environ.get("ONLY"), int(os.environ.get("MOST") or 40)
    shown = collections.Counter()
    for what, n, name, apps in rows:
        if only and not what.startswith(only): continue
        shown[what] += 1
        if shown[what] <= most: print(f"{what:7} {n:4} {name[:110]:110} {' '.join(apps if os.environ.get('APPS') else apps[:5])}")
    print(", ".join(f"{sums[w]} {w}" for w in order) + f": functions that surveyed applications ask for and the factory only wrote as shells, in {len(tables)} modules; {len({a for r in rows for a in r[3]})} applications ask for one")


if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(__doc__)
    main(*sys.argv[1:])
