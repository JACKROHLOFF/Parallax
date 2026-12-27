#!/usr/bin/env python3
"""waits.py TREE [INDEX.json]: what do real apps wait for on macOS that nothing in Darling's source ever sends? Nothing is run.

An app that waits for a message that never comes says nothing and stops nowhere: no name is missing, no method is empty, no log line is written. gates.py takes such callbacks from unasked.tsv (documented delegate methods, 24 December);
this reads them off the recordings themselves and holds them against the newest saved source, and asks three more questions of the same kind:

  calls      methods of the app that macOS itself called while it was recorded (`c` lines), delegate methods and overridden ones alike, that no code in TREE ever sends
  notices    notifications of the system that apps ask to be told of, that no code in TREE ever posts; `came`: how many apps got one while they were recorded
  watched    keys of the system's own objects that apps observe (key-value observing) for which TREE has neither a setter nor a will/didChangeValueForKey:
  probed     what apps ask respondsToSelector: about, macOS says YES, and TREE has no such method in that class or above it: the app takes its other road, or does without

TREE        Darling's source with everything laid in (branch claude/compat-research, research/forecast/get_tree.sh TREE; 15 seconds)        INDEX.json   its methods (research/forecast/source_index.py); without it `probed` and `watched` are left out
--json OUT  all of it      --most N  rows shown (25)

What it can't see: a message sent under a name put together while running, code in Swift, WebKit's own library (its source isn't in the tree: rows of WK classes are left out), and whether something is sent at the right time. "Nothing in the source
sends it" is measured; that an app suffers from it is a hypothesis until it was seen in a run. Lists named in farm/reference/BLIND are not opened."""
import argparse, collections, json, os, re, sys
from pathlib import Path

os.environ.setdefault("LAB", "/nonexistent")
import common, gates
from common import DEV
import seam  # gates.py knows the way

COMMENT = re.compile(r'"(?:[^"\\\n]|\\.)*"|/\*.*?\*/|//[^\n]*', re.S)
SKIP = re.compile(r"/(?:tests?|Tests|examples?|dev-stubs|donors|\.git)/")
TOKEN = re.compile(r'@?"(?:[^"\\\n]|\\.)*"|\'(?:[^\'\\\n]|\\.)*\'|@selector\s*\(([\w:\s]+)\)|\?|\w+\s*:(?!:)|\w+|\.\s*[a-z]\w*|[\[\]():{};]')
POSTS = re.compile(r"post|Post|notificationWithName|enqueue|_notify|Notify")
OWN = re.compile(r"^(?:_Tt|\w+\.|_T)")


def sent(text):
    """The selectors that a file sends: [x a:1 b:2], [x a], x.a, @selector(a:), and names in strings that look like a selector"""
    out, stack = set(), []
    for m in TOKEN.finditer(text):
        t = m[0]
        if m[1]: out.add(re.sub(r"\s", "", m[1]))
        elif t[0] == '"' or t[:2] == '@"':
            if re.fullmatch(r'@?"[A-Za-z_]\w*(?::(?:\w+:)*)?"', t): out.add(t.strip('@"'))
        elif t == "[": stack.append(["[", [], None, 0])
        elif t in "({" : stack.append([t, [], None, 0])
        elif t in ")}":
            while stack and stack[-1][0] == "[" : stack.pop()
            if stack: stack.pop()
            if stack: stack[-1][2] = None if t == "}" else ")"
        elif t == "]":
            if stack and stack[-1][0] == "[":
                _, parts, last, _ = stack.pop()
                if parts: out.add("".join(parts))
                elif last and last != ")": out.add(last)
                if stack: stack[-1][2] = ")"
        elif t == "?":
            if stack: stack[-1][3] += 1
        elif t[-1] == ":" and len(t) > 1:
            if stack and stack[-1][0] == "[":
                if stack[-1][3]: stack[-1][3] -= 1  # a ? b : c
                else: stack[-1][1].append(re.sub(r"\s", "", t))
        elif t[0] == ".":
            name = t[1:].strip(); out.add(name); out.add("set" + name[0].upper() + name[1:] + ":")
        elif re.match(r"\w", t) and stack: stack[-1][2] = t if not t[0].isdigit() else ")"
    return out


