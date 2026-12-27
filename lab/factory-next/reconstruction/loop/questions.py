#!/usr/bin/env python3
"""questions.py: our own programs that genuine macOS has answered (compat/asked/NAME.m and .macos) as cases for turn.py. The partner's shelf.py compares them; here a part of macOS's answers stays hidden from the writer.

    questions.py run TAG PARTS [NAME...]    asks Darling: LAB/loop/questions/TAG.json, {program: {"line of macOS": "same" | "other"}}
    questions.py case NAME OUT TAG TAG...   a case: what differed in every run, in stretches; a third of the stretches, by lot, is hidden. TAG: runs of the Darling without the repair
    questions.py rank TAG...                which programs have most to win

A line is known by its number in macOS's answer. The judge takes programs for apps and lines for functions: the hidden lines are an app of their own, "NAME (hidden)", and all other programs are what may not be harmed."""
import collections, difflib, json, os, random, re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; DEV = HERE.parents[2]; sys.path[:0] = [str(DEV / "factory-next/intelligence")]; sys.dont_write_bytecode = True
import shelf

LAB = Path(os.environ.get("LAB", "/srv/lab")); KEPT = LAB / "loop/questions"; ASKED = DEV / "compat/asked"


def mac(name):
    f = next((ASKED / f"{name}.macos{x}" for x in ("", ".xz") if (ASKED / f"{name}.macos{x}").exists()), None)
    return [l for l in shelf.read(f).split("\n") if l.strip() and not re.match(r"#|macOS |==== |ended -?\d+$", l)] if f else None


def programs(): return sorted(p.stem for p in ASKED.glob("*.m") if mac(p.stem))


def answers(name, said):
    """{number: same or other} for macOS's lines, and what stands here instead of those that are other"""
    a, b = mac(name), [l for l in said if l.strip() and not l.startswith("# ")]; out, instead = {}, {}
    for op, i, j, k, l in difflib.SequenceMatcher(None, [shelf.plain(x) for x in a], [shelf.plain(x) for x in b], autojunk=False).get_opcodes():
        for n in range(i, j): out[str(n)] = "same" if op == "equal" else "other"
        if op != "equal" and j > i: instead[str(i)] = b[k:l]
    return out, instead


