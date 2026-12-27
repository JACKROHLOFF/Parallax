#!/usr/bin/env python3
"""armcheck.py [FILE...]: does what we changed also compile for the other processor? The lab builds for its own only (new.sh configure). Takes the build's own commands of each
C, Objective-C and C++ file that differs from Darling's (or of the FILEs, below src/darling-work), sets the other processor and lets the compiler only read them: a second or two a file.
Files that belong to one processor are left out. Needs a configured devbuild and what it generated. JOBS at a time."""
import concurrent.futures, os, re, subprocess, sys
from pathlib import Path

LAB = Path(os.environ.get("LAB", "/srv/lab"))
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "mac-suite/tools"))
from changed_parts import Build  # noqa: E402

KINDS = (".c", ".cc", ".cpp", ".m", ".mm")
MINE, OTHER = ("x86_64", "arm64") if os.uname().machine == "x86_64" else ("arm64", "x86_64")


def check(job):
    name, command = job
    command = command.split(" && ")[-1]
    command = re.sub(rf"-arch {MINE}\b", f"-arch {OTHER}", command).replace(f"{MINE}-apple", f"{OTHER}-apple")
    command = re.sub(r" -MD -MT \S+ -MF \S+| -o \S+| -O[0-3s]\b| -m(?:sse|avx|fpu|cx)\S*", "", command) + " -fsyntax-only -Qunused-arguments"
    r = subprocess.run(["bash", "-c", command], cwd=LAB / "devbuild", capture_output=True, text=True, errors="replace")
    return name, r.returncode, "\n".join(line for line in r.stderr.splitlines() if " error: " in line)[:1500]


def main():
    tree, build = LAB / "src/darling-work", None
    names = [n for n in sys.argv[1:]]
    if not names:
        old = max((LAB / "scratch/newsrc").glob("darling-source-*"), key=lambda p: p.lstat().st_mtime).resolve()
        out = subprocess.run(["diff", "-rqN", "--no-dereference", f"{old}/src", f"{tree}/src"], capture_output=True, text=True).stdout
        names = [line.split(" and ", 1)[1].removesuffix(" differ").removeprefix(f"{tree}/") for line in out.splitlines() if line.startswith("Files ")]
    names = [n for n in names if n.endswith(KINDS) and not re.search(r"x86_64|i386|i486|/tests?/|/ppc|arm64", n)]
    build = Build(LAB / "devbuild", tree)
    objects = {}
    for n in names:
        o = sorted(x for x in build.into.get(f"{(tree / n).resolve()}", ()) | build.into.get(f"{tree.resolve()}/{n}", ()) if x.endswith(".o") and "x86" not in x)
        if o:
            objects[o[0]] = n
    ninja = next(iter(sorted(Path("/nix/store").glob("*-ninja-1*/bin/ninja"))), "ninja")
    jobs = []
    for o, n in objects.items():
        r = subprocess.run([str(ninja), "-C", str(LAB / "devbuild"), "-t", "commands", "-s", o], capture_output=True, text=True) if len(objects) < 4 else None
        if r:
            jobs.append((n, r.stdout.strip().splitlines()[-1]))
    if not jobs and objects:  # all at once: each call of Ninja reads the whole build file
        r = subprocess.run([str(ninja), "-C", str(LAB / "devbuild"), "-t", "commands", *objects], capture_output=True, text=True)
        want = {o: n for o, n in objects.items()}
        for line in r.stdout.splitlines():
            m = re.search(r" -o (\S+\.o)\b", line)
            if m and m[1] in want:
                jobs.append((want.pop(m[1]), line))
    bad = 0
    with concurrent.futures.ThreadPoolExecutor(int(os.environ.get("JOBS", "4"))) as pool:
        for name, code, errors in pool.map(check, jobs):
            if code:
                bad += 1
                print(f"{name}\n{errors}\n")
    print(f"{len(jobs)} files read for {OTHER}, {bad} with errors; {len(names) - len(objects)} aren't compiled at all")
    sys.exit(bad != 0)


main()
