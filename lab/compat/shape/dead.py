#!/usr/bin/env python3
"""dead.py ROOT NEEDS...: which whole subsystems does Darling only have in name? One row per subsystem (a class, or the C functions with the same beginning, as CVDisplayLink...), with the apps that need it and how much
of what they need is dead, the most wanted first: hollow.py, inert.py and the stubs each show single names; a subsystem that is dead shows only when they are put together.

ROOT is a tree of libraries (libexec/darling of a build), or several with commas between them: what is in a later one (the lab's parts) counts before what is in an earlier one; NEEDS folders of farm.py's needs/*.json (names an app links to, messages it sends).
Dead is a C function that is missing, that only says "STUB: ... called", or whose machine code does nothing but return; a method that hollow.py or inert.py lists and that no class of that kind does (HOLLOW=, INERT= their tables; the newest worklists beside
this folder if not given). A method counts for an app only if the app sends the message and links to the class, or gets objects of it another way (then the row says ~).
TOP=n rows (60)      TSV=file everything      SHOW=subsystem its names, each with the apps"""
import collections, concurrent.futures, json, lzma, os, re, struct, sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from hollow import CPU, EMPTY  # noqa: E402
from shape import libraries  # noqa: E402


def exported(path):
    """{C function: "" or what is wrong with it}, the names that are no functions, and {selector: classes that do something in it}, of one library"""
    d = path.read_bytes()
    at = 0
    if d[:4] == b"\xca\xfe\xba\xbe":
        at = next((o for i in range(struct.unpack_from(">I", d, 4)[0]) for c, _, o, _, _ in [struct.unpack_from(">5I", d, 8 + 20 * i)] if c == CPU), None)
    if at is None or len(d) < at + 32 or struct.unpack_from("<I", d, at)[0] != 0xFEEDFACF or struct.unpack_from("<I", d, at + 4)[0] != CPU:
        return {}, set(), {}
    q, segments, table, texts = at + 32, [], None, set()
    count = 0
    for _ in range(struct.unpack_from("<I", d, at + 16)[0]):
        c, size = struct.unpack_from("<2I", d, q)
        if c == 0x19:
            segments.append(struct.unpack_from("<4Q", d, q + 24))
            for i in range(struct.unpack_from("<I", d, q + 64)[0]):
                count += 1
                if struct.unpack_from("<I", d, q + 72 + 80 * i + 64)[0] & 0x80000000:  # only instructions
                    texts.add(count)
        elif c == 2:
            table = struct.unpack_from("<4I", d, q + 8)
        q += size
    if not table:
        return {}, set(), {}
    found, places, rest, methods = [], set(), set(), []
    for name, sort, section, _, value in struct.iter_unpack("<IBBHQ", d[at + table[0]:at + table[0] + 16 * table[1]]):
        if sort & 0xE0:
            continue
        if sort & 0x0E == 0x0E:
            places.add(value)
            start = at + table[2] + name
            if d[start:start + 2] in (b"-[", b"+[") and (m := re.match(rb"[-+]\[(\w+)(?:\([^)]*\))? ([^\]]+)\]$", d[start:d.index(b"\0", start)])):
                methods.append((value, m[1].decode(), m[2].decode()))
        if sort & 1 and (sort & 0x0E):
            start = at + table[2] + name
            text = d[start:d.index(b"\0", start)].decode("utf-8", "replace")
            if sort & 0x0E == 0x0E and section in texts:
                found.append((value, text))
            elif sort & 0x0E in (0x0E, 0x0A, 0x02):
                rest.add(text)
    places = sorted(places)
    after = dict(zip(places, places[1:]))
    stubs = {s.decode() for s in re.findall(rb"STUB: (\w+) called", d)}

    def nothing(value):
        s = next((s for s in segments if s[0] <= value < s[0] + s[3]), None)
        if s is None:
            return False
        a = at + s[2] + value - s[0]
        body = d[a:a + min(after.get(value, value + 64) - value, 64)]
        return any(r.match(body) for r in EMPTY)

    out = {name: "stub" if name[1:] in stubs else "hollow" if nothing(value) else "" for value, name in found}
    does = collections.defaultdict(set)
    for value, cls, selector in methods:
        if not nothing(value):
            does[selector].add(cls)
    return out, rest, dict(does)


def listed(name):
    if name in os.environ:
        text = Path(os.environ[name]).read_text()
    else:
        worklist = max(Path(__file__).resolve().parent.parent.glob(f"worklists-*/{name.lower()}.tsv.xz"))
        text = lzma.open(worklist, "rt").read()
    found = collections.defaultdict(set)
    for line in text.split("\n"):
        if m := re.search(r"[-+]\[(\w+) ([^\]]+)\]", line):
            found[m[1]].add(m[2])
    return found


