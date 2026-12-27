#!/usr/bin/env python3
"""laws.py: what every program relies on, asked of Darling itself. No application, no Mac. This is what the factory keeps of a solved cause when the repair is thrown away: the question that finds its kind.

  laws.py run STATE PARTS     every law on a Darling (a folder of its parts): LAB/laws/STATE.tsv, one line for each place that breaks one
  laws.py tell STATE [OLD]    how often each law is broken; with OLD, also what became of its broken places
  laws.py cases STATE [N]     the N worst (a crash before an exception before a wrong nothing; the more applications send it, the earlier), as cases with a program that decides: ../cases/laws/

A law has a program in laws/ or in Darling's own tests, and says from which application it was learnt. It has to hold for the whole system, not for the place where it was broken first; else it is a test and belongs
with the repair. Where macOS breaks a law itself, the place is no fault: LAB/laws/macos.tsv, if a Mac was asked, is taken out."""
import collections, json, os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent; LAB = Path(os.environ.get("LAB", "/srv/lab")); OUT = LAB / "laws"; SRC = LAB / "src/next/src/external"; sys.dont_write_bytecode = True
# name: (what holds, learnt from, program (None: written by promise.py; a .py: writes it), seconds)
LAWS = {
    "nil": ("what the headers say about nil holds: a setter that may be given nil takes it, a method that never gives nil doesn't", "Context, Pareto Security (a task without a folder)", None, 400),
    "bare": ("an object that was made and never initialised can be given back", "AutoPkgr (an operation that refused)", HERE / "laws/bare-objects.m", 200),
    "names": ("a name that a library exports is found", "AirDash, KubeTerm, OneXraySE (Flutter's unsorted names)", HERE / "laws/names-are-found.m", 200),
    "strict": ("the system reads only the memory it asked for", "Cra (the loader's list)", SRC / "dyld/tests/dlopen-with-a-strict-allocator.c", 60),
    "twins": ("two public ways to the same picture give the same picture", "Freeplane (a layer drawn upside down)", SRC / "cocotron/tests/quartzcore-layer-twins.m", 200),
    "forgiven": ("what macOS never gives back doesn't go away", "DeSmuME (a short string that nobody held)", "forgiven.py", 60),
    "orphans": ("a part whose owner is gone doesn't name it any more", "EiskaltDC++ (a submenu that was replaced)", "orphans.py", 120)}
ROUGH = {"dies": 0, "hangs": 0, "raises": 1, "goes": 1, "nil": 2}


def ask(law, parts, part="0/1"):
    what, whence, program, seconds = LAWS[law]; at = LAB / "scratch/laws"; at.mkdir(parents=True, exist_ok=True); f = at / f"law-{law}{program.suffix if isinstance(program, Path) else '.m'}"
    writer = isinstance(program, str); f = f.with_suffix(".m") if writer else f
    f.write_text(program.read_text() if program and not writer else subprocess.run([sys.executable, "-B", str(HERE / program), "program", *(["/dev/stdout"] if law == "forgiven" else [])], capture_output=True, text=True, check=True).stdout if writer else subprocess.run([sys.executable, "-B", str(HERE / "promise.py"), "program"], capture_output=True, text=True, check=True).stdout); f.chmod(0o644)
    env = {**os.environ, "FULL": "1", "MACLAB_PASS": "TEST_LINES FULL TEST_ARGS", "MACLAB_PARTS": str(Path(parts).resolve()), "ARCHS": "x86_64", "LIMIT": str(seconds), "LINES_SHOWN": "99999", "TEST_LINES": "99999"}
    out, start = "", 0
    for _ in range(8 if law == "bare" else 1):  # who hangs may take the runner's time with it: go on behind the last place that was told
        out += subprocess.run(["bash", "t.sh", str(f.relative_to(LAB))], cwd=LAB, env={**env, "TEST_ARGS": f"{start} {part}"}, capture_output=True, text=True, errors="replace").stdout + "\n"; told = [int(m[1]) for m in re.finditer(r"\t(\d+)$", out, re.M)]
        if "finished" in out or not told or max(told) < start: break
        start = max(told) + 1
    return out


