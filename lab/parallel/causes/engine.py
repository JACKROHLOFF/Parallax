#!/usr/bin/env python3
"""engine.py foundation|appkit [ROUND]: from switches that heal to repairs that hold, without anyone in between.
Takes CZ/GROUP.switches.tsv (causes.py), writes each switch as a change of the source (edit.py), leaves out what loses right answers, and lets the gate (../eval) judge, best first. What the gate passes is kept; a switch whose answers a kept one heals already is not tried any more.
The order: how many answers a switch heals, times how often switches of its kind have passed the gate so far (learned.json, which every round goes on writing). Everything tried stands in tried.tsv with the gate's words.
KEPT/NN-*.patch are the repairs; MINUTES=20 ends the round; SIDE=3 gates side by side; RULES=raise also takes repairs that only raise macOS's exceptions (they go into their own folder: a program that lives with a 0 today would stop there).
In env.sh's setting, after gate base."""
import difflib, json, math, os, re, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from pathlib import Path
import numpy as np
import edit
from lab import *

GATE = PAR / "eval/gate"; g = sys.argv[1]; name = sys.argv[2] if len(sys.argv) > 2 else "round"; OUT = Path(os.environ.get("OUT", Path.home() / "causes-rounds")) / f"{name}-{g}"; T0 = time.time(); END = T0 + 60 * float(os.environ.get("MINUTES", 20)); SIDE = int(os.environ.get("SIDE", 3))
LEARNED = Path(os.environ.get("LEARNED", HERE / "learned.json")); learned = json.loads(LEARNED.read_text()) if LEARNED.exists() else {}
# not under WORK: the gate lays its own copy over that folder and would not find the patches
for d in ("kept", "raises", "tried"): (OUT / d).mkdir(parents=True, exist_ok=True)


def template(kind, how, arg, type_):
    """What a switch is a case of: the unit that is learned about."""
    if kind == "body": return "body " + ("raise" if "raise " in arg else "guard" if arg.startswith("if ") else "start value" if arg.startswith("post ") and type_ == "init" else "also sets" if arg.startswith("post ") else "does nothing" if arg == "ret" else "constant" if not re.match(r"ret (a\d|self)", arg) else "an argument")
    if kind in ("ret", "set"): return f"{kind} " + (arg.split()[0] if arg.startswith("~") else "constant")
    return f"{kind} {how}" + (f" {type_}" if kind in ("cond", "cmp", "num") else "")


def chance(t): a, b = learned.get(t, [0, 0]); return (a + 1) / (b + 3)


EMPTY = {"void ", "nil", "0", "NULL", '""', "array0()", "dictionary0()", "set0()"}


def hollow(r, ids, C, by_site):
    """A repair that only takes something away heals every call that macOS answers with nothing, whatever the method is for. Such a change is a repair only if it takes away what was too much: some healed answer has to say something,
    or the change keeps the way for the calls that have an effect (then calls with an effect pass the place and stay right)."""
    kind, how, arg = r[7], r[5], r[6]; takes = kind == "stmt" or kind == "body" and arg in ("ret", "ret 0", "ret nil", "ret array", "ret dictionary", "ret set") or kind == "cond" or kind == "ret" and arg in ("nil", "0", "array", "dictionary", "set")
    if not takes or any(C[n].mac not in EMPTY for n in ids): return False
    return kind != "cond" or not any(C[n].mac not in EMPTY for n in by_site.get(int(r[4]), ())[:400])


def learned_by_heart(r, ids, C):
    """A value out of the question: a text or an odd number that stands in the arguments of the very calls it heals."""
    v = r[6].split("s:", 1)[1] if "s:" in r[6] else None
    if v and r[7] != "name" and "raise" not in r[6]: return any(v[:4] in t for n in ids for t in C[n].texts) or len(ids) < 3
    v = re.sub(r"^(ret|post \w+|~\w+) ?", "", r[6]); return bool(re.fullmatch(r"-?[\d.]+", v)) and v not in ("0", "1", "-1") and len({tuple(C[n].args) for n in ids}) < 3


def body_place(raw, a, b, text):
    """Where a value is set at the end of a method: before its last return, or before its closing bracket."""
    t = edit.blank(raw); by = edit.indent(raw, a) + "    "; tail = t[a:b]; returns = [m.start() for m in re.finditer(rb"\breturn\b", tail)]
    if len(returns) > 1 or returns and tail[returns[0]:].count(b";") != 1: return None
    if returns: at = raw.rfind(b"\n", 0, a + returns[0]) + 1
    else: at = raw.rfind(b"\n", 0, b - 1) + 1
    return at, at, f"{by}{text}\n"


def patch(row, table):
    healed, lost, methods, classes, s, how, arg, kind, file, cls, method, text, calls_, lost_ = row; site = table[int(s)]; path = Path(TREE, "src", file); raw = path.read_bytes(); edits = edit.render(raw, site, int(how), arg)
    if not edits: return None
    if edits[0][0] == "end": edits = [body_place(raw, site[4], site[5], edits[0][2])]
    if not edits[0]: return None
    new = edit.apply(raw, edits)
    if new is None or new == raw: return None
    a, b = (x.decode("utf8", "surrogateescape").splitlines(True) for x in (raw, new)); return "".join(difflib.unified_diff(a, b, "a/src/" + file, "b/src/" + file))


