#!/usr/bin/env python3
"""run.py kernel [OUT.json]                 594 questions to the system's border (kernel/contract.c): what is wrong now, against baseline/kernel.json. 20 seconds
   run.py stress [NAME...] [-n RUNS]        each program of stress/ RUNS times (default 3), SECONDS_EACH seconds each (default 8), against baseline/stress.json. --out FILE
   run.py native [NAME...]                  Darling's own tests of this layer (xnu, libdispatch, libpthread...), each RUNS times (-n, default 5) and also with the computer busy (--busy 6):
                                            a test that passes once and fails once is shown as such; the usual collection runs each only once
   run.py selftest                          the judge itself against made-up results
Ends with 1 if something is worse than the baseline: a new wrong answer, a question that is gone, a program that never failed and does now. --write makes the result the new baseline.
Speed and leaks: speed/speed.py and soak/soak.py. Which Darling: RT, PREFIX and LAB as in guest.sh; RT_LAY=FOLDER lies over LAB/rt/cli for this run only, to try a changed build."""
import json, math, os, re, subprocess, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent; GUEST = str(HERE / "guest.sh"); LAB = Path(os.environ.get("LAB", "/srv/lab")); PROBES = Path(os.environ.get("PROBES", LAB / "probes"))
SRC = Path(os.environ.get("SRC", LAB / "src/darling-work"))
# programs of stress/ that show one known fault each, beside the general ones
NATIVE = ["src/external/xnu/darling/tests", "src/external/libdispatch/tests", "src/external/libpthread/tests", "src/external/libkqueue/tests", "src/external/libplatform/tests", "src/external/objc4/tests", "src/external/dyld/tests"]


def judge(text, code):
    """(state, wrong names): 'ok', 'wrong', or 'no end' (crash, hang, stopped): the last is never a pass, whatever was right before it"""
    bad = [m[1] for m in re.finditer(r"^BAD\s+(\S+)", text, re.M)]
    if not re.search(r"^END\s*$", text, re.M): return "no end", bad + [f"code {code}"]
    return ("wrong" if bad else "ok"), bad


def needed(failed, runs):
    """how many runs without a failure it takes to say (19 times in 20) that a program that failed `failed` of `runs` times is repaired"""
    p = min(failed / runs, 0.999) if runs else 0
    return math.inf if not p else max(1, math.ceil(math.log(0.05) / math.log(1 - p)))


def guest(program, *a, seconds=60, env=None):
    done = subprocess.run(["bash", GUEST, "run", str(program), *a], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env={**os.environ, "TIME": str(seconds), **(env or {})})
    return done.returncode, done.stdout.decode(errors="replace")


def build(f, out=None, **env):
    out = out or PROBES / Path(f).stem; r = subprocess.run(["bash", GUEST, "build", str(f), str(out)], capture_output=True, text=True, env={**os.environ, **env})
    return out if not r.returncode else None


def kernel_compare(old, now):
    worse = [f"NEW WRONG {n}: {now['wrong'][n]}" for n in now["wrong"] if n not in old["wrong"]] + [f"GONE {n}" for n in old["asked"] if n not in now["asked"]]
    return worse, [f"right now: {n}" for n in old["wrong"] if n in now["asked"] and n not in now["wrong"]]


def kernel(out, write):
    program = build(HERE / "kernel/contract.c") or sys.exit("contract.c doesn't build"); code, text = guest(program, seconds=120)
    if judge(text, code)[0] == "no end": sys.exit(f"contract didn't end ({code}):\n{text[-800:]}")
    wrong = {m[1]: m[2][:200] for m in re.finditer(r"^BAD\s+(\S+) ?(.*)$", text, re.M)}
    now = {"asked": sorted(set(re.findall(r"^(?:ok|BAD)\s+(\S+)", text, re.M))), "wrong": wrong}
    print(f"{len(now['asked'])} questions, {len(wrong)} wrong"); return finish("kernel", now, out, write, kernel_compare)


def stress_compare(old, now):
    worse, better = [], []
    for n, r in now.items():
        was = old.get(n)
        if not was or "not asked" in r: continue
        if r["failed"] and not was["failed"]: worse.append(f"FAILS {n}: {r['failed']} of {r['runs']} (never in {was['runs']}): {r['said'][:160]}")
        elif not r["failed"] and was["failed"]:
            k = needed(was["failed"], was["runs"]); better.append(f"{n}: {'repaired' if r['runs'] >= k else f'no failure in {r['runs']}, but it takes {k} to say so'} (before {was['failed']} of {was['runs']})")
    return worse, better


def stress(names, runs, out, write):
    files = {f.stem: f for f in sorted((HERE / "stress").glob("*.[cm]"))}; now = {}
    for n in names or files:
        program = build(files[n])
        if not program: sys.exit(f"{n} doesn't build")
        failed, said, states = 0, "", []
        for _ in range(runs):
            code, text = guest(program, seconds=60, env={"GUEST_ENV": f"SECONDS_EACH={os.environ.get('SECONDS_EACH', '8')}"}); state, bad = judge(text, code); states.append(state)
            if state != "ok": failed += 1; said = "; ".join(re.findall(r"^BAD .*", text, re.M)[:2]) or f"{state}, code {code}: " + " ".join(text.split()[-20:])
        now[n] = {"runs": runs, "failed": failed, "states": states, "said": said[:300], "load": round(os.getloadavg()[0], 1)}; print(f"{n:22} {failed} of {runs} failed  {said[:140]}", flush=True)
    return finish("stress", now, out, write, stress_compare)


