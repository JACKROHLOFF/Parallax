#!/usr/bin/env python3
"""dangling.py [SOURCES]: what SwiftUI's source defines and nothing ever refers to: connections that were never made. A part that is written, compiles and is
never called looks finished in every other check. Found that way or by chance so far: the pop-up picker, hits on hosted views, alert buttons, menus that fill themselves.
SOURCES: default LAB/src/darling-work/src/external/OpenSwiftUI/Sources. Prints KIND, how much code hangs on it (lines), NAME, FILE:LINE; largest first.
Only names that aren't public (a public one is for applications), don't override, and don't fulfil a requirement of a protocol that we can see. A name that is used anywhere
under the same spelling counts as used, so what is listed is nearly always real, and what isn't listed may still be dangling. What only
dangling code uses is listed too. Not every line is a fault: methods that AppKit calls through a protocol (menuWillOpen, applicationShouldHandleReopen) and helpers for later are in it."""
import collections, os, re, sys
from pathlib import Path
top = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("LAB", "/srv/lab")) / "src/darling-work/src/external/OpenSwiftUI/Sources"
WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
DEFINE = re.compile(r"^(?P<indent>\s*)(?P<before>(?:@[\w.]+(?:\([^)]*\))?\s+|\b(?:private|fileprivate|internal|package|public|open|final|static|class|override|mutating|nonmutating|nonisolated|indirect|lazy|weak|unowned|dynamic|required|convenience|consuming|borrowing)(?:\(\w+\))?\s+)*)(?P<kind>func|struct|class|enum|actor|protocol|typealias)\s+(?P<name>`?\w+`?)")
strip = lambda text: re.sub(r'"(?:\\.|[^"\\\n])*"', lambda m: '"' + " ".join(re.findall(r"\\\(([^)]*)\)", m[0])) + '"', re.sub(r"//[^\n]*", "", re.sub(r"/\*.*?\*/", lambda m: "\n" * m[0].count("\n"), text, flags=re.S)))

files = {f: strip(f.read_text(errors="replace")).split("\n") for f in sorted(top.rglob("*.swift"))}
rest = collections.Counter(w for f in top.rglob("*") if f.suffix in (".h", ".m", ".mm", ".c", ".cpp", ".inc") for w in WORD.findall(f.read_text(errors="replace")))
defined, required = [], set()  # (kind, name, file, first line, last line)
for f, lines in files.items():
    inside = []  # (indent, protocol?, public extension?)
    for n, line in enumerate(lines):
        if line.strip():
            depth = len(line) - len(line.lstrip())
            while inside and depth <= inside[-1][0] and not line.strip().startswith(("where", "{", ")")): inside.pop()
        m = DEFINE.match(line)
        if not m:
            if re.match(r"\s*(?:@\S+\s+)*public extension", line): inside.append((len(line) - len(line.lstrip()), False, True))
            continue
        kind, name, before, indent = m["kind"], m["name"].strip("`"), m["before"], len(m["indent"])
        attributes = before + (lines[n - 1] if n and lines[n - 1].strip().startswith("@") else "")
        if inside and inside[-1][1]: required.add(name)
        end = n
        if "{" in "".join(lines[n:n + 12]) or kind != "func":
            end = next((k for k in range(n + 1, min(len(lines), n + 3000)) if lines[k].startswith(" " * indent + "}")), n) if not line.rstrip().endswith("}") else n
        if not re.search(r"\b(public|open|override)\b|@objc|_silgen_name|_cdecl|@main|dynamicMember|resultBuilder|_dynamicReplacement", attributes) and not any(e for _, _, e in inside):
            defined.append((kind, name, f, n, end))
        if kind != "func": inside.append((indent, kind == "protocol", False))
known = {"makeCoordinator", "makeBody", "body", "hash", "encode", "makeIterator", "index", "callAsFunction", "buildBlock", "buildExpression", "buildOptional", "buildEither", "buildArray", "buildLimitedAvailability", "buildFinalResult", "buildPartialBlock", "wrappedValue"} | required
uses = {f: [WORD.findall(line) for line in lines] for f, lines in files.items()}
count = rest + collections.Counter(w for lines in uses.values() for line in lines for w in line)
group = collections.defaultdict(list)
for d in defined: group[d[1]].append(d)
extensions = collections.Counter(m[1] for lines in files.values() for line in lines if (m := re.match(r"\s*(?:@\S+\s+)*(?:\w+\s+)*extension (?:\w+\.)*(\w+)", line)))
dead = {}
for step in range(6):  # what only dead code uses is dead too
    new = []
    for name, places in group.items():
        if name in dead or name in known or name.startswith(("_", "makeNSView", "updateNSView", "sizeThatFits")) and name in rest: continue
        own = sum(line.count(name) for kind, _, f, a, b in places for line in uses[f][a:b + 1])  # its definitions, and itself calling itself
        extended = extensions[name]
        if count[name] - own - extended <= 0: new.append(name)
    for name in new:
        dead[name] = step
        for kind, _, f, a, b in group[name]:
            for k in range(a, b + 1): count.subtract(uses[f][k]); uses[f][k] = []
    if not new: break
OTHER = re.compile(r"UIKit|TestsSupport|/iOS/|/watchOS/|/tvOS/|/visionOS/|WatchKit|Preview")  # for other systems, or for tests
rows = [(b - a + 1, kind, name, f.relative_to(top), a + 1, dead[name]) for name in dead for kind, _, f, a, b in group[name] if kind != "typealias" and not OTHER.search(str(f.relative_to(top)))]
for size, kind, name, f, n, step in sorted(rows, key=lambda r: (-r[0], r[2])): print(kind, size, name + (f" (only from dangling code, step {step})" if step else ""), f"{f}:{n}", sep="\t")
print(f"{len(rows)} functions and types, {sum(r[0] for r in rows)} lines of {sum(map(len, files.values()))} hang on nothing", file=sys.stderr)
