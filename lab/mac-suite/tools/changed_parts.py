#!/usr/bin/env python3
"""changed_parts.py BUILD SOURCE CHANGED [--json]: which finished files of Darling (programs, libraries, resources) have to be built again when the files in
the list CHANGED (one path per line, below SOURCE) have changed, and where each is installed. BUILD is a configured Ninja build folder of SOURCE.
A library counts when something is compiled or linked into it that changed, or a header in its own folder; a public header alone, which
half the system includes, doesn't make every library of the system a changed one. recut.py asks the same for each patch (Build.parts_of)."""
import collections, json, os, re, sys
from pathlib import Path


class Build:
    def __init__(self, build, source):
        self.build, self.source = Path(build).resolve(), Path(source).resolve()
        # what goes into what
        self.into, self.rule_of, self.where = collections.defaultdict(set), {}, {}
        text = (self.build / "build.ninja").read_text().replace("$\n", "")
        for m in re.finditer(r"^build ((?:[^:\n$]|\$.)+): (\S+)([^\n]*)", text, re.M):
            outs = [o for o in re.split(r"(?<!\$) ", m[1].replace("$:", ":")) if o and o != "|"]
            ins = [i.replace("$ ", " ").replace("$:", ":") for i in re.split(r"(?<!\$) ", m[3].split("||")[0]) if i and i not in ("|", "|@")]
            for o in outs:
                self.rule_of[o] = m[2]
                if m[2] != "phony":
                    for i in ins:
                        self.into[i].add(o)
        # a source folder that the build reaches through a link is the same folder
        real = {}
        for i in list(self.into):
            if i.startswith(str(self.source)):
                d = os.path.dirname(i); r = real.get(d) or real.setdefault(d, os.path.realpath(d))
                if r != d:
                    self.into[f"{r}/{os.path.basename(i)}"] |= self.into[i]
        # where the finished files go: every cmake_install.cmake says it
        for script in self.build.rglob("cmake_install.cmake"):
            for m in re.finditer(r'file\(INSTALL DESTINATION "([^"]+)" TYPE (\w+)((?: [A-Z_]+)*)(?: RENAME "([^"]+)")? FILES((?:\s+"[^"]+")+)', script.read_text()):
                dest = m[1].replace("${CMAKE_INSTALL_PREFIX}/", "")
                for f in re.findall(r'"([^"]+)"', m[5]):
                    self.where.setdefault(f, set()).add(f"{dest}/{m[4] or Path(f).name}")
        self.beside, self.cache = collections.defaultdict(list), {}  # folder -> the compiled source files in it
        for i in self.into:
            if i.startswith(str(self.source)) and re.search(r"\.(c|cc|cpp|m|mm|s|S|asm|swift)$", i):
                self.beside[os.path.dirname(i)].append(i)

    def finished(self, start):
        """The installed files that a source file ends up in, not going on through a library that others link to."""
        if start in self.cache:
            return self.cache[start]
        seen, todo, found = set(), [start], set()
        while todo:
            x = todo.pop()
            if x in seen:
                continue
            seen.add(x)
            full = x if x.startswith("/") else str(self.build / x)
            if full in self.where:
                found.add(full)
                continue
            # a first pass isn't installed: it is for the others to link to
            if "firstpass" in os.path.basename(x) and "_LINKER_" in self.rule_of.get(x, ""):
                continue
            todo += self.into.get(x, ())
        self.cache[start] = found
        return found

    def parts_of(self, changed):
        """({finished file: the changed files in it}, [changed files that end up in none]) of paths below the source"""
        parts, nothing = {}, []
        for f in sorted(changed):
            full = str(self.source / f); ends = set(self.finished(full))
            if f.endswith((".h", ".hpp", ".inc", ".def", ".cmake", "CMakeLists.txt")) and not ends:
                # a private header: the files beside it
                for c in self.beside[os.path.dirname(full)]:
                    ends |= self.finished(c)
            if not ends:
                nothing.append(f)
            for e in ends:
                parts.setdefault(e, set()).add(f)
        return parts, nothing

    def listing(self, changed, as_they_lie=False):
        """{finished file: where it is installed}, as the package's list has it: what Ninja builds, or the files that are installed as_they_lie in the source"""
        base = str(self.source if as_they_lie else self.build)
        return {os.path.relpath(p, base): sorted(self.where[p])[0] for p in sorted(self.parts_of(changed)[0]) if p.startswith(base + "/")}


def main():
    b = Build(sys.argv[1], sys.argv[2]); changed = {l.strip() for l in open(sys.argv[3]) if l.strip()}
    if "--json" in sys.argv:
        print(json.dumps({**b.listing(changed), **b.listing(changed, True)}, indent=1)); return
    parts, nothing = b.parts_of(changed)
    for p, why in sorted(parts.items()):
        print(os.path.relpath(p, b.build), "->", *sorted(b.where[p]), f"({len(why)})")
    print(len(parts), "finished files;", len(nothing), "changed files end up in none", file=sys.stderr)
    for n in nothing:
        print("  none:", n, file=sys.stderr)


if __name__ == "__main__":
    main()