def native(names, runs, busy, out, write):
    skip = {l.split()[0] for l in (HERE.parent / "mac-suite/suite/alltests-skip.txt").read_text().splitlines() if l.strip() and not l.startswith("#")}
    files = {f"{Path(d).parts[2]}--{f.stem}": f for d in NATIVE if (SRC / d).is_dir() for f in sorted((SRC / d).glob("*.[cm]")) if not f.stem.endswith("-host")}
    now, to = {}, PROBES / "native"; to.mkdir(parents=True, exist_ok=True)
    for n, f in files.items():
        if names and not any(x in n for x in names) or f.stem in skip or n in skip: continue
        program = build(f, to / n, RECIPE="1")
        if not program: now[n] = {"runs": 0, "failed": 0, "not asked": "it doesn't build here", "said": ""}; continue
        def rounds(k):
            codes = []
            for _ in range(k):
                code, text = guest(program, seconds=25); codes.append(code)
            return codes, " ".join(text.split())[-160:]
        quiet, said = rounds(runs); r = {"file": str(f.relative_to(SRC)), "runs": len(quiet), "failed": sum(c != 0 for c in quiet), "codes": quiet, "said": said}
        if r["said"].lower().startswith("usage"): now[n] = r | {"failed": 0, "not asked": "it needs arguments"}; print(f"not asked {n}: it needs arguments", flush=True); continue
        if set(quiet) == {124}:  # some are made to run a minute: once, with time enough
            code, text = guest(program, seconds=150); r |= {"runs": 1, "failed": int(code != 0), "codes": [code], "said": " ".join(text.split())[-160:], "long": True}
        elif busy and r["failed"] < len(quiet):
            load = [subprocess.Popen(["sh", "-c", "while :; do :; done"]) for _ in range(busy)]
            try: codes, said = rounds(runs)
            finally:
                for p in load: p.kill(); p.wait()
            r |= {"busy runs": len(codes), "busy failed": sum(c != 0 for c in codes), "busy codes": codes, "busy said": said if any(codes) else ""}
        now[n] = r; b = r.get("busy failed", 0)
        if r["failed"] or b: print(f"{'FLAKY' if r['failed'] < r['runs'] else 'fails'} {n}: {r['failed']} of {r['runs']}" + (f", busy {b} of {r['busy runs']}" if "busy runs" in r else "") + f"  {said[:110]}", flush=True)
    asked = [r for r in now.values() if "not asked" not in r]
    print(f"{len(asked)} tests asked, {len(now) - len(asked)} not (they don't build here, or need arguments), {sum(r['failed'] == r['runs'] for r in asked)} always fail, {sum(0 < r['failed'] < r['runs'] or r.get('busy failed', 0) > 0 for r in now.values())} sometimes")
    return finish("native", now, out, write, stress_compare)


def finish(kind, now, out, write, compare):
    base = HERE / "baseline" / f"{kind}.json"; now_all = {"when": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "build": os.environ.get("BUILD_ID", ""), "result": now}
    if out: Path(out).write_text(json.dumps(now_all, indent=1) + "\n")
    worse = []
    if base.exists():
        worse, better = compare(json.loads(base.read_text())["result"], now); print("\n".join(worse + better)); print(f"{len(worse)} worse than the baseline")
    if write:
        if kind != "kernel" and base.exists() and set(now) < set(old := json.loads(base.read_text())["result"]): now_all["result"] = old | now  # some asked again: the others stay
        base.parent.mkdir(exist_ok=True); base.write_text(json.dumps(now_all, indent=1) + "\n"); print("written:", base); return 0
    return bool(worse)


def selftest():
    assert judge("ok   a\nEND\n", 0) == ("ok", []) and judge("ok   a\nBAD  b 3\nEND\n", 0) == ("wrong", ["b"])
    assert judge("ok   a\nok   b\n", 139)[0] == "no end" and judge("", 0)[0] == "no end" and judge("BENDER END x\n", 0)[0] == "no end"
    assert needed(5, 5) == 1 and needed(3, 5) == 4 and needed(1, 20) == 59 and needed(0, 9) == math.inf
    o = {"asked": ["a", "b", "c"], "wrong": {"b": "x"}}
    assert kernel_compare(o, {"asked": ["a", "b"], "wrong": {"a": "y"}}) == (["NEW WRONG a: y", "GONE c"], ["right now: b"])
    was, r = {"p": {"runs": 5, "failed": 0}, "q": {"runs": 20, "failed": 1}}, {"runs": 3, "failed": 1, "said": "s"}
    w, b = stress_compare(was, {"p": r, "q": {"runs": 3, "failed": 0, "said": ""}}); assert len(w) == 1 and "it takes 59" in b[0]
    print("the judge is right"); return 0


if __name__ == "__main__":
    a = sys.argv[1:]; write = "--write" in a; a = [x for x in a if x != "--write"]
    def option(flag, default=None):
        if flag not in a: return default
        i = a.index(flag); v = a[i + 1]; del a[i:i + 2]; return v
    n, busy, out = option("-n"), int(option("--busy", "0")), option("--out"); PROBES.mkdir(parents=True, exist_ok=True)
    if a[:1] == ["kernel"]: sys.exit(kernel(out or (a[1] if len(a) > 1 else None), write))
    if a[:1] == ["stress"]: sys.exit(stress(a[1:], int(n or 3), out, write))
    if a[:1] == ["native"]: sys.exit(native(a[1:], int(n or 5), busy, out, write))
    if a[:1] == ["selftest"]: sys.exit(selftest())
    sys.exit(__doc__)
