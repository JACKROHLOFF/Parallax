#!/usr/bin/env python3
"""triage.py RESULTS... : for every app that doesn't come through, what is said about it that no app says that does. Needs no recording from macOS and no app that is known.

An app's end has a place and words before it, most of them noise that every app makes. The apps that work on the same Darling are the yardstick for noise: a line that none of them says
is news. Three witnesses are read: Darling itself ("Unimplemented syscall", "Stub called"), the app's own words, and the witness that rides along (questions by name, errors, the fault).
Apps with the same news, or that die at the same place, are put together: one cause, several apps. That is where to look first.

  triage.py s1-v4 s2-v5            the list
  triage.py --app NAME RESULTS...  everything new about one app
Found this way on 26 December 2026, by hand then: Ksnip's only news was "Unimplemented syscall (265)"; AirDash, KubeTerm and OneXraySE died at one place."""
import collections, glob, json, os, re, sys
from pathlib import Path

LAB = Path(os.environ.get("LAB", "/srv/lab"))
NOISE = re.compile(r"^(WITNESS (does|step|ready|state|stall|settle)|dyld: going on without|registers |top of the stack|\s*$)")


def plain(line):
    line = re.sub(r"^\d{4}-\d\d-\d\d [\d:.+]+ (\S+?)\[\d+:\w+\] ", "", line); line = re.sub(r"\[\d+:\d+/[\d.]+:", "[", line); line = re.sub(r"0x[0-9a-fA-F]+|\b[0-9a-f]{8}-[0-9a-f-]{27}\b|\d{2,}(\.\d+)?|(?<=[+ ])[0-9a-f]{6,}\b", "N", line)
    return re.sub(r"\s+", " ", line).strip()[:200]


def ended(d): return d.get("code") not in (None, 0) or not (d.get("windows") or d.get("menu bar only"))


def fault(lines):
    """The place where it died, as libraries and functions, the kernel's and abort's own steps left out"""
    i = next((n for n, x in enumerate(lines) if x.startswith("WITNESS fault signal")), None)
    if i is None: return None
    out = []
    for x in lines[i + 1:i + 24]:
        m = re.match(r"\s*(?:at |top of the stack )?(\S+)\s{1,2}(\S+)\+0x[0-9a-f]+$", x.strip()) if "registers" not in x else None
        if not m or m[1] in ("libsystem_kernel.dylib", "libsystem_c.dylib", "libsystem_pthread.dylib", "libc++abi.dylib") and re.search(r"kill|abort|syscall|terminate|_darling", m[2]): continue
        out.append(f"{m[1]} {m[2][:70]}")
    return " < ".join(out[:4])


def load(folders):
    runs = {}
    for r in folders:
        for f in glob.glob(str(LAB / "farm/results" / r / "*.json")):
            try: d = json.load(open(f))
            except ValueError: continue
            if isinstance(d, dict) and not d.get("trouble") and not d.get("TROUBLE") and "log" in d: runs[r, Path(f).stem] = d
    return runs


def main():
    args = sys.argv[1:]; only = None
    if args[:1] == ["--app"]: only = args[1]; args = args[2:]
    if not args: sys.exit(__doc__)
    runs = load(args); living = collections.Counter(); news = {}; own = {}
    for (r, a), d in runs.items():
        if not ended(d): living.update({plain(x).replace(a, "APP") for x in (d.get("log") or "").split("\n") if not NOISE.match(x)})
    for (r, a), d in runs.items():
        if not ended(d): continue
        lines = (d.get("log") or "").split("\n"); some = [x for x in dict.fromkeys(plain(x) for x in lines if not NOISE.match(x)) if living[x.replace(a, "APP")] == 0]
        news[a] = (r, d, fault(lines), some)
    same = collections.defaultdict(set)
    for a, (_, _, f, some) in news.items():
        if f: same["dies at " + " < ".join(f.split(" < ")[:2])].add(a)
        for x in some:
            if not re.match(r"(at |WITNESS fault)", x) and " < " not in x[:0]: same["says " + x].add(a)
    if only: r, d, f, some = news[only]; print(only, r, "code", d.get("code"), "windows", len(d.get("windows") or []), "|", f); print("\n".join("  " + x for x in some)); return
    print(f"{len(runs)} runs, {len(news)} apps that don't come through\n\nShared by several of them and by no app that works:")
    for k, s in sorted(same.items(), key=lambda x: -len(x[1])):
        if len(s) > 1: print(f"  {len(s)}  {k[:170]}  | {' '.join(sorted(s))[:120]}")
    print("\nEach one:")
    for a, (r, d, f, some) in sorted(news.items()):
        first = [x for x in some if re.search(r"(?i)unimplemented|not implemented|stub|WITNESS no |is there but|assert|fatal|panic|exception|not found|failed|error|cannot|can't|unable", x)]
        print(f"{a:24} code {str(d.get('code')):4} windows {len(d.get('windows') or [])} {round(d.get('seconds') or 0):4} s  {f or 'no fault'}"); [print("      " + x[:210]) for x in (first or some[-3:])[:5]]


if __name__ == "__main__":
    main()
