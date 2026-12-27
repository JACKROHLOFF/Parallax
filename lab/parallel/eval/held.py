#!/usr/bin/env python3
"""held.py LOOKS.jsonl... [--who NAME] [--since UNIX]: how many repairs hold, for each hour of running, counted from the gate's own log (~/gate-base/looks.jsonl) and not from what an engine says of itself.

A repair (a set of patches, told by content) HOLDS when its last complete look (--complete, or --full) lost nothing, neither answers nor tests, on any part, and its verdict is pass, or read. It is PROVEN on unseen answers when it also won there (near, far, sealed or the factory's
sessions outside work); without that it is only harmless and right on what it was made from. The hours run from the first to the last look of the same name; pauses of more than 30 minutes are left out. A log with a line missing says so: each line names the one before."""
import collections, hashlib, json, sys
a = sys.argv[1:]; who = since = None
if "--who" in a: k = a.index("--who"); who = a[k + 1]; del a[k:k + 2]
if "--since" in a: k = a.index("--since"); since = int(a[k + 1]); del a[k:k + 2]
for path in a:
    lines = open(path).read().splitlines(True); looks = [json.loads(l) for l in lines]; broken = sum(b.get("after", "") != hashlib.sha256(lines[i].encode()).hexdigest()[:12] for i, b in enumerate(looks[1:])); by = collections.defaultdict(list)
    for l in looks:
        if (who is None or l.get("who") == who) and (since is None or l["at"] >= since): by[l.get("who") or "nobody named"].append(l)
    for name, ls in by.items():
        times = sorted(l["at"] for l in ls); hours = (sum(min(y - x, 1800) if y - x <= 1800 else 0 for x, y in zip(times, times[1:])) + ls[0].get("seconds", 0)) / 3600; last = {}
        for l in ls: last["full" if l["mode"].startswith("full") or l.get("complete") else "quick", tuple(p["sha"] for p in l["patches"])] = l
        full = {k[1]: l for k, l in last.items() if k[0] == "full"}; clean = lambda l: l["verdict"] in ("pass", "read"); holds = [l for l in full.values() if clean(l)]; proven = [l for l in holds if l["total"].get("proof_won", 0) + l["total"].get("sessions_proof_won", 0) > 0]
        quick = {k[1] for k, l in last.items() if k[0] == "quick" and clean(l)}; fell = [k for k in quick if k in full and not clean(full[k])]
        won = collections.Counter()
        for l in holds: won.update({k: v for k, v in l["total"].items() if k.endswith("won")})
        print(f"{name}: {len(ls)} looks at {len({k[1] for k in last})} changes in {hours:.2f} hours; {len(holds)} hold in a complete run ({len(holds) / max(hours, 1e-9):.1f} an hour), {len(proven)} of them proven on answers they never saw ({len(proven) / max(hours, 1e-9):.1f} an hour); "
              f"{len(quick - set(full))} passed the quick form only, {len(fell)} passed it and fell in the complete one; answers won by those that hold: {won['won']} recorded calls ({won['proof_won']} outside work), {won['sessions_won']} steps of the factory's sessions ({won['sessions_proof_won']} outside work)" + (f"; CAREFUL: {broken} lines of the log are missing or changed" if broken else ""))
