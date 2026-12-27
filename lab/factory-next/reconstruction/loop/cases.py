#!/usr/bin/env python3
"""cases.py FOLDER TICKETS.json|- RUN RUN...        (cases.py tickets TICKETS.json RUN first: reads the code of the apps that ended in RUN, runs nothing): what is worth a repair, found in runs of one Darling, for turn.py. Nobody chooses: every case is made and put in order by one rule.

A case is a cause that can be named, with the functions that people lose by it (lost in every run, and roots only: what fails behind another isn't counted twice):
  ended     the app ends by itself (TICKETS: owes.py run ...): the question or the function that ended it
  raised    while the app did FUNCTION, the system raised an exception; the same thrower and caller
  missing   while it did FUNCTION, it asked for a method or a function that Darling says it doesn't have
  less      FUNCTION comes, and shows less than on macOS; no error is told. Weakest: nothing says where the cause lies. By class of the control and kind of loss
  stopped   (cases.py stopped FOLDER VERSION [APP...]) an app that doesn't work in any run, whether or not anybody ran it on macOS: how it ends, what it says that no working app on the same Darling says, and the lines of Darling's
            source that say it or stand in its last stack. That it works then is a verdict that needs no Mac. These come before all others: nobody can use an app that doesn't open
Order: first how many apps (somebody can be held back only from two on), then functions behind it; "less" last. Written: FOLDER/NN-kind.json, and list.tsv."""
import collections, contextlib, io, json, os, re, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent; DEV = HERE.parents[2]; sys.path[:0] = [str(HERE), str(DEV / "farm"), str(DEV / "factory-next/intelligence")]; sys.dont_write_bytecode = True
import functions

LAB = Path(os.environ.get("LAB", "/srv/lab")); NOISY = {"qmk-toolbox"}  # ends at another moment every time (notes, fifth entry)
plain = lambda t: re.sub(r"0x[0-9a-fA-F]+|\b\d{3,}\b", "N", t).strip()


def run(tag):
    """{app: {function: verdict}} without the system's own panels and what does nothing on macOS either"""
    _, lines, _ = functions.table(tag, ()); return {a: {l["name"]: l["verdict"] for l in some if not l.get("panel") and l["verdict"] != "quiet on macOS"} for a, some in lines.items()}


def lost_always(runs):
    """{(app, function)} that is as on macOS in none of these runs"""
    apps = set.intersection(*(set(r) for r in runs)); return {(a, f) for a in apps for f in set.intersection(*(set(r[a]) for r in runs)) if all(r[a][f] != "same" for r in runs)}


def life(log):
    """{function: the lines that the witness wrote while the app did it}; "start" is what came before the first"""
    out, at = collections.defaultdict(list), "start"
    for l in log.split("\n"):
        if m := re.match(r"WITNESS does (.*)", l): at = m[1]
        elif l.startswith("WITNESS step"): at = "start" if at == "start" else "end"
        else: out[at].append(l)
    return out


def causes(lines, own):
    """[(kind, key, what was said)] in these lines"""
    out = []
    for n, l in enumerate(lines):
        if m := re.match(r"WITNESS exception (\S+): (.*)", l):
            thrown = next((x for x in lines[n + 1:n + 3] if x.startswith("WITNESS thrown by ")), ""); way = [re.sub(r"\+0x[0-9a-f]+$", "", w).strip() for w in thrown.removeprefix("WITNESS thrown by ").split(" < ")]
            system = [w for w in way if w.split("  ")[0] not in own and "NSException" not in w]
            out.append(("raised", f"{m[1]} {system[0] if system else plain(m[2])[:80]}", f"The system raised {m[1]}: {m[2]}\nThe way there, the innermost first: {' < '.join(way)}"))
        elif m := re.search(r"Darling doesn't have this (method|function) yet: ([-+\w$]\S*(?: [^\]\s]+\])?)", l): out.append(("missing", m[2], f"Darling said: {l.strip()[:300]}"))
    return out


def facts(l, most=14):
    say = lambda some: "; ".join(f"{k} {v!r}" for k, v in [x[:2] for x in some][:most]) + (f"; and {len(some) - most} more" if len(some) > most else "") or "nothing"
    return f"What a person did: {l['name']}\nOn macOS this then happened: {say(l['mac'])}\nHere: {say(l['here'])}\nMissing here: {say(l['lost'] or l['mac'])}"


