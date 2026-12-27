#!/usr/bin/env python3
"""forecast.py INDEX.json OUT.json [RECORDINGS_FOLDER...]: which gaps of Darling lie on the way of the functions that real apps did on a genuine macOS? No Darling and no app runs for this; seconds.

The border recordings (farm/reference/seam-*) hold every message that an app sent to the system while the explorer tried each of its functions. INDEX.json (source_index.py) says of every method in Darling's source
whether it does something. Put together: for each recorded function (and for each app's start) the messages that Darling lacks, or takes and does nothing with.

What comes out is a FORECAST, not a measurement: a gap on the way of a function doesn't prove that the function fails (validate.py holds it against runs), and a function without one can still fail,
because a method that does something can do the wrong thing. Blind lists (farm/reference/BLIND) are never opened."""
import collections, concurrent.futures, json, os, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEV = HERE.parent.parent
sys.dont_write_bytecode = True
sys.path[:0] = [str(DEV / "seam")]
import seam  # noqa: E402

BLIND = {f"unseen-{n}" for n in {"4", "8", "12", *(DEV / "farm" / "reference/BLIND").read_text().split("#")[0].split()}}  # the list that farm/against.py heeds, and never fewer than the first three
INDEX = None
# what every object answers through the runtime or the way messages are passed on
ALWAYS = re.compile(r"^(?:\.cxx_\w+|_\w+.*|retainWeakReference|allowsWeakReference|_tryRetain|_isDeallocating|class|superclass|self|zone|retain|release|autorelease|retainCount|dealloc|alloc|allocWithZone:|initialize|load)$")
FACE = re.compile(r"^(?:NSObject|NSProxy|SwiftObject|_TtCs12_SwiftObject|Swift\..*)$")


def blind(path):
    return any(re.search(rf"(?:^|/|seam-){re.escape(b)}(?:/|\.|$)", str(path)) for b in BLIND)


def load(path):
    global INDEX
    if INDEX is None:
        INDEX = json.loads(Path(path).read_text())
        INDEX["classes"] = set(INDEX["classes"])
        INDEX["placeholders"], INDEX["macros"] = set(INDEX["placeholders"]), set(INDEX["macros"])
        by_name = collections.defaultdict(dict)
        for name, (kind, where) in INDEX["methods"].items():
            cls, sel = name[2:-1].split(" ", 1)
            by_name[name[0], sel][cls] = (kind, where)
        INDEX["by"] = by_name
        INDEX["honest"] = {(m[1], m[2]) for line in (DEV / "compat/shape/honest.tsv").read_text().splitlines() if (m := re.match(r"-?\[?(\w+) ([\w:]+)\]?\tyes", line))}
    return INDEX


def family(cls, index):
    out = []
    while cls and cls not in out:
        out.append(cls)
        cls = index["above"].get(cls)
    return out


SYSTEM = re.compile(r"^(?:_*(?:NS|CA|CI|CF|CG|OS|WK|AV|UN|MTL|MTK|CN|EK|SC|QL|PDF|SK|LA|MK|CL|CB|NW|UT|DR|IK|JS|MP|NL|VN|Web|SF|AS|GC|TK|IN|LP|AX|IOSurface|CUI|TI)[A-Z]?\w*|Swift\.\w+|_SwiftObject|SwiftUI\.\w+|_Tt.*(?:SwiftUI|AppKit|Foundation).*|\w*Concrete\w*)$")


def below(cls, index):
    """The classes under this one in Darling: many of AppKit's and Foundation's are only the face of others"""
    if "children" not in index:
        index["children"] = collections.defaultdict(list)
        for c, a in index["above"].items(): index["children"][a].append(c)
    out, todo = set(), [cls]
    while todo:
        for c in index["children"].get(todo.pop(), ()):
            if c not in out: out.add(c); todo.append(c)
    return out


def verdict(sign, chain, sel, index):
    """(kind, class it is asked of, where) of the first class in the family that answers; None if this can't be judged"""
    got = judge(sign, chain, sel, index)
    if not got or got[0] in ("real", "kept"): return got
    if got[0] == "empty" and (got[1], sel) in index["honest"]: return ("real", got[1], "documented as empty")
    if got[1] in ("NSObject", "NSProxy"): return None  # a system class that only macOS has, or the app's own: nothing tells which method is meant
    if got[1].startswith("WK"): return None  # the web engine's source isn't in the tree
    if got[0] == "missing" and all(p in index["macros"] for p in sel.split(":") if p): return None  # perhaps written by a macro
    # An app's own class (or that of a framework it brings) stands in the family before the system's: it may answer by itself.
    before = chain[:chain.index(got[1])] if got[1] in chain else chain
    if got[0] != "empty" and any(not SYSTEM.match(c) for c in before): return None
    answers = index["by"].get((sign, sel), {})
    if any(answers[c][0] in ("real", "kept") for c in below(got[1], index) & answers.keys()): return ("real", got[1], "in a class under it")
    return got


