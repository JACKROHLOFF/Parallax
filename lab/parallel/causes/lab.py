"""lab.py: the recorded calls of macOS (compat/calls) played on the changed copy of Darling (sites.py), thousands at a time. A trial is (site, how, argument, call): one call in a child process of its own with one site switched on.
About 1,700 trials a second for Foundation and 600 for AppKit on 4 processors. Used by causes.py and engine.py; in env.sh's setting."""
import collections, glob, json, lzma, os, re, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent; PAR = HERE.parent; BARE = PAR / "bare"; CALLS = PAR.parent / "compat/calls"
TREE, WORK = os.environ["TREE"], os.environ["WORK"]; CZ = Path(os.environ.get("CZ", WORK + "/cz")); FAST = Path(os.environ.get("CZ_FAST", "/dev/shm/cz")); FAST.mkdir(exist_ok=True)
_code = (CALLS / "against.py").read_text(); _argv, sys.argv = sys.argv, ["against.py", "foundation", "-", "-"]; sys.path.insert(0, str(CALLS)); _a = {"__file__": str(CALLS / "against.py"), "__name__": "x"}; exec(_code[:_code.index("mac, dar = ")], _a); sys.argv = _argv
clean, load, odd, demand = (_a[k] for k in ("clean", "load", "odd", "demand"))


class Case:
    __slots__ = ("n", "cls", "sign", "sel", "receiver", "args", "mac", "ours", "texts", "odd")

    def __init__(self, f): self.n, self.cls, self.sign, self.sel, self.receiver, self.args = int(f[0]), f[1], f[2], f[3], f[4], f[5:]
    method = property(lambda s: (s.cls, s.sign + s.sel))


def parts(answer):
    """What a call without an answer changed: key -> value"""
    return dict(p.split("=", 1) if "=" in p else (p, "") for p in re.split(r"; (?=\w+=)", answer[5:]) if p) if answer.startswith("void ") else None