def tickets(out, tag):
    """The question to the system that ended each app, by intelligence's owes.py"""
    import subprocess, farm
    apps, results = LAB / "loop/apps", LAB / "farm/results" / tag; apps.mkdir(parents=True, exist_ok=True); listed, some = farm.listed(), LAB / "loop/ended"; subprocess.run(["rm", "-rf", some]); some.mkdir()
    for f in sorted(results.glob("*.json")):
        if json.loads(f.read_text()).get("alive") is not False: continue
        try:
            if not list((apps / f.stem / "app").glob("*.app")): farm.fetch(f.stem, listed[f.stem], apps)
            os.link(f, some / f.name)
        except Exception as e: print(f"{f.stem}: {e}")
    subprocess.run([sys.executable, "-B", str(DEV / "factory-next/intelligence/owes.py"), "run", str(some), str(apps), out], env={**os.environ, "PYTHONPATH": str(LAB / "reader")})


def main(folder, tickets, runs):
    folder = Path(folder); folder.mkdir(parents=True, exist_ok=True); [f.unlink() for f in folder.glob("*.json")]
    lost = lost_always([run(t) for t in runs]); _, lines, _ = functions.table(runs[0], ()); found = {}
    of = collections.Counter(a for a, _ in lost); done = set()
    def add(kind, key, app, names, ticket, more):
        c = found.setdefault((kind, key), {"apps": {}}); a = c["apps"].setdefault(app, {"functions": set(), "ticket": ticket, "more": more}); a["functions"] |= set(names)
    if tickets != "-":
        for app, t in json.loads(Path(tickets).read_text()).items():
            if app in NOISY or not of[app] or "kind" not in t: continue
            who = t["who"] if t["kind"] != "circle" else " < ".join(sorted(set(t["who"].split(" < "))))  # a circle has no beginning
            add("ended", plain(re.sub(r"\+0x[0-9a-f]+$", "", who)), app, {f for a, f in lost if a == app}, t, ""); done.add(app)
    for app, some in lines.items():
        if app in NOISY: continue
        try: r = json.loads((LAB / "farm/results" / runs[0] / f"{app}.json").read_text())
        except (OSError, ValueError): continue
        says = life(r.get("log", "")); own = {Path(m).name for m in re.findall(r"thrown by .*? < (\S+)  0x", r.get("log", ""))}
        for l in some:
            if (app, l["name"]) not in lost or l["verdict"] == "behind another": continue
            here = says.get(l.get("ours") or l["name"], []); by = causes(here, own); behind = {l["name"]} | {x["name"] for x in some if x.get("by") == l["name"] and (app, x["name"]) in lost}
            for kind, key, said in by[:1]: add(kind, key, app, behind, {"kind": kind, "who": "", "sentence": "the program lives on, and what the person wanted doesn't come"}, facts(l) + "\n\n" + said)
            if not by and app not in done and l["here"] and l["lost"]: add("less", f"{l['how']} {','.join(sorted({x[0] for x in l['lost']}))}", app, behind, {"kind": "less", "who": "", "sentence": "no error is told; something doesn't come"}, facts(l))
    order = sorted(found.items(), key=lambda x: (x[0][0] == "less", -min(len(x[1]["apps"]), 3), -sum(len(a["functions"]) for a in x[1]["apps"].values()), x[0])); table = []
    for n, ((kind, key), c) in enumerate(order, 1):
        apps = sorted(c["apps"], key=lambda a: (-len(c["apps"][a]["functions"]), a)); shown = apps[0]; a = c["apps"][shown]
        (folder / f"{n:03}-{kind}.json").write_text(json.dumps({"app": shown, "held": apps[1:], "key": key, "ticket": a["ticket"], "more": a["more"], "base": runs, "functions": sorted(a["functions"])}, indent=1, ensure_ascii=False))
        table.append(f"{n:03}\t{kind}\t{len(apps)}\t{sum(len(x['functions']) for x in c['apps'].values())}\t{key[:140]}\t{' '.join(apps)}")
    (folder / "list.tsv").write_text("\n".join(table) + "\n"); print(f"{len(table)} causes, {len(lost)} functions lost in every run"); print("\n".join(table[:30]))