def group(name):
    """CVDisplayLinkStart -> CVDisplayLink, CGPDFContextCreate -> CGPDFContext, _AXSLargeText -> AXS"""
    words = re.findall(r"[A-Z]+(?![a-z])|[A-Z][a-z0-9]*|[a-z0-9]+", name.lstrip("_"))
    if not words:
        return name
    head = words[0] if len(words[0]) > 1 else "".join(words[:2])
    more = words[1:3] if re.match(r"[A-Z]", words[0]) else words[1:2]
    verbs = {"Create", "Get", "Set", "Copy", "Add", "Remove", "Is", "Make", "Release", "Retain", "Register", "New", "Open", "Close", "Start", "Stop", "Has", "Find", "Read", "Write", "Dispose", "Begin", "End", "Show", "Enable", "Disable", "With", "From", "For", "To"}
    for w in more:
        if w in verbs:
            break
        head += w
    return head


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    roots, folders = [Path(a).resolve() for a in sys.argv[1].split(",")], [Path(a) for a in sys.argv[2:]]
    apps = {}
    for folder in folders:
        for f in folder.glob("*.json"):
            apps[f.stem] = json.loads(f.read_text())
    wanted, sends, classes = collections.defaultdict(set), collections.defaultdict(set), collections.defaultdict(set)
    where = {}
    for app, need in apps.items():
        own = set(need.get("own", []))
        for part in ("hard", "weak"):
            for library, names in need.get(part, {}).items():
                if not library.startswith(("/System/", "/usr/lib/")):
                    continue
                for n in names:
                    if m := re.match(r"_?OBJC_(?:META)?CLASS_\$_(\w+)", n):
                        classes[m[1]].add(app)
                    elif not n.lstrip("_").startswith(("$s", "$S", "Z", "OBJC_", "swift_", "swiftEmpty")):
                        wanted[n].add(app)
                        where[n] = library
        for s in need.get("sent", []):
            if s not in own:
                sends[s].add(app)

    have, other, does = {}, set(), collections.defaultdict(set)
    with concurrent.futures.ProcessPoolExecutor(4) as pool:
        for functions, rest, methods in pool.map(exported, libraries(roots[0], roots[1:]).values(), chunksize=8):
            for n, empty in functions.items():
                have[n] = "" if have.get(n) == "" else empty
            other |= rest
            for selector, names in methods.items():
                does[selector] |= names
    for n in list(have) + list(other):  # names without the underscore, as some lists have them
        if n.startswith("_"):
            have.setdefault(n[1:], have.get(n, ""))

    rows = collections.defaultdict(lambda: {"used": set(), "dead": {}, "apps": set(), "all": set(), "kind": collections.Counter()})
    for n, users in wanted.items():
        key = group(n) + "…"
        plain = n[1:] if n.startswith("_") else n
        state = "missing" if n not in have and "_" + n not in have and n not in other and "_" + n not in other else have.get("_" + n) or have.get(n) or ""
        row = rows[key]
        row["used"].add(plain)
        row["all"] |= users
        if state:
            row["dead"][f"{plain} ({state})"] = users
            row["apps"] |= users
            row["kind"][state] += 1
    for state, table in (("hollow", listed("HOLLOW")), ("inert", listed("INERT"))):
        for cls, selectors in table.items():
            stem = re.sub(r"^(?:NS|CA|CI|AV|WK|MTL|UI)", "", cls)
            for s in selectors:
                if state == "hollow" and any(stem in c and c != cls for c in does.get(s, ())):
                    continue  # a kind of it does it
                users = sends.get(s, set()) & classes[cls] if classes.get(cls) else set()
                if users:
                    row = rows[cls]
                    row["dead"][f"{s} ({state})"] = users
                    row["apps"] |= users
                    row["all"] |= classes[cls]
                    row["used"].add(s)
                    row["kind"][state] += 1
    if show := os.environ.get("SHOW"):
        for key, row in rows.items():
            if key.rstrip("…") == show.rstrip("…"):
                print(f"{key}: {len(row['all'])} apps use it, {len(row['apps'])} something dead in it; dead {len(row['dead'])} of {len(row['used'])} names")
                for n, users in sorted(row["dead"].items(), key=lambda i: -len(i[1])):
                    print(f"{len(users):4}  {n}  {' '.join(sorted(users)[:8])}")
        return
    ranked = sorted((r for r in rows.items() if r[1]["dead"]), key=lambda r: (-len(r[1]["apps"]) * len(r[1]["dead"]) / max(len(r[1]["used"]), 1), r[0]))
    line = lambda k, r: f"{len(r['apps'])}\t{len(r['dead'])}\t{len(r['used'])}\t{k}\t{' '.join(f'{a}:{b}' for a, b in r['kind'].most_common())}\t{', '.join(n for n, _ in sorted(r['dead'].items(), key=lambda i: -len(i[1])))}"
    if os.environ.get("TSV"):
        Path(os.environ["TSV"]).write_text("apps\tdead\tused\tsubsystem\tkinds\tnames\n" + "\n".join(line(k, r) for k, r in ranked) + "\n")
    print(f"{len(apps)} apps; {len(wanted)} C names wanted, {sum(v == "stub" for n, v in have.items() if n.startswith("_"))} stubs in the libraries; {len(ranked)} subsystems with something dead\napps dead used  subsystem")
    for k, r in ranked[:int(os.environ.get("TOP", 60))]:
        print(line(k, r)[:210])


if __name__ == "__main__":
    main()
