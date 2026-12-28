"""drive.py PROGRAM CASES OUTPUT [COMMAND...]: run a generated program over all its cases and go on after each case that ends or stops it.

COMMAND goes before the program (on Linux: darling shell). OUTPUT: case number, result. A crash is "ends (signal or code)", a case that takes
more than six seconds "no end"; what the program said before it ended is in OUTPUT.said. PARTS=n runs n pieces side by side. FROM, TO: only these case numbers."""
import os, signal, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor

program, cases, output, *before = sys.argv[1:]
only = set(filter(None, os.environ.get("CLASSES", "").split(",")))  # CLASSES=NSString,NSURL: only the calls of these
ids = [int(f[0]) for f in (l.rstrip("\n").split("\t", 2) for l in open(cases, encoding="utf-8")) if not only or f[1] in only]
last = max(ids, default=-1) + 1; wanted = set(ids)
SEEN = os.environ.get("GUEST_CASES", cases)  # how the program sees the file


last_words = {}  # case number: the end of what the program wrote to its error output


def piece(span):
    at, end = span
    found, ends = {}, 0
    errors = tempfile.TemporaryFile()
    while at < end:
        errors.seek(0); errors.truncate()
        job = subprocess.Popen([*before, program, SEEN, str(at), str(end)], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=errors, cwd="/")
        open_case, finished = None, False
        try:
            for raw in job.stdout:
                line = raw.decode("utf-8", "replace").rstrip("\n")
                if line.startswith("@") and line[1:].isdigit(): open_case = int(line[1:])
                elif line.startswith("=") and "\t" in line:
                    n, said = line[1:].split("\t", 1)
                    if n.isdigit(): found[int(n)] = said; open_case = None
                elif line == "END": finished = True
        finally:
            code = job.wait()
        if finished and open_case is None: break
        ends += 1
        if open_case is None:
            if not found or max((n for n in found if n < end), default=-1) < at:
                found[at] = f"doesn't start ({code})"; at += 1
                if ends > 30 and all(v.startswith("doesn't start") for v in found.values()): break
                continue
            at = max(n for n in found if n < end) + 1; continue
        # Darling's launcher hands on 128 + signal, a Mac's Python the negative signal
        sign = -code if code < 0 else code - 128 if code > 128 else None
        found[open_case] = "no end" if sign == signal.SIGALRM else f"ends ({signal.Signals(sign).name if sign and sign in set(signal.Signals) else code})"
        errors.seek(0, os.SEEK_END); errors.seek(max(0, errors.tell() - 600)); said = errors.read().decode("utf-8", "replace").strip()
        if said: last_words[open_case] = " | ".join(said.splitlines()[-3:])
        at = open_case + 1
    return found


first, stop = int(os.environ.get("FROM") or 0), min(int(os.environ.get("TO") or last), last)
parts = int(os.environ.get("PARTS") or 1); ids = [i for i in ids if first <= i < stop]; step = max(1, (len(ids) + parts * 4 - 1) // (parts * 4)); step = max(step, 20)
# Pieces of equal size; one never reaches over a gap between classes that nobody asked for.
spans, k = [], 0
while k < len(ids):
    e = k + 1
    while e < len(ids) and e - k < step and ids[e] == ids[e - 1] + 1: e += 1
    spans.append((ids[k], ids[e - 1] + 1)); k = e
begin = time.monotonic(); found = {}
with ThreadPoolExecutor(parts) as pool:
    for some in pool.map(piece, spans): found |= some
with open(output, "w", encoding="utf-8") as f:
    for n in sorted(found): f.write(f"{n}\t{found[n]}\n")
with open(output + ".said", "w", encoding="utf-8") as f:
    for n in sorted(last_words): f.write(f"{n}\t{last_words[n]}\n")
bad = [v for v in found.values() if v.startswith(("ends", "no end", "doesn't"))]
print(f"{len(found)} of {len(ids)} cases, {len(bad)} ended the program, {time.monotonic() - begin:.0f} s", flush=True)
if found and all(v.startswith("doesn't start") for v in found.values()): sys.exit(f"no call was asked, so this says nothing about the answers: {program} doesn't start")
