#!/usr/bin/env python3
"""names.py: what apps asked for by name and were told that there is no such thing, judged without a recording of the app on macOS.

  names.py judge RESULTS...     results of farm runs whose witness has byname.h; every question that this Darling wrongly answers "no", most apps first
  names.py open RESULTS...      the questions that nobody here can judge yet: for a program that asks genuine macOS (ask)
  names.py ask RESULTS...       that program: prints for each open question whether macOS has it

Why it reaches unfamiliar apps: whether macOS has a function, a class, a library is written down in public places. The app itself doesn't have to be known.
Three verdicts. "in the file": the name is in the very file that was asked; the answer is wrong whatever macOS does. "macOS has it": the name is public (objc2's descriptions of the SDK), or some app links it without
asking first, so it is there on every macOS that the app starts on. "nobody knows": often right to be missing (names of the future, of other systems, a transformer's name tried as a class)."""
import collections, glob, json, os, re, sys
from pathlib import Path

LAB = Path(os.environ.get("LAB", "/srv/lab")); SAID = re.compile(r"^WITNESS no (symbol in its library|symbol|library|class|protocol|service|device|value) (.*?) \| asked by (.*?)(?: \| it is in (.*))?$")


def questions(*results):
    out = collections.defaultdict(lambda: collections.defaultdict(set))
    for r in results:
        for f in glob.glob(str(LAB / "farm/results" / r / "*.json")):
            try: d = json.load(open(f))
            except ValueError: continue
            for line in (d.get("log") or "").split("\n"):
                if m := SAID.match(line): out[m[1], m[2]][Path(f).stem].add((m[3], m[4]))
    return out


class Public:
    """What macOS is known to have"""
    def __init__(self):
        self.classes, self.symbols, self.libraries, self.protocols = {}, {}, {}, {}
        facts = LAB / "scratch/shape/facts.json"
        if facts.exists():
            d = json.loads(facts.read_text())
            for kind, to in (("classes", self.classes), ("protocols", self.protocols), ("functions", self.symbols), ("constants", self.symbols), ("statics", self.symbols)):
                for n in d.get(kind) or (): to[n if isinstance(n, str) else n[0]] = "public"
            for m in d.get("methods") or ():  # of the developer's tools, not of macOS: right to be missing
                if m[5] in ("XCTest", "XCUIAutomation"): self.classes.pop(m[0], None)
        for f in glob.glob(str(LAB / "farm/needs/*.json")):  # what an app links without asking is there wherever it starts
            d = json.load(open(f)); a = d["token"]
            for lib, names in d.get("hard", {}).items():
                self.libraries.setdefault(lib, f"linked by {a}")
                for n in names:
                    if n.startswith("_OBJC_CLASS_$_"): self.classes.setdefault(n[14:], f"linked by {a}")
                    elif n.startswith("_"): self.symbols.setdefault(n[1:], f"linked by {a}")

    def judge(self, kind, name, askers):
        inside = {w for s in askers.values() for _, w in s if w}
        if inside: return "in the file", ", ".join(sorted(inside))
        if kind.startswith("symbol"): why = self.symbols.get(name)
        elif kind == "class": why = self.classes.get(name)
        elif kind == "protocol": why = self.protocols.get(name)
        elif kind == "library": why = self.libraries.get(name) or (self.libraries.get(m[1]) if (m := re.search(r"/([^/]+)\.framework/", name)) else None)
        else: why = None
        return ("macOS has it", why) if why else ("nobody knows", "")


def told(kind, results):
    known, rows = Public(), []
    for (what, name), askers in questions(*results).items():
        verdict, why = known.judge(what, name, askers)
        if (verdict == "nobody knows") == (kind == "open"): rows.append((verdict != "in the file", -len(askers), what, name, askers, verdict, why))
    rows.sort(key=lambda r: r[:4]); return rows


def show(kind, *results):
    rows = told(kind, results); print(len(rows), "questions", "that nobody here can judge" if kind == "open" else "wrongly answered with no")
    for _, n, what, name, askers, verdict, why in rows: print(f"{-n:3} apps  {what} {name[:90]}  [{verdict}{': ' + why if why else ''}]  {', '.join(sorted(askers))[:60]}; asked by {sorted(x[0] for s in askers.values() for x in s)[0][:50]}")


def ask(*results):
    kinds = collections.defaultdict(list)
    for r in told("open", results): kinds[r[2].split(" ")[0]].append(r[3])
    c = lambda s: '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'; table = lambda k: ", ".join(c(n) for n in kinds[k] if "\n" not in n) or '""'
    print("// Asks genuine macOS which of these names it has: Darling said no, and nobody could judge that. Made by factory-next/intelligence/names.py.\n#import <AppKit/AppKit.h>\n#import <objc/runtime.h>\n#include <dlfcn.h>\n#include <sys/sysctl.h>\n#include <servers/bootstrap.h>\n#include <stdio.h>\nint main(void) { @autoreleasepool { [NSApplication sharedApplication]; int v[64]; size_t s; mach_port_t p;")
    for k, test in (("symbol", "dlsym(RTLD_DEFAULT, *n) != NULL"), ("library", "dlopen(*n, RTLD_LAZY) != NULL"), ("class", "objc_lookUpClass(*n) != nil"), ("protocol", "objc_getProtocol(*n) != nil"), ("service", "bootstrap_look_up(bootstrap_port, *n, &p) == 0"), ("value", "(s = sizeof v, sysctlbyname(*n, v, &s, NULL, 0) == 0)")):
        print(f'    {{ const char *names[] = {{{table(k)}, NULL}}; for (const char **n = names; *n; n++) if (**n) printf("{k}\\t%s\\t%s\\n", *n, {test} ? "yes" : "no"); }}')
    print("} return 0; }")


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("judge", "open", "ask"): sys.exit(__doc__)
    ask(*sys.argv[2:]) if sys.argv[1] == "ask" else show(*sys.argv[1:])
