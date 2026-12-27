#!/usr/bin/env python3
"""steady.py A B [NEW...]: is a difference between two Darlings more than luck, app by app?

A and B are two runs of the SAME Darling, NEW are runs of others (folders in LAB/farm/results, unpacked from farm/results/TAG.tar.xz). Functions that do nothing on macOS either and those in the system's own panels are left out and counted apart.

Prints: which apps make the noise (functions that flip between A and B); what each NEW gained and lost among the functions that came out alike in A and B, by app; and how many losses are roots and how many only lie behind one.
Not said: whether macOS itself is steady in these functions (farm/results/mac-again-1 has three apps), nor whether "same" is right (functions.py asks for 80 % of the facts)."""
import collections, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[2] / "farm")]; sys.dont_write_bytecode = True
import functions

GATED = {"behind another", "not reached"}


def run(tag):
    """{(app, function): verdict}, how many do nothing on macOS either"""
    _, lines, _ = functions.table(tag, ()); quiet = 0; out = {}
    for app, some in lines.items():
        for l in some:
            if l.get("panel"): continue
            if l["verdict"] == "quiet on macOS": quiet += 1
            else: out[app, l["name"]] = l["verdict"]
    return out, quiet


by_app = lambda keys: ", ".join(f"{a} {n}" for a, n in collections.Counter(a for a, _ in keys).most_common()) or "none"
same = lambda r, k: r.get(k) == "same"


def main(a, b, *new):
    (A, qa), (B, qb) = run(a), run(b); both = set(A) & set(B)
    flips = {k for k in both if same(A, k) != same(B, k)}; noisy = {x for x, n in collections.Counter(x for x, _ in flips).items() if n >= 10}
    score = lambda r, out=(): f"{sum(v == 'same' for k, v in r.items() if k[0] not in out)} of {sum(k[0] not in out for k in r)}"
    print(f"the same Darling twice: {score(A)} and {score(B)} ({qa} and {qb} more do nothing on macOS either)\n  {len(flips)} of {len(both)} flip: {by_app(flips)}")
    if noisy: print(f"  without {', '.join(sorted(noisy))}: {score(A, noisy)} and {score(B, noisy)}")
    lost = {k for k in both if not same(A, k) and not same(B, k)}; roots = {k for k in lost if A[k] not in GATED}
    print(f"lost twice: {len(lost)}, of them {len(roots)} roots in {len({x for x, _ in roots})} apps; {len(lost) - len(roots)} lie behind another or weren't reached")
    for tag in new:
        N, q = run(tag); known = both & set(N) - flips
        won, gone = {k for k in known if same(N, k) and not same(A, k)}, {k for k in known if same(A, k) and not same(N, k)}
        print(f"\n{tag}: {score(N)} ({q} quiet); without {', '.join(sorted(noisy)) or 'nobody'}: {score(N, noisy)}\n  won among the steady ones {len(won)}: {by_app(won)}\n  lost {len(gone)}: {by_app(gone)}")


if __name__ == "__main__": main(*sys.argv[1:]) if len(sys.argv) > 2 else sys.exit(__doc__)
