#!/usr/bin/env python3
"""targets.py [OLDER-SOURCE]: brings cloud/targets.txt up to date: the finished files of Darling that have to be built because they differ from the unmodified nightly.
To those in the list come the ones that a file goes into which differs between OLDER-SOURCE (or in the environment, OLDER_SOURCE; default: the untouched source before
the newest one in scratch/newsrc, else the newest) and src/darling-work, and the ones that the nightly doesn't have at all (PACKAGE, default builds/all95-lab/darling); what the
build doesn't know any more goes out. The finished libraries that are the same as in the nightly go to devbuild/take.txt, and stable.py lets the build take them from there. Needs a configured devbuild. LEAVE is a pattern
of what isn't built although it changed, but taken from the nightly as well (programs that no test needs). LAB is the lab's folder."""
import os, re, subprocess, sys
from pathlib import Path

LAB = Path(os.environ.get("LAB", "/srv/lab"))
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "mac-suite/tools"))
sys.dont_write_bytecode = True
from changed_parts import Build  # noqa: E402

WIDE = int(os.environ.get("WIDE", 150))


def first_line_only(a, b):
    if not (a.is_file() and b.is_file()):
        return False
    one, two = a.read_bytes(), b.read_bytes()
    return one[:2] == two[:2] == b"#!" and one.partition(b"\n")[2] == two.partition(b"\n")[2]


def main():
    sources = sorted((LAB / "scratch/newsrc").glob("darling-source-*"), key=lambda p: p.lstat().st_mtime)
    given = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("OLDER_SOURCE")
    old = Path(given) if given else sources[-2 if len(sources) > 1 else -1]
    new = LAB / "src/darling-work"
    out = subprocess.run(["diff", "-rqN", "--no-dereference", f"{old.resolve()}/src", f"{new}/src"], capture_output=True, text=True).stdout
    changed = {line.split(" and ", 1)[1].removesuffix(" differ").removeprefix(f"{new}/") for line in out.splitlines() if line.startswith("Files ")}
    # configuring writes its own paths into the first line of scripts: no change
    changed = {f for f in changed if not (first_line_only(old / f, new / f))}
    build = Build(LAB / "devbuild", new)
    # A tool of the build and what is part of every library (the interface compiler, the lowest layer of the system) go into more than a thousand
    # finished files, nearly all of them the same as before in what they do: for such a file only the finished files of its own module count.
    parts, _ = build.parts_of(changed)
    spread = {}
    for file, why in parts.items():
        for f in why:
            spread.setdefault(f, []).append(os.path.relpath(file, build.build))
    listing = {t for f, ends in spread.items() for t in ends if not t.startswith("..") and (len(ends) <= WIDE or t.startswith("/".join(f.split("/")[:3]) + "/"))}
    package = Path(os.environ.get("PACKAGE", LAB / "builds/all95-lab/darling")).resolve() / "opt"
    missing = {}
    for file, places in build.where.items():
        if file.startswith(f"{build.build}/") and not any(os.path.lexists(package / p) for p in places):
            missing[os.path.relpath(file, build.build)] = sorted(places)[0]
    known = {os.path.relpath(o, build.build) if o.startswith("/") else o for o in build.rule_of}
    swift = set((HERE / "targets-swiftui.txt").read_text().split())
    mine = HERE / "targets.txt"
    had = mine.read_text().split()
    keep = [t for t in had if t in known]
    more = sorted((listing | missing.keys()) - set(keep) - swift)
    leave = re.compile(os.environ.get("LEAVE") or "$^")
    more = [t for t in more if t in known and not leave.search(t)]
    keep = [t for t in keep if not leave.search(t)]
    mine.write_text("\n".join(keep + more) + "\n")
    # what is the same as in the nightly isn't built but taken from it (stable.py, take)
    mine_now, taken = set(keep + more) | swift, []
    for file, places in build.where.items():
        name = os.path.relpath(file, build.build)
        if file.startswith(f"{build.build}/") and name not in mine_now:
            for place in sorted(places):
                there = package / place
                if there.is_file() and there.open("rb").read(4) in (b"\xca\xfe\xba\xbe", b"\xcf\xfa\xed\xfe"):
                    taken.append(f"{name}\t{there.resolve()}")
                    break
    (build.build / "take.txt").write_text("\n".join(sorted(taken)) + "\n")
    print(f"{len(changed)} changed files; {len(had)} targets before, {len(had) - len(keep)} gone, {len(more)} new, {sum(t in missing for t in more)} of them not in the nightly at all")
    for t in sorted(set(had) - set(keep)):
        print("  gone:", t)
    for t in more:
        print("  new:", t)


if __name__ == "__main__":
    main()