def judge(sign, chain, sel, index):
    public = next((c for c in chain if not re.match(r"_|NSConcrete|NSConstant|NSTagged|OS_|NSCF|NSKVONotifying_|\w+\.|_Tt|Swift", c) and c in index["classes"]), None)
    if not public:
        known = next((c for c in chain if re.match(r"(?:NS|CA|CI|WK|AV|UN|MTL|MTK|CN|EK|SC|QL|PDF|SK|LA|MK|CL|CB|NW|UT|DR|IK|JS|MP|NL|OS|VN|Web|SF|AS|GC|TK|IN|LP|SM)[A-Z]\w+$", c) and not FACE.match(c)), None)
        return ("no class", known, "") if known else None
    answers = index["by"].get((sign, sel), {})
    # The recorder knows macOS's family; Darling's own family of the same class counts as well.
    for c in [*family(public, index), *chain]:
        if c in answers: return (answers[c][0], c, answers[c][1])
    if sign == "+" and "NSObject" in index["by"].get(("-", sel), {}): return ("real", "NSObject", "")
    if public in index["placeholders"]: return ("says", public, "placeholder class")
    return ("missing", public, "")


def one(job):
    index_path, file = job
    index = load(index_path)
    try: record = seam.Record(file)
    except Exception as e: return Path(file).name, None, str(e)
    app = re.sub(r"\.(?:seam\.)?(?:txt)(?:\.xz)?$", "", Path(file).name)
    parts, kinds = collections.OrderedDict(), {}
    for call in record.calls:
        if call.kind in "fw" and call.kind != "m":
            part = parts.setdefault(call.part, [0, {}]); part[0] += 1
            if call.name in index["functions"] and not (call.back and call.back[0] in ("0", "nil", "untouched")):
                part[1].setdefault(f"{call.name}()", [*index["functions"][call.name], 0, call.back[0][:80] if call.back else "void", call.thread])[2] += 1
            continue
        if call.kind != "m": continue
        upward = call.who.startswith("super ")  # an app's method that calls the one above it: that one is often meant to be empty
        who = call.who.replace("super ", "")
        sign = "+" if who.startswith("+") else "-"
        who = who.lstrip("+")
        if who in ("nil", "") or ALWAYS.match(call.name): continue
        chain = tuple(record.kinds.get(who, [who]))
        key = (sign, chain, call.name)
        if key not in kinds: kinds[key] = verdict(sign, chain, call.name, index)
        v = kinds[key]
        if v and v[0] == "empty" and (upward or call.back and call.back[0] in ("0", "nil", "untouched")): v = None  # macOS says the same here
        part = parts.setdefault(call.part, [0, {}])
        part[0] += 1
        if v and v[0] in ("missing", "empty", "says", "no class"):
            name = f"{sign}[{v[1]} {call.name}]"
            got = part[1].setdefault(name, [v[0], v[2], 0, "void", ""])
            got[2] += 1
            if call.back and call.back[0] != "void": got[3] = call.back[0][:80]
            got[4] = got[4] or call.thread
    return app, {"asked": len(kinds), "parts": [[p, n, gaps] for p, (n, gaps) in parts.items()]}, None


def main(index, out, *folders):
    folders = [Path(f) for f in folders] or sorted((DEV / "farm/reference").glob("seam-*"))
    files = [f for d in folders if not blind(d) for f in sorted(d.glob("*.txt.xz")) if not blind(f) and not re.search(r"\.2\.", f.name)]
    apps = {}
    with concurrent.futures.ProcessPoolExecutor(int(os.environ.get("JOBS", os.cpu_count() or 2))) as pool:
        for (app, found, trouble), f in zip(pool.map(one, [(index, str(f)) for f in files]), files):
            if trouble: print(f"{app}: {trouble}", file=sys.stderr); continue
            apps[app] = {"list": f.parent.name, **found}
    Path(out).write_text(json.dumps(apps))
    gaps, functions = collections.defaultdict(lambda: [set(), set(), "", ""]), 0
    for app, a in apps.items():
        for part, n, some in a["parts"]:
            functions += bool(part)
            for name, (kind, where, *_rest) in some.items():
                g = gaps[name]
                g[0].add(app); g[1].add((app, part)); g[2], g[3] = kind, where
    clear = sum(1 for a in apps.values() for p, _, some in a["parts"] if p and not some)
    print(f"{len(apps)} apps, {functions} recorded functions; {clear} of them send nothing that Darling's source lacks or leaves empty")
    print("kinds of gaps:", dict(collections.Counter(g[2] for g in gaps.values())))
    for name, g in sorted(gaps.items(), key=lambda x: (-len(x[1][0]), -len(x[1][1])))[:int(os.environ.get("TOP", "60"))]:
        print(f"{len(g[0]):4} apps {len(g[1]):5} functions  {g[2]:9} {name}  {g[3]}")


if __name__ == "__main__": main(*(sys.argv[1:] if len(sys.argv) > 2 else sys.exit(__doc__)))