# ---- apps that stop ----
FRAME = re.compile(r"^\s*(?:at |top of the stack )?(\S+)\s{1,2}(.+?)\+0x[0-9a-f]+$")


def news(log, app, living):
    """The lines that no app says that works on the same Darling (intelligence's triage.py), in their order"""
    import triage
    raw = {}; [raw.setdefault(triage.plain(l), re.sub(r"\s+", " ", l).strip()[:400]) for l in log.split("\n") if not triage.NOISE.match(l) and not re.match(r"\s*(at |top of the stack )?\S+  .*\+0x[0-9a-f]+$|\s*(at |top of the stack )?\S+  0x[0-9a-f]+$|registers ", l)]  # the stack is told apart
    return [r for x, r in raw.items() if x.replace(app, "APP") not in living]  # compared without their numbers, told as they stand there: a name without its numbers is no name


def folded(lines):
    """A line that is said again and again is told once, with how often"""
    import triage
    out = []
    for l in lines:
        if out and triage.plain(l) == out[-1][1]: out[-1][2] += 1
        else: out.append([l, triage.plain(l), 1])
    return [l if n == 1 else f"{l[:200]}   ({n} times)" for l, _, n in out]


def as_said(key, log):
    """The line of the log that a cause was made from, with its numbers"""
    import triage
    find = (lambda l: f" {key[15:]}]: unrecognized selector" in l) if key.startswith("nobody answers ") else lambda l: key in triage.plain(l)
    return next((re.sub(r"\s+", " ", l).strip()[:400] for l in log.split("\n") if find(l)), key)


def living(runs):
    import triage
    return {triage.plain(l).replace(a, "APP") for a, r in runs if r["works"] for l in (r["d"].get("log") or "").split("\n") if not triage.NOISE.match(l)}


def stack(log):
    """[[(library, name)]] of every fault and every exception that ended it, innermost first"""
    out, lines = [], log.split("\n")
    for n, l in enumerate(lines):
        if l.startswith("WITNESS fault signal"): out.append([m.groups() for x in lines[n + 1:n + 40] if (m := FRAME.match(x)) and "registers" not in x])
        elif l.startswith("WITNESS thrown by "): out.append([tuple(re.sub(r"\+0x[0-9a-f]+$", "", w).strip().split("  ", 1)) for w in l.removeprefix("WITNESS thrown by ").split(" < ") if "  " in w])
    return [s for s in out if s]


