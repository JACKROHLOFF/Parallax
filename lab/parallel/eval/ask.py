#!/usr/bin/env python3
"""ask.py foundation|appkit [CLASS,CLASS...]: the recorded calls of the WORK part that Darling answers otherwise than macOS, one line of JSON each: number, class, method, receiver, arguments, macOS's answer, ours. COUNT=1: only how many are right, by class.
Asks the frozen base (gate base), or with --patch A.patch (again and again) the base with these patches. Nothing of the other parts is shown."""
import collections, json, os, sys, types
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__))); import gate
a = sys.argv[1:]; patches = []
while "--patch" in a: k = a.index("--patch"); patches.append(os.path.realpath(a[k + 1])); del a[k:k + 2]
o = types.SimpleNamespace(run=None); base = gate.Base(os.environ.get("GATE_BASE", os.path.expanduser("~/gate-base"))); facts, measured = base.facts, base.measured; run = gate.enter(base, o); os.environ.update(TREE=base.tree, WORK=base.work)
try:
    for p in patches:
        r = gate.sh(["git", "apply", "--whitespace=nowarn", p], cwd=base.tree, env={**os.environ, "GIT_DIR": "/dev/null"}); r.returncode and sys.exit(r.stderr)
    if patches: gate.compile_all(base.tree, base.work, sorted({x.split("/obj/")[1].split("/")[0] for f in gate.touched_by(patches) for x in facts["deps"].get(f, ())}))
    g = a[0]; table = facts["calls"][g]; only = set(a[1].split(",")) if len(a) > 1 else None; gate.programs(base.work, (g,)); clean = gate.cleaner(facts)
    answers = gate.ask(gate.Place(base, run), gate.Slot(base.at), "new", g, only, table, measured["ends"][g]); ok = gate.judge(table, clean, answers); count = collections.defaultdict(lambda: [0, 0])
    for n, r in sorted(ok.items()):
        cls, sel, part, odd, fine, mac, new, receiver, arguments = table[n]
        if part != "work" or odd: continue
        count[cls][0] += r; count[cls][1] += 1
        if not r and not os.environ.get("COUNT"): print(json.dumps({"call": n, "class": cls, "method": sel, "receiver": int(receiver), "arguments": arguments, "macos": mac, "ours": clean(answers[n])}, ensure_ascii=False))
    if os.environ.get("COUNT"): print(json.dumps({c: v for c, v in sorted(count.items())}))
except BrokenPipeError: os.dup2(os.open(os.devnull, os.O_WRONLY), 1)
finally: gate.leave(run)