def judge(p):
    t = time.time(); r = subprocess.run([str(GATE), str(p)], capture_output=True, text=True, errors="replace", env=os.environ)
    try: v = json.loads(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError): v = {"verdict": "error", "reasons": (r.stderr or r.stdout)[-300:]}
    v["took"] = round(time.time() - t, 1); return v


if __name__ == "__main__":
    table = sites(); rows = [l.rstrip("\n").split("\t") for l in open(CZ / f"{g}.switches.tsv", encoding="utf-8", errors="replace")]; ready = []; dropped = collections.Counter(); seen = set()
    lab = Lab(g).baseline(); C = lab.cases; z = dict(np.load(CZ / f"{g}.reach.npz")); by_right = collections.defaultdict(list); wanted_ = np.array(sorted({int(r[4]) for r in rows}), np.uint32)
    for i, n in enumerate(z["ids"]):
        if int(n) in lab.right:
            for x in np.intersect1d(z["sites"][z["at"][i]:z["at"][i + 1]], wanted_): by_right[int(x)].append(int(n))
    for r in rows:
        if r[6] == "*" or int(r[1]): dropped["loses right answers" if r[6] != "*" else "only macOS's own value helps"] += 1; continue
        ids = frozenset(map(int, r[12].split()))
        if hollow(r, ids, C, by_right): dropped["only takes something away"] += 1; continue
        if learned_by_heart(r, ids, C): dropped["a value out of the question"] += 1; continue
        try: p = patch(r, table)
        except Exception as e: dropped[f"no clean change: {type(e).__name__}"] += 1; continue
        if p is None: dropped["no clean change"] += 1; continue
        if p in seen: dropped["the same change twice"] += 1; continue
        seen.add(p); t = template(r[7], r[5], r[6], "init" if r[10].startswith("-init") else r[7] in ("cond", "cmp", "num") and table[int(r[4])][6] or ""); ready.append((ids, t, r, p))
    print(f"{len(rows)} switches, {len(ready)} to try; left out: {dict(dropped)}", flush=True)
    log = open(OUT / "tried.tsv", "a"); healed = set(); kept = []; busy = {}; tried = collections.Counter(); spent = 0; files = set()

    def worth(x):
        ids, t, r, p = x; new = ids - healed; methods = len({C[n].method for n in new}); return len(new) * chance(t) * (1 + .5 * math.log2(max(methods, 1))) * (.3 if t == "body raise" and os.environ.get("RULES") != "raise" else 1)
    with ThreadPoolExecutor(SIDE) as pool:
        while time.time() < END or busy:
            ready = [x for x in ready if x[0] - healed]; now = {frozenset(x[0]) for x, _ in busy.values()}
            free = [x for x in ready if not any(x[0] & y for y in now)] if time.time() < END else []
            while free and len(busy) < SIDE:
                x = max(free, key=worth); ready.remove(x); free = [y for y in free if y is not x and not (y[0] & x[0])]; n = sum(tried.values()) + len(busy) + 1; p = OUT / "tried" / f"{n:04}.patch"; p.write_text(x[3], errors="surrogateescape"); busy[pool.submit(judge, p)] = (x, p)
            if not busy: break
            for f in wait(busy, return_when=FIRST_COMPLETED)[0]:
                (ids, t, r, p), at = busy.pop(f); v = f.result(); verdict = v.get("verdict"); tried[verdict] += 1; spent += v["took"]; a = learned.setdefault(t, [0, 0]); a[1] += verdict != "error"; good = verdict in ("pass", "read")
                answers = v.get("answers", {}); short = json.dumps({k: x for k, x in v.items() if k not in ("work_won", "work_lost")}, ensure_ascii=False)
                print("\t".join([time.strftime("%H:%M:%S"), verdict, t, r[0], r[8].split("/")[-1], f"{r[10]} {r[9]}", r[5], r[6], at.name, short]), file=log, flush=True)
                if good:
                    a[0] += 1; healed |= ids; kept.append((ids, t, r, p, v)); calls_ = sorted({" ".join(C[n].method) for n in ids}); where = f"{r[10][:1]}[{r[9]} {r[10][1:]}]" if r[9] else r[10]
                    head = f"{where}: {t}\n\nCause, found by trying: with {'the condition held ' + ('true' if r[5] == '1' else 'false') if r[7] == 'cond' else 'this one place changed'} ({r[7]} `{r[11].strip()}`{', ' + r[6] if r[6] != '-' else ''}) {len(ids)} recorded answers of macOS 27.3.1 come out right and none is lost.\n" \
                           f"Methods: {', '.join(calls_[:12])}{' ...' if len(calls_) > 12 else ''}\nEvidence: light test. Gate: {verdict}, {short[:1500]}\nWritten by causes/engine.py, {name}.\n\n"
                    folder = "raises" if t == "body raise" else "kept"; slug = re.sub(r"\W+", "-", f"{r[9]}-{r[10]}").strip("-").lower()[:60]; (OUT / folder / f"{len(kept):03}-{slug}.patch").write_text(head + p, errors="surrogateescape")
                    print(f"{time.time() - T0:5.0f} s  {verdict:5} +{len(ids):3}  {t}: {where} {r[11][:60]} {r[6]}", flush=True)
                LEARNED.write_text(json.dumps(learned, indent=0, sort_keys=True))
    print(f"{sum(tried.values())} tried in {time.time() - T0:.0f} s ({spent:.0f} s of gates): {dict(tried)}; {len(kept)} kept, {len(healed)} answers of the work part")