def stopped(folder, tag_runs, apps=None, version=None, least=1, beside=()):
    """Cases of the apps that work in none of their runs. TAG_RUNS: the tags of one version. BESIDE: more runs whose working apps say what is noise"""
    import evidence, mill, place
    place.of(version); folder = Path(folder); folder.mkdir(parents=True, exist_ok=True); by = collections.defaultdict(list)
    tag_of = {}
    for t in tag_runs:
        for f in sorted((LAB / "farm/results" / t).glob("*.json")):
            if r := mill.seen(LAB / "farm/results" / t, f.stem): by[f.stem].append(r); tag_of[f.stem] = t if r["works"] is not None else tag_of.get(f.stem, t)
    calm = living([(a, r) for a, rs in by.items() for r in rs] + [(f.stem, r) for t in beside for f in (LAB / "farm/results" / t).glob("*.json") if (r := mill.seen(LAB / "farm/results" / t, f.stem))]); shut = mill.sealed(); found = collections.defaultdict(list)
    for a, rs in sorted(by.items()):
        told = [r for r in rs if r["works"] is not None]
        if a in shut or apps and a not in apps or len(told) < least or any(r["works"] for r in told): continue
        found[mill.cause(told[-1]["d"])].append((a, told))
    out = []
    for cause, some in sorted(found.items(), key=lambda x: (-len(x[1]), x[0])):
        a, told = some[0]; d = told[-1]["d"]; log = d.get("log") or ""; new = news(log, a, calm); stacks = stack(log); last = [l for l in log.split("\n") if l.strip() and not re.match(r"WITNESS (does|step|ready|state|stall|settle)", l)]; last = folded(last)[-25:]
        ends = {"crashes": "it crashes", "no window": "it shows no window", "an empty window": "its window stays empty"}.get(told[-1]["why"], told[-1]["why"]) + (f"; exit code {d['code']}" if d.get("code") is not None else "; it doesn't end") + f"; after {round(d.get('seconds') or 0)} s"
        text = [f"What a person sees: {ends}. The same in {len(told)} of {len(told)} runs.", f"In one line: {as_said(cause, log)}"]
        if stacks: text += ["The stack when it " + ("died" if "WITNESS fault signal" in log else "raised an exception") + ", the innermost first (library, function):\n" + "\n".join(f"  {l}  {n}" for l, n in stacks[-1][:30])]
        if new: text += ["What it says and no other program says that works on the same Darling:\n" + "\n".join("  " + x for x in new[:24])]
        if at := place.places(d, new): text += ["Where that stands in this source, the likeliest first (found by rules, not by understanding):\n" + "\n".join(f"  {f}:{n}  {why}" for _, f, n, why in at)]
        text += ["The last lines of its log:\n" + "\n".join("  " + x[:260] for x in last)]
        case = {"app": a, "held": [x for x, _ in some[1:]], "key": cause, "cause": next((x for x in evidence.facts(tag_of[a], a).get("causes", []) if x.startswith("ends: ")), None), "kind": "stopped", "version": version, "runs": len(told), "ticket": {"kind": "stopped", "who": "", "sentence": as_said(cause, log)}, "more": "\n\n".join(text), "places": [f for _, f, _, _ in at], "names": sorted({a, *re.findall(r"/([^/\n]{3,40})\.app/", log)}), "functions": ["works"]}
        n = len(out) + 1; (folder / f"{n:03}-{a}.json").write_text(json.dumps(case, indent=1, ensure_ascii=False)); out.append(case)
    (folder / "list.tsv").write_text("".join(f"{n:03}\t{len(c['held']) + 1}\t{c['runs']}\t{c['app']} {' '.join(c['held'])}\t{c['key'][:160]}\n" for n, c in enumerate(out, 1))); return out


# ---- experiments, before anybody thinks ----
def examine(case, base, first=1):
    """The case with what experiments in the running app say (intelligence's onward.py: one thing is changed at a time, by rules that know no app; nothing is built, no attempt is used up). In a recording of what an app says
    the cause often isn't there at all: 5 of 10 solved cases of unfamiliar apps (exam.py). An experiment can still show it"""
    import foreman, place
    place.of(base); name, app = f"x-{base}", case["app"]; f = LAB / "onward" / name / f"{app}.json"
    if case.get("kind") != "stopped" or case.get("examined") == base: return case
    if not f.exists(): foreman.do("run", f"onward-{base}-{app}", [LAB / "tools/bin/python3", "-B", DEV / "factory-next/intelligence/onward.py", name, foreman.VERSIONS / base, app], first=first, most=2400, env={"STEPS": os.environ.get("STEPS", "4")})
    o = json.loads(f.read_text()) if f.exists() else {}; text = []
    if o.get("causes"):
        text.append("What experiments in the running program showed. One thing was changed at a time; with these changes it got further" + (", and again when it was repeated, and not without the last of them" if o.get("holds again") else "") + (", as far as to work" if o.get("through") else "") + ":\n" +
                    "\n".join(f"  {c['tried']}: {c['why'][:700]}. It asked the system {c['before']['calls']} questions before it ended without the change, {c['after']['calls']} with it" for c in o["causes"]) + "\n(\"nothing\": the method does nothing instead; \"add\": it is there and does nothing; \"bury\": nothing is freed. These are experiments and no repairs.)")
    if o.get("not it"): text.append("Changed in the same way without effect, so the cause isn't there alone:\n" + "\n".join("  " + x[:200] for x in o["not it"][:8]))
    if t := tail(f"on-{name}-{app}-0", app): text.append("The last things it asked the system before its end, and the answers (receiver and method, arguments, => answer):\n" + "\n".join("  " + x for x in t))
    if early := order(f"on-{name}-{app}-0", app): text.append("Told at the wrong moment (what the system calls in the program while a call into the system still runs; on macOS that never happened in any of the recorded programs that make this call and hear this):\n" + "\n".join("  " + x for x in early))
    r = refused(f"on-{name}-{app}-0", app, base)  # [(bits, what was asked, the answer, by whom, places)]
    if r: text.append("What the system refused it that working apps are not refused, the most telling first (a hint, not a proof):\n" + "\n".join(f"  {bits:.1f} bits: {what[:200]} => {answer[:120]}" + (f"  at {at[0]}" if at else "") for bits, what, answer, _, at in r[:8]))
    methods = [m for c in o.get("causes", []) for m in re.findall(r"[-+]\[[^\]]+\]", c["tried"] + c["why"])]
    at = [f"{f}:{n}  holds {m}" for m in dict.fromkeys(methods) if "NSObject dealloc" not in m for f, n in place.where(m)[:1] or place.of_class(m[2:].split(" ")[0])[:1]]
    if at: text.append("Where the methods that the experiments named are written:\n" + "\n".join("  " + x for x in at[:8]))
    return {**case, "examined": base, "suspects": r, "experiments": {k: o.get(k) for k in ("through", "holds again", "steady", "steps", "runs")}, "places": list(dict.fromkeys([x.split(":")[0] for x in at] + [re.sub(r":\d+$", "", p) for *_, ps in r[:8] for p in ps[:1] if p.startswith("src/")] + case.get("places", []))), "more": "\n\n".join([case["more"], *text])}


