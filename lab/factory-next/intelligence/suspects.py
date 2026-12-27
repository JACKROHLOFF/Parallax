#!/usr/bin/env python3
"""suspects.py: what did the system refuse this app before it stopped? Rung 2 of the ladder (ONE-FACTORY.md). No Mac, no knowledge of any application.

  suspects.py run FOLDER/APP     the refusals of a run (LAB/farm/results, recorded with SEAM=20), the likeliest cause first, each with the place in Darling that gave it
  suspects.py here FOLDER...     what working applications are refused on this Darling and live: LAB/suspects-here.json. Without it nothing is weighed against them
  suspects.py exam FOLDER        exam.tsv: solved causes; the rank of the file that was changed in the end

An app that ends itself does so because of something it was told, and the place that told it stands on no stack. Heard are: the questions at the border between the app and the system (seam/), names, classes and
values asked for in vain, files, connections and calls of the system refused (mac-suite/suite/byname.h). A refusal weighs as many bits as it is rare: -log2 of the share of applications that get it, on macOS
(norms.json.xz) and among those that work here; and less the longer it was before the end. Two things need no counting: a question that was still being answered when the app died, and a contradiction, the
system saying that a thing isn't there which is ("it is in App").
A suspect is no proof. onward.py proves: it changes that one answer."""
import collections, json, math, os, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; DEV = HERE.parent.parent; sys.path[:0] = [str(HERE), str(HERE.parent / "reconstruction/loop"), str(DEV / "seam")]; sys.dont_write_bytecode = True
import fatal, norms, seam, whence

LAB = Path(os.environ.get("LAB", "/srv/lab")); RESULTS = LAB / "farm/results"; HEARD = LAB / "suspects-here.json"
MINE = re.compile(r"asked by (?:seam|witness\S*|swap|touched)\.dylib"); WAITS = re.compile(r"^(run|sendEvent:|nextEventMatchingMask:.*|performSelector\S*|runModal\S*|perform\S*|makeObjectsPerformSelector\S*|enumerate\S*|autorelease|release|dealloc|load|main|finishLaunching|postNotification\S*)$")
LINE = re.compile(r"^WITNESS (?:refused ([\d.]+) s before: (\w+) (.*?): ([^:|]+?)|no (symbol|class|value|selector|method|resource) (.*?)) \| asked by (\S+)(.*)$")


def lines_of(log): return log.split("[started again]")[0].split("\n")


def refusals(log):
    """[(kind, what, asked by, rest, line number)] of the things asked for in vain, in their order"""
    out = []
    for n, l in enumerate(lines_of(log)):
        if MINE.search(l): continue
        if m := LINE.match(l): out.append((m[2] or m[5], m[3] if m[2] else m[6], m[7], (m[4] or "") + m[8], n))
        elif m := re.search(r"(?i)unimplemented syscall \((\d+)\)", l): out.append(("system call", m[1], "", "not there", n))
        elif m := re.search(r"doesn't have this function yet: (\S+)", l): out.append(("function", m[1], "", "not there", n))
        elif m := re.search(r"([-+])\[(\w+)(?:\(\w+\))? (\S+?)\]: unrecognized selector", l): out.append(("answer", f"{m[1]}[{m[2]} {m[3]}]", "", "nobody answers", n))
    return out


def plain(kind, what): return kind + " " + re.sub(r"[0-9a-fA-F]{6,}|\d+", "N", re.sub(r"/Applications/[^/]+\.app|/Users/tester/Library/(?:Application Support|Preferences|Caches|Containers)/[^/]+", "APP", what))


def here(folders):
    import mill
    apps, heard = 0, collections.Counter(); empties = collections.defaultdict(lambda: [0, 0])
    for r in folders:
        for f in sorted((RESULTS / r).glob("*.json")):
            x = mill.seen(RESULTS / r, f.stem)
            if not x or not x["works"]: continue
            apps += 1; heard.update({plain(k, w) for k, w, *_ in refusals(x["d"].get("log") or "")}); rec = f.with_name(f.stem + ".seam.txt.xz")
            if rec.exists():
                for k, (z, n) in norms.one(rec).items(): empties[k][0] += z / n; empties[k][1] += 1
    HEARD.write_text(json.dumps({"apps": apps, "heard": heard, "empties": empties})); print(f"{apps} working applications, {len(heard)} refusals that one of them lives with, {len(empties)} methods")


