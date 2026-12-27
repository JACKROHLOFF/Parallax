#!/usr/bin/env python3
"""nibkeys.py: what applications' interface files (nibs, storyboards) say and Darling doesn't read.
An interface file is an archive: for each object, keys and values. A key that no -initWithCoder: asks for is a setting that is lost without a word.

nibkeys.py collect OUT FOLDER...   the classes, keys and values of all nibs below the folders, as JSON: {class: {"above": [...], "keys": {key: {value: times}}}}
nibkeys.py report SOURCE JSON...   the keys that Darling's source (its src/external folder) never reads for that class or one above it, those of the most applications first.
                                   nibkeys-fine.tsv has those that were looked into and are no loss, each with the reason; ~: another class asks for a key of that name

nibkeys.py parents SOURCE JSON...  the system classes whose family tree is another one here: a nib names every class above each object, and an object that is no cell or no view
                                   where one is asked for ends the loading of the whole window. "missing": Darling has no such class at all

Both kinds of nib are read: keyed archives (property lists) and "NIBArchive", whose layout is publicly described (nibsqueeze's NibArchive.md) and which Darling's UINibDecoder reads."""
import collections, json, os, plistlib, re, struct, sys
from pathlib import Path


LONG = 40  # characters kept of a text


def short(v):
    return str(v) if isinstance(v, (bool, int, float)) else "" if v is None else (v[:LONG] if isinstance(v, str) else f"<{type(v).__name__}>")


def keyed(data, out):
    top = plistlib.loads(data)
    objects = top.get("$objects", [])
    for o in objects:
        if not isinstance(o, dict) or "$class" not in o:
            continue
        kind = objects[o["$class"].data]
        chain = kind.get("$classes", ["?"])
        if any(k in o for k in ("NS.objects", "NS.keys", "NS.string", "NS.bytes")):
            continue
        here = {}
        for k, v in o.items():
            if k == "$class":
                continue
            if isinstance(v, plistlib.UID):
                v = objects[v.data] if v.data else None
                if isinstance(v, dict):
                    v = "<" + (objects[v["$class"].data].get("$classname", "?") if "$class" in v else "dict") + ">"
            if isinstance(v, bytes):
                nested(v, out)
            here[k] = short(v)
        out.append((chain, here))
        for v in o.values():
            if isinstance(v, plistlib.UID) and isinstance(objects[v.data], bytes):
                nested(objects[v.data], out)


def compact(data, out):
    def number(at):
        value = shift = 0
        while True:
            b = data[at]
            at += 1
            value |= (b & 0x7f) << shift
            shift += 7
            if b & 0x80:
                return value, at

    _, _, no, ao, nk, ak, nv, av, nc, ac = struct.unpack_from("<10I", data, 10)
    objects, keys, values, classes, at = [], [], [], [], ao
    for _ in range(no):
        a, at = number(at)
        b, at = number(at)
        c, at = number(at)
        objects.append((a, b, c))
    at = ak
    for _ in range(nk):
        n, at = number(at)
        keys.append(data[at:at + n].decode("utf-8", "replace"))
        at += n
    at = av
    for _ in range(nv):
        k, at = number(at)
        t, at = data[at], at + 1
        if t in (4, 5, 9):
            v = {4: True, 5: False, 9: None}[t]
        elif t == 8:
            n, at = number(at)
            v, at = data[at:at + n], at + n
        elif t == 10:
            v, at = ("object", struct.unpack_from("<I", data, at)[0]), at + 4
        else:
            f, n = {0: ("<b", 1), 1: ("<h", 2), 2: ("<i", 4), 3: ("<q", 8), 6: ("<f", 4), 7: ("<d", 8)}[t]
            v, at = struct.unpack_from(f, data, at)[0], at + n
        values.append((keys[k], v))
    at = ac
    for _ in range(nc):
        n, at = number(at)
        extra, at = number(at)
        at += 4 * extra
        classes.append(data[at:at + n].rstrip(b"\0").decode("utf-8", "replace"))
        at += n
    for c, first, count in objects:
        here = {}
        for k, v in values[first:first + count]:
            if isinstance(v, bytes):
                nested(v, out)
                if k in ("NS.bytes", "UINibEncoderEmptyKey"):
                    continue
            if isinstance(v, tuple):
                c2, f2, n2 = objects[v[1]]
                said = next((x for q, x in values[f2:f2 + n2] if q == "NS.bytes" and isinstance(x, bytes)), None) if classes[c2] in ("NSString", "NSMutableString", "NSLocalizableString") else None
                v = f"<{classes[c2]}>" if said is None else said.decode("utf-8", "replace")
            here[k] = short(v)
        out.append(([classes[c]], here))


def nested(data, out):
    if data[:8] == b"bplist00" and b"$objects" in data:
        keyed(data, out)
    elif data[:10] == b"NIBArchive":
        compact(data, out)


def collect(folders):
    found = {}
    for folder in folders:
        for p in Path(folder).rglob("*.nib"):
            files = [p] if p.is_file() else sorted(p.glob("keyedobjects*.nib"))[-1:]
            for f in files:
                out = []
                try:
                    nested(f.read_bytes(), out)
                except Exception as e:
                    print(f"{f}: {type(e).__name__}: {e}"[:200], file=sys.stderr)
                for chain, here in out:
                    if chain[0] == "NSClassSwapper" and here.get("NSOriginalClassName"):  # stands for an object of an application's class, below one of the system's
                        chain = [here["NSOriginalClassName"], *found.get(here["NSOriginalClassName"], {"above": []})["above"]]
                    kind = found.setdefault(chain[0], {"above": chain[1:], "times": 0, "keys": {}})
                    kind["times"] += 1
                    kind["above"] = max(kind["above"], chain[1:], key=len)
                    for k, v in here.items():
                        values = kind["keys"].setdefault(k, {})
                        if v in values or len(values) < 12:
                            values[v] = values.get(v, 0) + 1
    return found