def order(tag, app):
    """What an app heard inside of a call where macOS never says it (intelligence's during.py, from 487 recordings of other apps)"""
    import during
    f = LAB / "farm/results" / tag / f"{app}.seam.txt.xz"
    if not f.exists() or not during.STORE.exists(): return []
    return [f"{h} came inside of -[{o.replace(' ', ' ', 1)}]; {n} programs had the occasion on macOS" for o, h, n in during.moments(f)[0][:6]]


def refused(tag, app, version, most=10):
    """Intelligence's suspects.py on that run. What working apps are refused as well and live with is counted from the runs of the base, at most an hour ago"""
    import foreman, place, suspects
    f = LAB / "farm/results" / tag / f"{app}.json"
    if not f.exists(): return []
    if not suspects.HEARD.exists() or time.time() - suspects.HEARD.stat().st_mtime > 3600:
        with contextlib.redirect_stdout(io.StringIO()): suspects.here([d.name for d in (LAB / "farm/results").iterdir() if re.fullmatch(r"(?:B\d+|" + re.escape(version) + r")-\d+", d.name)])
    place.of(version); return suspects.Suspects().find(*suspects.of(tag, app))[:most]


def tail(tag, app, most=36):
    """The last calls that crossed the border from the app into the system"""
    sys.path[:0] = [str(DEV / "seam")]; import fatal, seam
    f = LAB / "farm/results" / tag / f"{app}.seam.txt.xz"
    if not f.exists(): return []
    r = seam.Record(f); return [f"{str(c)[:200]} => {seam.short(c.back)[:120]}" for c in fatal.last_run(r, f)[-most:]]


def behind(case, version, base):
    """The cause of the same app was taken away, and it still fails on VERSION: what stops it now, as the next case"""
    import foreman
    there = lambda v: [t for t in foreman.tags(v) if (LAB / "farm/results" / t).exists()]; some = stopped(LAB / "loop/behind" / version, there(version), [case["app"]], version, beside=there(base)) if case.get("kind") == "stopped" else []
    return some[0] if some else None


if __name__ == "__main__":
    if sys.argv[1:2] == ["stopped"] and len(sys.argv) > 3:
        import foreman
        v = sys.argv[3]; runs = v.split(",") if (LAB / "farm/results" / v.split(",")[0]).exists() else [t for t in foreman.tags(v) if (LAB / "farm/results" / t).exists()]
        some = stopped(sys.argv[2], runs, sys.argv[4:], v); print(f"{len(some)} causes, {sum(len(c['held']) + 1 for c in some)} apps"); print(Path(sys.argv[2], "list.tsv").read_text()); sys.exit()
    if len(sys.argv) == 4 and sys.argv[1] == "tickets": sys.exit(tickets(sys.argv[2], sys.argv[3]))
    if len(sys.argv) < 4: sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