def source(job):
    """(selectors sent, [(name of a notification or its text, is it posted here?)], keys told of by hand) of one file"""
    path, names = job, NAMES
    text = COMMENT.sub(lambda m: m[0] if m[0][0] == '"' else " ", Path(path).read_text(errors="replace"))
    body = re.sub(r"^[-+]\s*\([^;{]*?(?=[{;])", " ", text, flags=re.M)  # a method's own head is no sending
    body = re.sub(r"@interface.*?@end|@protocol\b[^;]*?@end", " ", body, flags=re.S)
    told = {}
    for m in re.finditer(r'\b(?:k|NS|AV|CA|UI|WK|Web|AX|MP|IK|PDF|QL|GC|CL|CN|EK|SC|AB|CK|IOB|k?AU|Apple|com\.apple)[\w.]*', body):
        if m[0] in names:
            near = body[max(0, m.start() - 160):m.end() + 40]; near = near[near.rfind(";", 0, min(160, m.start())) + 1:]
            kind = "defined" if re.match(r'\s*"?\s*=[^=]', body[m.end():m.end() + 6]) or re.search(r'=\s*(?:CFSTR\s*\(\s*)?@?"$', body[:m.start()][-14:]) or re.search(r"\bextern\b|FOUNDATION_EXPORT|_EXPORT\b", near) else "posted" if POSTS.search(near) else "watched" if re.search(r"[oO]bserver", near) else "named"
            told[m[0]] = max(told.get(m[0], ""), kind, key=["", "defined", "watched", "named", "posted"].index)
    keys = set(re.findall(r'(?:will|did)ChangeValueForKey:\s*(?:NS\w+\()?@?"?([\w.]+)', body)) | {k for m in re.finditer(r"keyPathsForValuesAffecting(\w+)", text) for k in (m[1][0].lower() + m[1][1:],)}
    return sent(body), told, keys


NAMES = {}
def carry(names): global NAMES; NAMES = names


def constants():
    """{what a constant says on macOS: its name}: apps hand over the text, source code writes the name"""
    out = {}
    for line in (DEV / "compat/asked/constants.macos").read_text().splitlines():
        p = line.split("\t")
        if len(p) > 2 and p[2][:1] == '"': out.setdefault(p[2].strip('"'), p[1])
    return out


def heard(job):
    """What one recording tells: ({(method): times and an example}, {notification: came?}, {(class, key)}, {(class chain, selector)})"""
    folder, app, path = job
    r = seam.Record(path); calls, notices, watched, probed, observers = {}, {}, set(), set(), collections.defaultdict(set)
    for c in r.calls:
        if c.kind == "c":
            n = calls.setdefault(c.name, [0, c.who, " ".join(c.back or [])[:60], c.part == ""]); n[0] += 1
            for name in observers.get(c.name, ()): notices[name] = True
        elif c.name == "addObserver:selector:name:object:" and len(c.values) > 2 and c.values[2][:1] == '"':
            name = c.values[2].strip('"'); notices.setdefault(name, False); observers[c.values[1].lstrip("@")].add(name)
        elif c.name == "addObserverForName:object:queue:usingBlock:" and c.values and c.values[0][:1] == '"': notices.setdefault(c.values[0].strip('"'), False)
        elif c.name.startswith("addObserver:forKeyPath:") and len(c.values) > 1 and c.values[1][:1] == '"' and not c.who.startswith("+"):
            watched.add((tuple(r.chain(c.who.removeprefix("super "))), c.values[1].strip('"')))
        elif c.name in ("respondsToSelector:", "instancesRespondToSelector:") and c.back == ["1"] and c.values and c.values[-1][:1] == "@":
            plus = c.who.startswith("+") != (c.name[0] == "i") and c.who.startswith("+")
            probed.add(("+" if plus else "-", tuple(r.chain(c.who.lstrip("+").removeprefix("super "))), c.values[-1][1:]))
    return calls, notices, watched, probed


def method(index, sign, chain, selector):
    """What the source has for a method in a class or above it: kind, or None"""
    seen, todo = set(), [k for k in chain]
    for k in todo:
        while k and k not in seen:
            seen.add(k)
            if got := index["methods"].get(f"{sign}[{k} {selector}]"): return got
            k = index["above"].get(k)
    return None