class Lab:
    def __init__(self, group, build=True):
        self.group, w = group, Path(WORK, "calls"); self.count = 0; self.seconds = 0.0
        self.cases = {}
        for l in open(w / f"{group}.cases"): c = Case(l.rstrip("\n").split("\t")); self.cases[c.n] = c
        # Only the part of macOS's answers that the evaluation guard has released for work (eval/lib.py): the engine never sees an answer of the others, neither to find a repair nor to throw one out. ALL=1 is for counting only.
        sys.path.insert(0, str(PAR / "eval")); import lib; self.open = set(self.cases) if os.environ.get("ALL") else {n for n, x in lib.calls(group).items() if lib.part(x) == "work"}
        mac = load(os.environ.get("MACOS") or CALLS / f"macos/{group}.tsv.xz"); sys.path.insert(0, str(CALLS)); from pools import ARGUMENTS; from generate import APPKIT_ONLY
        kinds = [k for k in ARGUMENTS if group != "foundation" or not APPKIT_ONLY.search(k + " " + " ".join(ARGUMENTS[k][:1]))]; values = [[v for v in ARGUMENTS[k] if group != "foundation" or not APPKIT_ONLY.search(v)] for k in kinds]
        fine = [l.split("\t")[0] for l in open(CALLS / "fine.tsv") if l.strip() and l[0] != "#"]; import fnmatch
        for c in self.cases.values():
            c.mac = clean(mac.get(str(c.n))) if c.n in self.open else None; c.ours = None; c.texts = [values[int(a)][int(b)] if (a := x.split(":")[0]) and (b := x.split(":")[1]) else x for x in c.args]; c.odd = any(odd(t) for t in c.texts)
            if c.mac is not None and any(fnmatch.fnmatch(f"{c.cls} {c.sign}{c.sel}", f) for f in fine): c.mac = None
        self.kinds = kinds
        if build: self.link()

    def link(self):
        """The program, with the changed objects in place of Darling's."""
        g = self.group; src = CZ / f"{g}.m"; o = CZ / f"{g}.o"
        text = f'#define main calls_main\n#include "{WORK}/calls/{g}.m"\n#undef main\n#include "{HERE}/cz.h"\n#include "{HERE}/cz.m"\n'
        if not o.exists() or o.stat().st_mtime < max((HERE / x).stat().st_mtime for x in ("cz.h", "cz.m")): src.write_text(text); subprocess.run([BARE / "guest.sh", src, o, *(["-DLAB_APPKIT"] if g == "appkit" else [])], check=True)
        r = subprocess.run([sys.executable, BARE / "world.py", f"/Users/bare/work-calls/cz-{g}", str(o)], capture_output=True, text=True, check=True, env={**os.environ, "LIBS": "base" if g == "foundation" else "app", "PYTHONPATH": str(BARE)}); self.program = r.stdout.strip()
        p = Path(self.program + ".list"); lines = []
        for l in p.read_text().splitlines():
            if l.startswith(WORK + "/obj/"): x = str(CZ) + l[len(WORK):]; l = x if os.path.exists(x) else l
            lines.append(l)
        p.write_text("\n".join(lines) + "\n")

    def play(self, trials, trace=None, limit=1.0, together=1):
        """trials: list of (site, how, argument, case number). Gives the answers in the same order. together: so many calls with the same switch may share a process (faster; what matters is asked again alone)."""
        t0 = time.time(); batch, out = FAST / f"{self.group}.{os.getpid()}.batch", FAST / f"{self.group}.{os.getpid()}.out"; out.unlink(missing_ok=True); shares = int(os.environ.get("SHARES", os.cpu_count()))
        # the same call only one after the other within a share would not matter; spread the slow ones
        with open(batch, "w") as f: f.writelines(f"{i}\t{s}\t{h}\t{a}\t{n}\n" for i, (s, h, a, n) in (sorted(enumerate(trials), key=lambda x: x[1][:3]) if together > 1 else enumerate(trials)))
        env = {**os.environ, "HOME": "/Users/bare", "CZ_LIMIT": str(limit), "CZ_TOGETHER": str(together)}
        # each share has the guest's disk for itself, as it was: a layer over it that is thrown away
        disk = FAST / f"disk-{os.getpid()}"; script = 'mkdir -p "$D/u" "$D/w" && mount -t overlay overlay -o "lowerdir=$R,upperdir=$D/u,workdir=$D/w" "$R" && exec "$@"'
        jobs = [subprocess.Popen(["unshare", "-m", "sh", "-c", script, "sh", self.program, str(batch), str(out), f"{WORK}/calls/{self.group}.cases", str(s), str(shares), trace or ""], env={**env, "D": f"{disk}/{s}", "R": WORK + "/root"}, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd="/") for s in range(shares)]
        for j in jobs: j.wait()
        subprocess.run(["rm", "-rf", str(disk)])
        answers = [None] * len(trials)
        if out.exists():
            for l in open(out, encoding="utf-8", errors="replace"):
                f = l.rstrip("\n").split("\t", 2)
                if len(f) == 3 and f[0].isdigit(): answers[int(f[0])] = clean(f[2])
        out.unlink(missing_ok=True); batch.unlink(missing_ok=True); self.count += len(trials); self.seconds += time.time() - t0
        return answers

    def baseline(self, again=False):
        """What the changed copy answers with nothing switched on, twice; calls that don't always say the same or take long are left out."""
        keep = CZ / f"{self.group}.base.json"; newest = max(p.stat().st_mtime for p in [Path(self.program + ".list"), CZ / f"{self.group}.o", *CZ.glob("obj/*")])
        if keep.exists() and not again and keep.stat().st_mtime > newest: a, b = json.load(open(keep))
        else:
            ids = sorted(self.cases); a = self.play([(0, 0, "-", n) for n in ids]); b = self.play([(0, 0, "-", n) for n in ids[::-1]])[::-1]; json.dump([a, b], open(keep, "w"))
        self.steady = set()
        for n, x, y in zip(sorted(self.cases), a, b):
            self.cases[n].ours = x
            if x == y and x is not None and x != "no end": self.steady.add(n)
        self.right = {n for n in self.steady if self.cases[n].mac is not None and self.cases[n].mac == self.cases[n].ours}
        self.wrong = {n for n in self.steady if self.cases[n].mac is not None and self.cases[n].mac != self.cases[n].ours and not self.cases[n].odd}
        return self


def sites():
    """number -> (kind, file, class, method, start, end, type, left, text)"""
    out = {}
    for p in glob.glob(f"{CZ}/sites.tsv.d/*.tsv"):
        for l in open(p, encoding="utf-8", errors="replace"):
            f = l.rstrip("\n").split("\t")
            if len(f) == 10: out[int(f[0])] = (f[1], f[2], f[3], f[4], int(f[5]), int(f[6]), f[7], f[8], f[9])
    return out