def broken(law, said):
    """[(place, how)]"""
    out = []; lines = [re.sub(r"^(ok|FAIL)\s+\S+ \([^)]*\) ", "", l).strip() for l in said.split("\n")]
    if law == "nil":
        for p in (l.split("\t") for l in lines):
            if len(p) >= 4 and p[0] in ROUGH: out.append((f"{'+' if p[3].endswith('class') else '-'}[{p[1]} {p[2]}] {p[3].split()[0]}", p[0] + (" " + p[4][:90] if len(p) > 4 and p[4] else "")))
    elif law == "bare":
        for p in (l.split("\t") for l in lines):
            if len(p) >= 3 and p[0] in ("alloc", "release") or p[0].startswith("raises in"): out.append((f"{p[1]}, {p[0].split()[-1]}", ("raises " if "raises" in p[0] else "dies ") + p[2][:80]))
    elif law == "names":
        for p in (l.split("\t") for l in lines):
            if p[0] in ("name", "not open"): out.append((p[1], "nil " + (p[2] if len(p) > 2 else "not open")[:120]))
    elif law == "strict":
        if "FAIL" in said: out.append(("dlopen", "dies reading beyond a block"))
    elif law == "twins":
        out = [(l[:110], "nil differs") for l in lines if re.search(r"(?i)differ|other than|wrong", l) and not re.search(r"(?i)^\d+ of|differ: 0", l)]
    elif law == "forgiven":
        out = [(m[1], "goes " + m[2]) for l in lines if (m := re.match(r"GONE (\+.*): an? (\S+)", l))]
        if "goes: a Planted" not in said or "QUESTION ITSELF" in said: out = []; print("  forgiven: its planted fault wasn't found, so nothing is known")
    elif law == "orphans":
        for p in (l.split("\t") for l in lines):
            if p[0] == "orphan": out.append((" ".join(p[1:3])[:120], "goes " + " ".join(p[3:])[:90]))
    return sorted(set(out))


def run(state, parts):
    OUT.mkdir(exist_ok=True); rows = []; began = time.time()
    jobs = [("bare", f"{k}/3") for k in range(3)] + [(law, "0/1") for law in LAWS if law != "bare"]; said, took, whole = collections.defaultdict(str), collections.Counter(), {}
    def one(job): b = time.time(); s = ask(job[0], parts, job[1]); return job[0], s, time.time() - b
    with ThreadPoolExecutor(int(os.environ.get("WIDE", "3"))) as pool:
        for law, s, t in pool.map(one, jobs): said[law] += s + "\n"; took[law] = max(took[law], t); whole[law] = whole.get(law, True) and ("finished" in s or law in ("strict", "twins"))
    for law in LAWS:
        (OUT / f"{state}-{law}.said").write_text(said[law]); b = broken(law, said[law]); rows += [f"{law}\t{p}\t{h}" for p, h in b]
        print(f"  {law:7} broken in {len(b):5} places, {took[law]:.0f} s{'' if whole[law] else '  NOT FINISHED: ' + said[law].strip()[-120:]}", flush=True)
    (OUT / f"{state}.tsv").write_text("\n".join(rows) + "\n"); print(f"{state}: {len(rows)} places, {time.time() - began:.0f} s, no application, no Mac")


def read(state):
    f = OUT / f"{state}.tsv"; return {(p[0], p[1]): p[2] for l in f.read_text().splitlines() if len(p := l.split("\t")) > 2} if f.exists() else {}


def tell(state, old=None):
    new, was, mac = read(state), read(old) if old else {}, read("macos")
    for law, (what, whence, *_ ) in LAWS.items():
        a = {k for k in new if k[0] == law and k not in mac}; b = {k for k in was if k[0] == law and k not in mac}; hard = sum(not new[k].startswith("nil") for k in a)
        print(f"{law:7} {len(a):5} broken places, {hard} of them end the program or raise" + (f"; {old}: {len(b)}, mended since {len(b - a)}, new {len(a - b)}" if old else "") + f"\n        {what}. Learnt from {whence}")


def cases(state, most=40):
    sent, linked = collections.defaultdict(set), collections.defaultdict(set)
    for f in (LAB / "farm/needs").glob("*.json"):
        d = json.loads(f.read_text())
        for s in d.get("sent", []): sent[s].add(f.stem)
        for names in (*d.get("hard", {}).values(), *d.get("weak", {}).values()):
            for n in names:
                if n.startswith("_OBJC_CLASS_$_"): linked[n[14:]].add(f.stem)
    def users(k):
        if m := re.match(r"[-+]\[(\w+) (\S+)\]", k[1]): return len(sent[m[2]] & linked[m[1]])
        return len(linked[k[1].split(",")[0]]) if k[0] == "bare" else 50 if k[0] == "strict" else 5
    new, mac = read(state), read("macos"); order = sorted((k for k in new if k not in mac), key=lambda k: (ROUGH.get(new[k].split()[0], 2), -users(k), k)); to = HERE.parent / "cases/laws"; to.mkdir(parents=True, exist_ok=True)
    out = [{"law": k[0], "what holds": LAWS[k[0]][0], "broken at": k[1], "how": new[k], "surveyed applications that ask it": users(k), "state": state} for k in order[:most]]
    (to / f"{state}.json").write_text(json.dumps({"decides": f"laws.py run NEW PARTS; laws.py tell NEW {state}: the place is mended and no other is broken", "cases": out}, indent=1, ensure_ascii=False) + "\n")
    for c in out[:most]: print(f"{c['surveyed applications that ask it']:4} apps  {c['law']:6} {c['broken at'][:90]:92} {c['how'][:70]}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["run"] and len(a) == 3: run(a[1], a[2])
    elif a[:1] == ["tell"] and len(a) in (2, 3): tell(*a[1:])
    elif a[:1] == ["cases"] and len(a) in (2, 3): cases(a[1], int(a[2]) if len(a) > 2 else 40)
    else: sys.exit(__doc__)