def read_by(source):
    """{class: the keys that its implementations name}, {class: class above}"""
    reads, above = collections.defaultdict(set), {}
    folders = [Path(source) / f for f in ("cocotron", "foundation", "corefoundation")] + [Path(source).parent / "private-frameworks", Path(source).parent / "frameworks"]
    for f in (f for folder in folders for f in folder.rglob("*.[hm]") if "/tests/" not in str(f)):
        text = f.read_text(errors="replace")
        for m in re.finditer(r"@interface\s+(\w+)\s*(?:<[^>]*>)?\s*:\s*(\w+)", text):
            above.setdefault(m[1], m[2])
        for m in re.finditer(r"@implementation\s+(\w+)(.*?)(?=^@end)", text, re.S | re.M):
            reads[m[1]] |= set(re.findall(r'@"([\w. ]+)"', m[2]))
        if f.suffix == ".m":  # helpers in front of the class
            first = re.search(r"@implementation\s+(\w+)", text)
            if first:
                reads[first[1]] |= set(re.findall(r'ForKey:\s*@"([\w. ]+)"', text))
    return reads, above, set().union(*reads.values())


def parents(source, files):
    _, above, _ = read_by(source)
    wrong = collections.defaultdict(lambda: [set(), ""])
    for f in files:
        for name, kind in json.loads(Path(f).read_text()).items():
            chain = [name, *kind["above"]]
            for i, c in enumerate(chain[:-1] or chain):  # the compact kind names no classes above
                if c not in above:
                    # an application's own class: only one below which nothing else but system classes follow, and with a system's prefix
                    if re.match(r"_?(NS|AM|WK|CI|CA|PDF|QC|QL|AV|MK|SF|IK|_NS|ABP?|SCN|SK)[A-Z]", c):
                        wrong[c][0].add(Path(f).stem); wrong[c][1] = "missing; below " + (chain[i + 1] if len(chain) > 1 else "?")
                    continue
                here, at = [], above.get(c)
                while at:
                    here.append(at)
                    at = above.get(at)
                lost = [x for x in chain[i + 1:] if x in above and x not in here]
                if lost:
                    wrong[c][0].add(Path(f).stem); wrong[c][1] = f"here below {here[0] if here else '?'}, on macOS below {chain[i + 1]}"
    for c, (apps, what) in sorted(wrong.items(), key=lambda x: (-len(x[1][0]), x[0])):
        print(f"{len(apps):4} apps  {c:44} {what}   {', '.join(sorted(apps)[:4])}")


def report(source, files):
    reads, above, anywhere = read_by(source)
    lost, chains = collections.defaultdict(lambda: [set(), collections.Counter()]), {}
    data = {Path(f).stem: json.loads(Path(f).read_text()) for f in files}
    for kinds in data.values():
        for name, kind in kinds.items():
            if len(kind["above"]) > len(chains.get(name, [])):
                chains[name] = kind["above"]
    for app, kinds in data.items():
        for name, kind in kinds.items():
            chain = [name] + chains.get(name, [])
            system = next((c for c in chain if c in above), None)  # an application's own class reads what it wants; the class above it is ours
            if not system:
                continue
            asked, at = set(), system
            while at:
                asked |= reads[at]
                at = above.get(at)
            for key, values in kind["keys"].items():
                if key not in asked and not key.startswith(("$", "UINib")):
                    owner = lost[system, key]
                    owner[0].add(app)
                    owner[1].update(values)
    known = {l.split("\t")[0]: l.split("\t")[1].strip() for l in (Path(__file__).parent / "nibkeys-fine.tsv").read_text().splitlines() if l}
    keys = collections.defaultdict(lambda: [set(), collections.Counter(), collections.Counter()])  # one key of NSControl's is lost in each class below it
    for (name, key), (apps, values) in lost.items():
        if name == "NSClassSwapper" or key in known or f"{name} {key}" in known or set(values) <= {"", "$null"}:
            continue
        keys[key][0].update(apps)
        keys[key][1].update(values)
        keys[key][2][name] += len(apps)
    print(f"{len(data)} apps; {len(lost)} keys of Darling's classes are never read; without those that say nothing or are known to be fine: {len(keys)}")
    for key, (apps, values, names) in sorted(keys.items(), key=lambda x: (-len(x[1][0]), x[0]))[:int(os.environ.get("TOP", "80"))]:
        print(f"{len(apps):4} {'~' if key in anywhere else ' '}{key}   {', '.join(n for n, _ in names.most_common(4))}{f' and {len(names) - 4} more' if len(names) > 4 else ''}   " + ", ".join(f"{v or 'nothing'} x{n}" for v, n in values.most_common(4)))


if __name__ == "__main__":  # parallel/nibs/take.py imports this file for its readers
    if sys.argv[1] == "collect":
        Path(sys.argv[2]).write_text(json.dumps(collect(sys.argv[3:])))
    else:
        {"parents": parents}.get(sys.argv[1], report)(sys.argv[2], sys.argv[3:])
