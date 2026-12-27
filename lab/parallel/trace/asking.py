#!/usr/bin/env python3
"""asking.py GROUP: all recorded calls of macOS (foundation, appkit) asked of Darling's code here, as bare/calls.sh does, but without its long tail: calls that never end get a process each and don't hold up the others. 15 s for both groups on 4 processors.
The pieces are always the same (whole classes, 300 calls and more; PIECE=1 cuts at every class and shows what depends on the classes before it), so that a call has the same neighbours in every run and what differs between two runs is the code. WORK/calls/GROUP.tsv; then compat/calls/against.py's count.
ask(group, numbers): the answers to some of them."""
import os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent; BARE = HERE.parent / "bare"; CALLS = HERE.parents[1] / "compat/calls"; WORK = os.environ["WORK"]; SIZE = int(os.environ.get("PIECE", 300))


def ask(group, numbers, prefix="", whole_pieces=False, jobs=None):
    """{number: answer as it was printed}. whole_pieces: with all the calls that stand before them in their piece."""
    w = Path(WORK, "calls"); slow_list = w / f"{group}.slow"; slow = {int(x) for x in slow_list.read_text().split()} if slow_list.exists() else set(); pieces, asked = {}, set(numbers); lines, home, count, cut, last = {}, {}, 0, 0, None
    for l in open(w / f"{group}.cases", encoding="utf-8"):
        n, cls, _ = l.split("\t", 2); n = int(n); count += 1
        if cls != last and count > SIZE: cut += 1; count = 0  # never inside a class: some calls set what others of the class answer
        home[n], last = cut, cls
        if n in asked or whole_pieces: lines[n] = l
    for n in sorted(asked):
        if n in slow: pieces[n, 0] = [n]
        else: pieces.setdefault((home[n], 1), []).append(n)
    if whole_pieces: pieces = {k: v if not k[1] else [x for x in sorted(lines) if home[x] == k[0] and x <= max(v) and x not in slow] for k, v in pieces.items()}
    else:  # few calls: not a process for each
        some = sorted(n for k, v in pieces.items() if k[1] for n in v)
        if len(some) < 60 * len([k for k in pieces if k[1]]): pieces = {k: v for k, v in pieces.items() if not k[1]}; step = max(25, -(-len(some) // 8)); pieces.update({(i, 2): some[i:i + step] for i in range(0, len(some), step)})
    file = w / f"{group}-ask{prefix}.cases"; wanted = {x for v in pieces.values() for x in v}; file.write_text("".join(lines[n] for n in sorted(wanted)), encoding="utf-8")
    program = subprocess.run([sys.executable, BARE / "world.py", f"/Users/bare/work-calls/ask{prefix}-{group}", w / f"{group}.o"], capture_output=True, text=True, check=True, env={**os.environ, "LIBS": "base" if group == "foundation" else "app", "PYTHONPATH": str(BARE)}).stdout.strip()
    root = w / f"root-ask{prefix}-{group}"; subprocess.run(f"rm -rf '{root}'; cp -a '{WORK}/root' '{root}'; sed -i 's|^root .*|root {root}|' '{program}.list'", shell=True, check=True)
    def piece(left):
        found = {}
        while left:
            job = subprocess.run([program, str(file), str(left[0]), str(left[-1] + 1)], stdin=subprocess.DEVNULL, capture_output=True, cwd="/", env={**os.environ, "HOME": "/Users/bare"}); opened = None
            for l in job.stdout.decode("utf-8", "replace").split("\n"):
                if l[:1] == "@" and l[1:].isdigit(): opened = int(l[1:])
                elif l[:1] == "=" and "\t" in l and l[1:].split("\t")[0].isdigit(): n, s = l[1:].split("\t", 1); found[int(n)] = s; opened = None
                elif l == "END": return found
            if opened is None:  # it ended between two calls, while it tidied up after one: that one's answer stands
                after = [x for x in left if x > max((n for n in found if n in left), default=-1)]
                if len(after) < len(left): left = after; continue
                opened = left[0]
            found[opened] = "no end" if job.returncode == -14 else f"ends ({job.returncode})"; left = [x for x in left if x > opened]
        return found
    out, short, long = {}, [v for k, v in pieces.items() if k[1]], [v for k, v in pieces.items() if not k[1]]
    with ThreadPoolExecutor(jobs or os.cpu_count() + 1) as pool, ThreadPoolExecutor(40) as waiting:
        for r in [*waiting.map(piece, long), *pool.map(piece, short)]: out.update(r)
    return {n: a for n, a in out.items() if n in asked}


if __name__ == "__main__":
    t = time.time(); group = sys.argv[1]; w = Path(WORK, "calls"); numbers = [int(l.split("\t", 1)[0]) for l in open(w / f"{group}.cases", encoding="utf-8")]; out = ask(group, numbers)
    (w / f"{group}.tsv").write_text("".join(f"{n}\t{out[n]}\n" for n in sorted(out)), encoding="utf-8"); (w / f"{group}.slow").write_text("\n".join(str(n) for n in sorted(out) if out[n] == "no end") + "\n")
    print(f"{len(out)} of {len(numbers)} calls, {time.time() - t:.0f} s"); subprocess.run([sys.executable, CALLS / "against.py", group, w / f"{group}.tsv", w / f"{group}.cases"], env={**os.environ, "PYTHONPATH": "", "TOP": os.environ.get("TOP", "0"), **({"MACOS": str(w / f"{group}.macos.tsv")} if (w / f"{group}.macos.tsv").exists() else {})})
