#!/usr/bin/env python3
"""replay.py FRAMEWORK: the second half of replay.sh: asks OUT/probe the recorded questions and holds the answers against macOS's, with the factory's own drive.py and ask.py."""
import collections, json, os, re, subprocess, sys
from pathlib import Path

name, out, objc = sys.argv[1], Path(os.environ["OUT"]).resolve(), Path(os.environ["OBJC"]).resolve()
sys.dont_write_bytecode = True; sys.path[:0] = [str(objc)]
import ask

head, sessions = ask.learned(name)
head["load"] = []   # it is linked in
ask.write(out / "questions", head, sessions)
# some questions name a web address: nobody is asked anything outside
alone = ["unshare", "-rn"] if subprocess.run(["unshare", "-rn", "true"], stderr=subprocess.DEVNULL).returncode == 0 else []
subprocess.run([*alone, sys.executable, str(objc / "drive.py"), str(out / "probe"), str(out / "questions"), str(out / "answers")], env={**os.environ, "PARTS": os.environ.get("PARTS") or str(os.cpu_count()), "LAST_WORDS": "", "TZ": "UTC"}, check=True, stdout=subprocess.DEVNULL)
def even(x):
    """Without what GNUstep's Foundation says otherwise than Apple's, whatever the framework does. For both sides."""
    if isinstance(x, list): return [even(y) for y in x]
    if isinstance(x, str):
        for a in ("NSLocalizedDescription", "NSLocalizedFailureReason", "NSLocalizedRecoverySuggestion", "NSUnderlyingError", "NSFilePath"):
            if x in (a + "Key", a + "ErrorKey"): return a
        return "GMT" if x == "GMT+0000" else re.sub(r"\n *", "", x).replace("\", \"", "\",\"")   # lists in descriptions have lines of their own
    if not isinstance(x, dict): return x
    if set(x) == {"n", "t"} and float(x["n"] if not isinstance(x["n"], dict) else 0.5).is_integer(): x = {"n": int(x["n"])}   # its JSON reads 1 as a double
    return {k: even(v) for k, v in x.items()}

for s in sessions: s["said"] = even(s["said"])
got = {k: {**v, "said": even(v["said"])} for k, v in ask.heard(out / "answers").items()}
keep = Path(os.environ.get("IMMUTABLE") or out.parent / "immutable.json")   # reading every recording takes a while
fixed = frozenset(json.loads(keep.read_text())) if keep.exists() else ask.immutable()
if not keep.exists(): keep.write_text(json.dumps(sorted(fixed)))
wrong, shown, classes = collections.Counter(), [], collections.defaultdict(lambda: [0, 0])

kinds = collections.Counter()   # KINDS=folder: the same without names, so that one rule shows in all frameworks (causes.py adds them up)
def shape(x):
    if x is None: return "nil"
    if isinstance(x, bool) or x in (0, 1): return "0 or 1"
    if isinstance(x, (int, float)): return "number"
    if isinstance(x, str): return "text" if x else "empty text"
    if isinstance(x, list): return "list" if x else "empty list"
    if "none" in x: return "no " + str(x["none"]) if x["none"] in ("class", "method", "object", "answer") else "the program ended: " + str(x["none"])
    if "x" in x: return "raises " + str(x["x"])
    if "said" in x: return shape(x["said"])
    if "c" in x: return "object" + ("" if x.get("has") else " without values")
    return "{" + ", ".join(sorted(x)[:3]) + "}"

def each(s, k, said, ours, why):
    for cls, what, a, b in why[:1]:
        if os.environ.get("KINDS"): kinds[(s.get("q", ""), "a value" if what and what != s["m"] else "the answer", shape(a), "another " + shape(b) if shape(a) == shape(b) else shape(b))] += 1
    for cls, what, a, b in why[:1]: wrong[(s["c"], what or s["m"], json.dumps(a)[:110], json.dumps(b)[:110])] += 1
    shown.append((s, k, said, ours))

for s in sessions:
    one = ask.score([s], got, fixed=fixed); classes[s["c"]][0] += one[0]; classes[s["c"]][1] += one[1]
same, of = ask.score(sessions, got, each, fixed)
print(f"{name}\t{same}\t{of}\t{100 * same / max(of, 1):.1f} %")
if os.environ.get("KINDS"):
    Path(os.environ["KINDS"]).mkdir(parents=True, exist_ok=True); (Path(os.environ["KINDS"]) / f"{name}.jsonl").write_text("".join(json.dumps([name, n, *k]) + "\n" for k, n in kinds.items()))
    single = collections.defaultdict(collections.Counter)   # and each single fault: which value or method of which class
    for (cls, what, a, b), n in wrong.items():
        if b not in ('{"none": "class"}', '{"none": "object"}'): single[cls, what][a, b] += n
    (Path(os.environ["KINDS"]) / f"{name}.faults").write_text("".join(json.dumps([name, sum(v.values()), *k, *v.most_common(1)[0][0]]) + "\n" for k, v in single.items()))
if os.environ.get("CLASSES"):
    for c, (a, b) in sorted(classes.items(), key=lambda x: x[1][0] - x[1][1])[:int(os.environ["CLASSES"])]: print(f"  {c}\t{a}\t{b}")
for (cls, what, a, b), n in wrong.most_common(int(os.environ.get("CAUSES", 0))): print(f"  {n:4} {cls} {what}: macOS {a}, here {b}")
for s, k, a, b in shown[:int(os.environ.get("EACH", 0))]: print(f"--- {s['c']} {s['m']} {json.dumps(s['steps'][k])[:200]}\n    macOS {json.dumps(a)[:300]}\n    here  {json.dumps(b)[:300]}")