class Suspects:
    def __init__(self, without=()):
        self.norms, self.source = norms.Norms(without), whence.Source(); h = json.loads(HEARD.read_text()) if HEARD.exists() else {"apps": 0, "heard": {}, "empties": {}}; self.apps, self.heard, self.empties = h["apps"], h["heard"], h["empties"]; self.files = collections.defaultdict(collections.Counter)
        for k, at in self.source.holds.items():
            if m := re.match(r"[-+]\[(\w+) ", k): self.files[m[1]].update(rel for rel, _ in at)

    def bits(self, key):
        """How surprising it is that this method answers nothing"""
        mac = self.norms.nothing(key); us = self.empties.get(key); share = [mac] if mac else []
        if us and us[1]: share.append(((us[0] + 0.5) / (us[1] + 1), us[1]))
        return -math.log2(max(1e-3, max(s for s, _ in share))) if share else 1.7  # nobody ever asked: a third of what macOS is asked answers nothing

    def rare(self, kind, what): return math.log2((self.apps + 1) / (self.heard.get(plain(kind, what), 0) + 0.5)) if self.apps else 3.0

    def of_method(self, sign, cls, sel, kinds):
        chain = list(kinds.get(cls, [cls])); known = [c for c in self.files if len(c) > 8 and c in cls.split("::")[-1]] if not any(c in self.files for c in chain if c != "NSObject") else []  # a subclass of a library, its parents unknown: NSVisualEffectViewTagged
        chain = [c for c in chain if c != "NSObject"] + sorted(known, key=len, reverse=True)[:1]
        for c in chain:
            if at := self.source.at(f"{sign}[{c} {sel}]"): return [f"{rel}:{n}" for rel, n in at[:1]]
        for c in chain:
            if c in self.files and c != "NSObject": return [self.files[c].most_common(1)[0][0]]
        return []

    def of_library(self, lib):
        """The folder that a library is made in: the part of the source whose name it has"""
        plain_ = re.sub(r"\.[A-Z]?\.?dylib$|\.dylib$|^lib|\.\d.*$", "", lib).rstrip("0123456789.").lower()
        return [f"src/external/{d}/" for d in sorted(p.name for p in (Path(self.source.root) / "src/external").iterdir()) if d.lower() == plain_][:1] if len(plain_) > 2 else []

    def of_name(self, kind, what, by, rest):
        """The place that says "it isn't there" """
        if kind in ("symbol", "function") and "it is in" in rest: return [f"{rel}:{n}" for f in ("ImageLoaderMachO::findExportedSymbol", "ImageLoaderMachOClassic::findShallowExportedSymbol", "ImageLoaderMachOCompressed::findShallowExportedSymbol") for rel, n in self.source.at(f)[:1]]  # the loader looks a name up there
        if m := re.search(r"\| in (?:([-+])\[(\w+)(?:\(\w+\))? (\S+)\]|(\S+))\s*$", rest):  # the system's own function that wanted it
            if at := (self.of_method(m[1], m[2], m[3], {}) if m[2] else [f"{rel}:{n}" for rel, n in self.source.at(m[4])[:1]]): return at
        if kind == "system call": return ["src/external/xnu/darling/src/libsystem_kernel/emulation/src/xnu_syscall/bsd/bsd_syscall_table.c"]
        if kind == "answer": m = re.match(r"([-+])\[(\w+) (.*)\]", what); return self.of_method(m[1], m[2], m[3], {}) or [f"absent:{m[2]}"]
        if kind in ("symbol", "class", "function"): return [f"absent:{what}"]
        return self.of_library(by)

    def find(self, d, rec=None):
        """[(bits, what, answered, how long before the end, [places])]"""
        out = []; log = d.get("log") or ""; asked = refusals(log); last = len(lines_of(log)); end = d.get("code") not in (None, 0) or "WITNESS fault signal" in log
        first = {}
        for k, (kind, what, by, rest, n) in enumerate(asked): first.setdefault((kind, what), []).append((k, by, rest, n))
        for (kind, what), some in first.items():
            k, by, rest, n = some[-1]; weight = self.rare(kind, what); near = 1 / (1 + (0.05 if "it is in" in rest else 0.25) * math.log2(1 + len(asked) - 1 - k)); sure = 9 if "it is in" in rest else 7 if kind in ("system call", "function", "answer") else 0  # a contradiction is wrong whenever it was said
            if kind == "class" and re.match(r"^(NS\w*TaggedPointer|_?CF\w|__)", what): weight *= 0.3  # asked by everybody's runtime
            out.append(((weight + sure) * near, f"{kind} {what[:150]}", rest.strip(" |") or "not there", f"asked by {by}" if by else "", self.of_name(kind, what, by, rest)))
        if rec and Path(rec).exists():
            r = seam.Record(rec); calls = fatal.last_run(r, rec); open_ = 0; seen = set()
            for back, c in enumerate(reversed(calls[-3000:])):
                if c.kind != "m": continue
                sign = "+" if "+" in c.who[:7] else "-"; cls = c.who.replace("super ", "").lstrip("+"); key = ("+" if sign == "+" else "") + r.public(cls) + " " + c.name; near = 1 / (1 + 0.35 * math.log2(1 + back))
                if c.back is None and "no such method" not in c.values:
                    if end and open_ < 4 and not WAITS.match(c.name): out.append(((10 - 2 * open_) * (1 if back < 40 else 0.5), str(c)[:170], "was still being answered", f"{back} questions before the end", self.of_method(sign, cls, c.name, r.kinds))); open_ += 1
                    continue
                nothing = "no such method" in c.values or c.back and c.back[0] in fatal.EMPTY
                if not nothing or (key, tuple(c.values)) in seen: continue
                seen.add((key, tuple(c.values))); weight = 9 if "no such method" in c.values else self.bits(key)
                if weight * near >= 0.8: out.append((weight * near, str(c)[:170], "no such method" if "no such method" in c.values else fatal.told(c)[:60], f"{back} questions before the end", self.of_method(sign, cls, c.name, r.kinds) or ([f"absent:{cls}"] if "no such method" in c.values else [])))
        return sorted(((round(b, 1), *x) for b, *x in out), key=lambda x: -x[0])