def run(tag, parts, names=()):
    names = list(names) or programs(); env = {**os.environ, "BUILD": str(LAB / "builds/all95-lab"), "MACLAB_PARTS": str(parts), "ARCHS": "x86_64", "SDKS": "27.0", "FULL": "1"}; chunks = [names[i::4] for i in range(4) if names[i::4]]
    env["LIMIT"] = os.environ.get("ASK_SECONDS", "400"); jobs = [subprocess.Popen(["timeout", str(int(env["LIMIT"]) + 60), str(DEV / "cloud/as-lab.sh"), "suite/mactest.sh", *[str(ASKED / f"{n}.m") for n in c]], env=env, cwd=LAB, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace") for c in chunks]
    KEPT.mkdir(parents=True, exist_ok=True); got, said, now = {}, "", None; texts = [j.communicate()[0] for j in jobs]; (KEPT / f"{tag}.txt").write_text("\n".join(texts))
    for text in texts:
        now = None
        for line in text.split("\n"):
            if m := shelf.HEAD.match(line): now = m[2]; got[now] = [f"# ended with {m[3]}", m[5]]
            elif now and line.startswith("     "): got[now].append(line[5:])
            elif now and line.strip(): now = None
    out, instead = {}, {}
    for n in names:
        if n in got: out[n], instead[n] = answers(n, got[n])
    (KEPT / f"{tag}.json").write_text(json.dumps(out)); (KEPT / f"{tag}.instead.json").write_text(json.dumps(instead)); return out, [n for n in names if n not in got]


def split(verdicts, name, hidden):
    """The runs as the judge wants them: the hidden lines of the shown program are an app of their own"""
    out = {n: v for n, v in verdicts.items() if n != name}
    if name in verdicts: out[name] = {k: v for k, v in verdicts[name].items() if k not in hidden}; out[f"{name} (hidden)"] = {k: v for k, v in verdicts[name].items() if k in hidden}
    return out


load = lambda tag: json.loads((KEPT / f"{tag}.json").read_text())


def refuted(name, hidden, before, after):
    """Hidden lines that the repair changed, and not into what macOS says: its rule reaches them and is wrong there. Known again by their label, the text before the first colon"""
    a = mac(name); label = lambda l: l.split(": ", 1)[0].strip() if ": " in l else None
    def here(tag):
        got = collections.defaultdict(list)
        for some in json.loads((KEPT / f"{tag}.instead.json").read_text()).get(name, {}).values(): [got[label(l)].append(shelf.plain(l)) for l in some if label(l)]
        return got
    b, c = here(before), here(after); right = load(after).get(name, {})
    return [n for n in hidden if right.get(n) != "same" and (k := label(a[int(n)])) and b.get(k) and c.get(k) and b[k] != c[k]]


def case(name, tags):
    runs = [load(t) for t in tags]; a = mac(name); wrong = [n for n in range(len(a)) if all(r[name].get(str(n)) == "other" for r in runs)]; stretches = []
    for n in wrong:
        if stretches and stretches[-1][-1] == n - 1 and len(stretches[-1]) < 8: stretches[-1].append(n)
        else: stretches.append([n])
    if len(stretches) < 3: stretches = [[n] for n in wrong]
    if len(stretches) < 3: raise SystemExit(f"{name}: too little differs to hide a third")
    # Answers that say the same after their label belong together: hidden here and shown there, a table learned by heart would win the hidden one as well
    def kind(some):
        group, what = list(range(len(some))), {}
        for i, st in enumerate(some):
            for n in st:
                says = shelf.plain(a[n]).split(": ", 1)[-1].strip()
                if len(says) > 7: other = group[what.setdefault(says, i)]; group = [other if g == group[i] else g for g in group]
        return group, sorted(set(group))
    group, kinds = kind(stretches)
    if len(kinds) < 3: stretches = [[n] for n in wrong]; group, kinds = kind(stretches)
    alike = len(kinds) < 3
    if alike: group = list(range(len(stretches))); kinds = group
    lot = random.SystemRandom().sample(kinds, len(kinds)); hidden, most = [], max(1, len(wrong) // 3)
    for k in lot:  # a third of the lines, in whole kinds; one kind at least, and never the greater half
        some = [n for i, g in enumerate(group) if g == k for n in stretches[i]]
        if len(hidden) + len(some) <= max(most, 0 if hidden else len(wrong) // 2): hidden += some
    if not hidden: raise SystemExit(f"{name}: too little of its own kind to hide")
    hidden.sort()
    instead = json.loads((KEPT / f"{tags[0]}.instead.json").read_text())[name]; told, last = [], -2
    for n in range(len(a)):
        if n in hidden: said = "?? (differs here; what macOS says isn't told to you)" if n - 1 not in hidden else None
        elif n in wrong: said = f"macOS:  {a[n]}"
        else: said = f"        {a[n]}" if any(abs(n - w) <= 2 for w in wrong) else None
        if str(n) in instead and n in wrong and n not in hidden: told.append("\n".join("here:   " + x for x in instead[str(n)][:12]))
        if said: told.append(said)
    text = "\n".join(told); text = text[:14000] + ("\n(cut off here)" if len(text) > 14000 else "")
    return {"program": name, "app": name, "held": [f"{name} (hidden)"], "hidden": [str(n) for n in hidden], "base questions": tags, "key": name, "hidden ones resemble shown ones": alike,
            "more": f"The program (tests/{name}.m) that was run on macOS 27 and here:\n\n{(ASKED / (name + '.m')).read_text()[:20000]}\n\nWhat it said, where the two differ, with some lines around. Lines without a mark are the same on both:\n\n{text}"}


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["run"] and len(a) > 2: out, no = run(a[1], a[2], a[3:]); print(f"{len(out)} programs, {sum(v == 'same' for p in out.values() for v in p.values())} of {sum(map(len, out.values()))} lines as on macOS; no answer: {' '.join(no) or 'none'}")
    elif a[:1] == ["case"] and len(a) > 3: Path(a[2]).write_text(json.dumps(case(a[1], a[3:]), indent=1, ensure_ascii=False)); print(a[2])
    elif a[:1] == ["rank"] and len(a) > 1:
        runs = [load(t) for t in a[1:]]
        for d, n, p in sorted(((sum(all(r.get(p, {}).get(k) == "other" for r in runs) for k in v), len(v), p) for p, v in runs[0].items()), reverse=True): print(f"{d:6} of {n:6} {p}")
    else: sys.exit(__doc__)
