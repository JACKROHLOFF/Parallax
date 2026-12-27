"""gate's JSON line on stdin -> a few readable lines"""
import sys, json, os
for l in sys.stdin:
    if not l.startswith("{"): print(l[:300]); continue
    v = json.loads(l); full = os.environ.get("FULL")
    print(f"{','.join(p['file'] for p in v.get('patches', []))}: {v['verdict'].upper()} {v.get('reasons')} {v.get('seconds')} s")
    if v.get("compiled", {}).get("failed"): print("  failed:", *[x[:260] for x in v["compiled"]["failed"][:4]], sep="\n    ")
    for g, a in v.get("answers", {}).items(): print("  ", g, "; ".join(f"{p}: +{c.get('won', 0)} -{c.get('lost', 0)}" + (f" ~{c['unsteady']}" if c.get("unsteady") else "") + (f" new {c['won_new']}" if c.get("won_new") else "") + (f" odd +{c.get('odd_won', 0)} -{c.get('odd_lost', 0)}" if c.get("odd_won") or c.get("odd_lost") else "") + f" of {c.get('asked', 0)}" for p, c in a.items()))
    for x in v.get("work_lost", []): print("   LOST", x[:220])
    if full:
        for x in v.get("work_won", []): print("   won", x[:160])
    for a, t in v.get("tests", {}).items(): print("   tests", a, "asked", t["asked"], "won", t["won"], "lost", t["lost"], "unsteady", t["unsteady"])
    for f in v.get("flags") or []: print("   flag", json.dumps(f, ensure_ascii=False)[:330])
    if v.get("twice"): print("   twice", v["twice"][:6])