def of(folder, app): f = RESULTS / folder / f"{app}.json"; return json.loads(f.read_text()), f.with_name(f"{app}.seam.txt.xz")


def exam(folder, others=()):
    s = Suspects(); by = collections.defaultdict(list)
    for l in (HERE / "exam.tsv").read_text().splitlines():
        if not l or l.startswith("#"): continue
        cause, app, _, right = l.split("\t")
        try: d, rec = of(folder, app)
        except OSError: continue
        found = s.find(d, rec); files = list(dict.fromkeys(re.sub(r":\d+$", "", p) for x in found for p in x[4])); rank = next((k for k, x in enumerate(files, 1) if re.search(right, x)), None); by[cause].append(rank)
        print(f"  {cause:21} {app:21} {'rank ' + str(rank) if rank else 'not named':10} of {len(files):3}  first: {found[0][0] if found else ''} {found[0][1][:95] if found else '-'} -> {found[0][2][:30] if found else ''}")
    for n in (1, 5, 10): print(f"among the first {n:2}: {sum(all(r and r <= n for r in v) for v in by.values())} of {len(by)} causes in every application, {sum(any(r and r <= n for r in v) for v in by.values())} in one of them")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["here"] and len(a) > 1: here(a[1:])
    elif a[:1] == ["exam"] and len(a) == 2: exam(a[1])
    elif a[:1] == ["run"] and len(a) == 2:
        for b, what, answer, when, at in Suspects().find(*of(*a[1].split("/")))[:14]: print(f"{b:5}  {what}\n         {answer}  | {when} | {' '.join(at) or 'the application or a library that it brings'}")
    else: sys.exit(__doc__)