def measure(tree, index=None):
    says = constants(); names = set(says) | set(says.values())
    jobs = common.seams(); recorded = common.spread(heard, jobs)
    for _, notices, _, _ in recorded: names |= notices.keys()
    files = [str(p) for root in (Path(tree) / "tree/src", Path(tree) / "written") for p in root.rglob("*") if p.suffix in (".m", ".mm", ".c", ".cpp", ".h") and not SKIP.search(str(p)) and p.is_file()]
    code = common.spread(source, files, carry, (names,)); said = set().union(*(s for s, _, _ in code)); keys = set().union(*(k for _, _, k in code)); posted = {}
    for _, told, _ in code:
        for n, k in told.items(): posted[n] = max(posted.get(n, ""), k, key=["", "defined", "watched", "named", "posted"].index)
    public, heads = collections.defaultdict(set), {c: {m[1:] for m in ms} for c, ms in gates.declared().items()}
    for c, ms in gates.declared().items():
        for m in ms: public[m[1:]].add(c)
    protocols = {r[3] for r in gates.rows("unasked.tsv.xz")}  # documented delegate methods
    calls, notices, watched, probed = (collections.defaultdict(dict) for _ in range(4))
    for (_, app, _), (c, n, w, p) in zip(jobs, recorded):
        for k, v in c.items(): calls[k][app] = v
        for k, v in n.items(): notices[k][app] = v
        for chain, key in w:  # the class whose header promises the key; what an app's own class adds is the app's
            if owner := next((x for x in chain if {key, "is" + key[:1].upper() + key[1:]} & {m for m in heads.get(x, ())}), None): watched[owner, key][app] = chain
        for sign, chain, s in p: probed[sign, s][app] = chain
    out = {"apps": len(jobs), "files": len(files), "calls": [], "notices": [], "watched": [], "probed": []}
    for name, apps in calls.items():
        if name in said or not (name in public or name in protocols or len(apps) >= 4 and name.startswith("_")): continue
        owners = sorted(public.get(name, ()))[:4]
        if name.startswith("webView:") or owners and all(o.startswith("WK") for o in owners): continue
        a, v = max(apps.items(), key=lambda x: x[1][0]); out["calls"].append({"method": name, "apps": len(apps), "at the start in": sum(x[3] for x in apps.values()), "declared by": owners or ["a protocol" if name in protocols else "private"], "example": f"{a}: {v[1]} gives {v[2]}", "some": sorted(apps)[:12]})
    for name, apps in notices.items():
        const = says.get(name); state = max(posted.get(name, ""), posted.get(const, "") if const else "", key=["", "defined", "watched", "named", "posted"].index)
        if state in ("posted", "named") or not const and not re.match(r"NS|AV|CA|com\.apple|Apple|_NS|kCF", name): continue
        out["notices"].append({"notification": name, "constant": const, "apps": len(apps), "came on macOS in": sum(apps.values()), "in the source": state or "nowhere", "some": sorted(apps)[:12]})
    if index:
        for (cls, key), apps in watched.items():
            if not cls or "." in key and not key.startswith("self."): continue
            chain = next(iter(apps.values())); setter = "set" + key[:1].upper() + key[1:] + ":"
            if cls in ("NSUserDefaults",) or key in keys or method(index, "-", chain, setter): continue
            got = method(index, "-", chain, key) or method(index, "-", chain, "is" + key[:1].upper() + key[1:]); out["watched"].append({"key": f"{cls}.{key}", "apps": len(apps), "in the source": got or "no such property", "some": sorted(apps)[:12]})
        for (sign, s), apps in probed.items():
            # only where the object itself is the system's: what an app's class answers YES to may be its own
            lacks = {a: c for a, c in apps.items() if (c[0].removeprefix("NSKVONotifying_") in index["above"] or c[0] in heads or re.match(r"_?NS[A-Z]", c[0])) and not (got := method(index, sign, c, s)) and not (s in ("retain", "release", "autorelease", "self", "class", "hash", "isKindOfClass:"))}
            lacks = {a: next((x for x in c if re.match(r"[A-Z]{2}", x) and x in index["above"]), c[-1]) for a, c in lacks.items() if s in public and set(c) & public[s] or not OWN.match(c[0]) and re.match(r"_?(NS|AV|CA|MTL|WK)", c[0])}
            if lacks: out["probed"].append({"method": f"{sign}[{collections.Counter(lacks.values()).most_common(1)[0][0]} {s}]", "apps": len(lacks), "public": s in public, "some": sorted(lacks)[:12]})
    for k in ("calls", "notices", "watched", "probed"): out[k].sort(key=lambda r: (-r["apps"], str(r)))
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("tree"); p.add_argument("index", nargs="?"); p.add_argument("--json"); p.add_argument("--most", type=int, default=25); a = p.parse_args()
    got = measure(a.tree, json.loads(Path(a.index).read_text()) if a.index else None)
    print(f"{got['apps']} recordings, {got['files']} source files")
    for k in ("calls", "notices", "watched", "probed"):
        print(f"\n{k}: {len(got[k])}")
        for r in got[k][:a.most]: print("  " + "  ".join(f"{x}: {v}" if x not in ("method", "notification", "key") else str(v) for x, v in r.items() if x != "some")[:260])
    if a.json: Path(a.json).write_text(json.dumps(got, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__": main()
