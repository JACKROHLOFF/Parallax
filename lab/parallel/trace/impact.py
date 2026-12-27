#!/usr/bin/env python3
"""impact.py: what did the last change do? Finds the functions whose machine code differs from the stored state (cover.py save), asks only the recorded calls and Darling's own tests that run through them, and says what was gained and lost.
In env.sh's setting, after cc.py has compiled the change:   python3 cc.py AppKit_obj && python3 ../trace/impact.py

  LIST=1   only says what would be asked          TESTS=0  without the tests      SHOW=20  lines of each kind
  ACCEPT=1 when nothing was lost, the new answers and fingerprints become the stored state (the traces stay those of the last full run)
It ends with 1 when an answer that was macOS's is no longer, or a test no longer passes. WORK/impact.json has everything.

What it can't see, so that the whole run (full.sh) stays the last word: a function that starts to run only through another change; a file that is new; a change of the loader. A change in what every program runs at its start, or in shared data, asks for the whole run by itself."""
import collections, json, os, pickle, re, subprocess, sys, time
from pathlib import Path
import asking, cover, objects

HERE = Path(__file__).resolve().parent; BARE = HERE.parent / "bare"; WORK, TREE, T0 = cover.WORK, cover.TREE, time.time()


def differences(marks):
    """Functions of the stored state that are no longer the same, methods that came or went, and data that anybody may read."""
    changed, methods, wide, files, new = set(), set(), set(), 0, {}
    for p in cover.objects_now():
        m = os.path.getmtime(p); old = marks.get(p)
        if old and old[0] == m: continue
        now = objects.functions(p); new[p] = (m, now); base = os.path.basename(p)
        if not old or isinstance(old[1], str):
            if not now[0] and not now[1]: continue
            wide.add("new file " + base); continue
        (a, da, ua, ma), (b, db, ub, mb) = old[1], now; files += a != b or da != db
        moved = {n for n in set(da) | set(db) if da.get(n) != db.get(n)}; plain = {n for n in moved if not re.match(r"_?_?l?_?_?OBJC_|l_|L_|___block_descriptor|___block_literal|_OBJC_|__OBJC|___unnamed|_.*\.\d+$|_\w+\._?\w+$", n)}
        changed |= {f"{base}\t{n}" for n in a if a[n] != b.get(n) or ua[n] & moved}; methods |= ma ^ mb
        shared = {n for n in plain if n in da and n in db and not any(n in u for u in ua.values())}; wide |= {f"data {n} in {base}" for n in shared if not n.startswith(("___", "_OBJC_IVAR"))}
        layout = {n for n in moved if n.startswith("_OBJC_IVAR_$_") and n in da and n in db}
        for c in {re.match(r"_OBJC_IVAR_\$_(\w+)\.", n)[1] for n in layout if re.match(r"_OBJC_IVAR_\$_(\w+)\.", n)}: changed |= {f"{base}\t{n}" for n in a if n[1:].startswith(f"[{c} ") or n[1:].startswith(f"[{c}(")}
    return changed, methods, wide, files, new


def choose(c, changed, methods):
    calls, tests, start = {g: set() for g in cover.GROUPS}, set(), []
    for n in changed:
        i = c.number.get(n)
        if i is None: continue
        if any(i in s for s in c.start.values()): start.append(n)
        for g, x in c.inverse.get(i, ()): calls[g].add(x)
        tests |= set(c.inverse_tests.get(i, ()))
        if re.search(r"\t\+\[\S+ (initialize|load|shared\w*|default\w*)\]$|_block_invoke|\t__?Z?\w*(once|init|cache)", n, re.I):  # what runs once in a process: also all calls after it there
            for g, seq in c.order:
                for k, x in enumerate(seq):
                    if x in calls[g]: calls[g] |= set(seq[k:]); break
    selectors = {re.sub(r"^.*? |\]$", "", m) for m in methods}; classes = {re.match(r"[-+]\[(\w+)", m)[1] for m in methods}
    if selectors:  # a method that came or went: whoever sent this message, or asked whether it is there
        same = [i for i, n in enumerate(c.name) if (m := re.search(r"\t[-+]\[\S+ (\S+)\]$", n)) and m[1] in selectors]
        for i in same:
            for g, x in c.inverse.get(i, ()): calls[g].add(x)
            tests |= set(c.inverse_tests.get(i, ()))
        for g, cs in c.case.items(): calls[g] |= {x for x, f in cs.items() if f[2] in selectors}
        words = re.compile("|".join(r"\b" + re.escape(s.split(":")[0]) + r"\b" for s in selectors if len(s.split(":")[0]) > 3) or r"(?!)")
        for t in c.results:
            try:
                if words.search(open(f"{TREE}/src/{t}", errors="replace").read()): tests.add(t)
            except OSError: pass
    folders = {os.path.dirname(t) for t in c.results}  # programs that came since
    tests |= {f"{d}/{x}" for d in folders if os.path.isdir(f"{TREE}/src/{d}") for x in os.listdir(f"{TREE}/src/{d}") if x.endswith((".m", ".c", ".mm")) and f"{d}/{x}" not in c.results} if len(c.results) > 2000 else set()
    return calls, tests, start


def ask(group, numbers, **how): return {n: cover.clean(a) for n, a in asking.ask(group, numbers, **how).items()}


def same(a, b): return a == b or (a or "").startswith("ends") and (b or "").startswith("ends")


def main():
    c = cover.Cover(); marks = pickle.load(open(cover.HOME / "marks.pickle", "rb")); changed, methods, wide, files, new = differences(marks); calls, tests, start = choose(c, changed, methods); show = int(os.environ.get("SHOW", 20))
    print(f"{len(changed)} functions differ in {files} files, {len(methods)} methods came or went; asks {len(calls['foundation'])} + {len(calls['appkit'])} calls and {len(tests)} tests ({time.time() - T0:.1f} s)")
    if start or wide: print("  WIDE: " + "; ".join([*("runs at every start: " + s.split("\t")[1] for s in sorted(start)[:4]), *sorted(wide)[:6]]) + ": the whole run has to follow (full.sh)")
    if os.environ.get("LIST"): print("\n".join(sorted(x.split("\t")[1] for x in changed)[:show])); return 0
    gained, lost, other, told = [], [], [], {}
    for g, numbers in calls.items():
        if not numbers: continue
        now = told[g] = ask(g, numbers)
        for n in sorted(numbers):
            a, b, m = c.answers[g].get(n), now.get(n), c.mac[g].get(n)
            if same(a, b) or n in c.unsteady[g]: continue
            line = (g, n, " ".join(c.case[g][n][:3]), a, b, m); (gained if b == m else lost if a == m else other).append(line)
    if lost:  # a loss is asked twice before it counts
        for g in {l[0] for l in lost}:
            again = ask(g, [l[1] for l in lost if l[0] == g], prefix="-again", whole_pieces=True); lost = [l for l in lost if l[0] != g or again.get(l[1]) != l[5]]
    by = lambda ls: collections.Counter(l[2] for l in ls)
    print(f"calls: {len(gained)} more are macOS's, {len(lost)} no longer, {len(other)} wrong in another way ({time.time() - T0:.1f} s)")
    for l in lost[:show]: print(f"  LOST {l[2]}: macOS {str(l[5])[:90]} | now {str(l[4])[:90]}")
    print("  gained: " + ", ".join(f"{k} {v}" for k, v in by(gained).most_common(show)))
    worse, better = [], []
    if tests and os.environ.get("TESTS", "1") != "0":
        only = Path(WORK, "impact.tests"); only.write_text("\n".join(sorted(tests)) + "\n"); env = {k: v for k, v in os.environ.items() if k != "BARE_TRACE"}; r = subprocess.run([sys.executable, BARE / "tests.py"], capture_output=True, text=True, env={**env, "ONLY": str(only)})
        now = {l.split("\t")[0]: l.rstrip("\n").split("\t")[1:] for l in open(f"{WORK}/tests-some.tsv")}
        for t, (result, *_) in now.items():
            was = c.results.get(t, ["new"])[0]
            if was.startswith("ok") and not result.startswith("ok"): worse.append(t)
            elif not was.startswith("ok") and result.startswith("ok"): better.append(t)
        if worse:
            only.write_text("\n".join(sorted(worse)) + "\n"); subprocess.run([sys.executable, BARE / "tests.py"], capture_output=True, env={**env, "ONLY": str(only), "JOBS": "2"}); again = {l.split("\t")[0]: l.rstrip("\n").split("\t")[1:] for l in open(f"{WORK}/tests-some.tsv")}; worse = [t for t in worse if not again[t][0].startswith("ok")]; now.update(again)
        print(f"tests: {len(now)} asked, {len(better)} more pass, {len(worse)} no longer pass ({time.time() - T0:.1f} s)")
        for t in worse[:show]: print(f"  LOST {t}: {' '.join(now[t])[:260]}")
        if better: print("  gained: " + ", ".join(os.path.basename(t) for t in better[:show]))
    json.dump({"changed": sorted(changed), "methods": sorted(methods), "wide": sorted(wide) + start, "gained": gained, "lost": lost, "other": other, "tests_lost": worse, "tests_gained": better, "asked": {g: len(v) for g, v in calls.items()}, "tests": len(tests), "seconds": time.time() - T0}, open(f"{WORK}/impact.json", "w"))
    if os.environ.get("ACCEPT") and not lost and not worse:
        for g, a in told.items(): c.answers[g].update(a)
        pickle.dump({"answers": c.answers, "unsteady": c.unsteady}, open(cover.HOME / "answers.pickle", "wb"), 4); marks.update(new); pickle.dump(marks, open(cover.HOME / "marks.pickle", "wb"), 4); print("  accepted as the new state")
    return 1 if lost or worse else 0


if __name__ == "__main__": sys.exit(main())
