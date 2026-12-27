#!/usr/bin/env python3
"""stuck.py RUN [RUN...] [--dev DARLING_DEV] [--json FILE]: apps that show a window on macOS at their start and none in this run of the farm, sorted by what they wait for or what ends them.

RUN: a folder of results or farm/results/TAG.tar.xz (farm/keep.py pack). DARLING_DEV: lab of the joined branch (its runtime/farm/health.py reads each app, its farm/reference tells what macOS showed; blind lists stay shut).
Seconds, nothing is run. Three tables:
  1. what each such app does: ended (by what), waits for a lock, waits for events, busy, or nothing told
  2. what several of them share: functions of the system on the first thread's stack, and lines of their logs, that apps WITH a window in the same run don't have. 'here' and 'there' are shares of apps.
     The nearest shared place is the best first guess of a common cause. It is a hint, no proof: with so many lines some are shared by luck; the last column says how likely that is (Fisher's exact test, not corrected).
  3. apps that wait for events with no fault told: nothing is stuck there, something never came. For those a trace is needed (SEAM=1, seam/seam.py); this lists them.
What it can't see: apps that never got to a run, and windows that come and are empty."""
import collections, json, math, re, sys
from pathlib import Path
sys.dont_write_bytecode = True
MACHINE = re.compile(r"^(start|main|NSApplicationMain|CFRunLoop\w*|_*CFRunLoop\w*|_*CFRUNLOOP\w*|-\[NSApplication (run|finishLaunching|nextEvent\w*|_nextEvent\w*).*|_*handleAppleEvent|_*dispatchTransaction|_*runTransaction|\w*startReceiver\w*|mach_msg\w*|objc_msgSend\w*|\?)$")

def log_lines(r):
    out = set()
    for l in (r.get("log") or "").splitlines():
        if l.startswith(("WITNESS ready", "WITNESS step", "dyld: not using", "   ", "\t")) or len(l) < 12: continue
        l = re.sub(r"^\d{4}-\d\d-\d\d [\d:.]+ [^\]]*\] ?", "", l); l = re.sub(r"/Applications/\S.*?\.app\S*", "APP", l); l = re.sub(r"(which|that) .*? (wants|takes)", r"\1 it \2", l)
        out.add(re.sub(r"0x[0-9a-fA-F]+|\d{2,}", "N", l)[:150])
    return out

def places(r, health):
    own = health.own_names(r); text = r.get("callers") or ""; out = []
    if "\nTHREAD [" in text: text = text.split("\nTHREAD [", 1)[1].partition("\n")[2].split("\nTHREAD [")[0]
    for lib, name, mine in health.frames(text, own):
        name = re.sub(r"^_(?=[_A-Za-z$])", "", name)
        if name and not mine and not MACHINE.match(name) and not lib.startswith(("libsystem", "witness", "libdyld")): out.append(f"{lib} {name}")
    return out

def fisher(a, n, b, m):
    """chance to see at least a of n with it when b of m others have it too and it makes no difference"""
    k, N = a + b, n + m; c = math.comb
    return sum(c(n, i) * c(m, k - i) for i in range(a, min(n, k) + 1) if 0 <= k - i <= m) / c(N, k)

def main(args):
    dev = Path(args[args.index("--dev") + 1]) if "--dev" in args else Path(__file__).resolve().parent.parent
    save = args[args.index("--json") + 1] if "--json" in args else None
    runs = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] not in ("--dev", "--json"))]
    sys.path[:0] = [str(dev / "runtime/farm"), str(dev / "farm")]
    import health
    blind = {f"unseen-{n}" for n in {"4", "8", "12", *(dev / "farm/reference/BLIND").read_text().split("#")[0].split()}}
    mac = {}
    for p in sorted((dev / "farm/reference").glob("*.tar.xz")):
        if p.name.removesuffix(".tar.xz") in blind or p.name.startswith("seam"): continue
        for a, r in health.load(p).items():
            if "windows" in r and not r.get("trouble"): mac.setdefault(a, []).append(bool(r["windows"] or r.get("first window")))
    whole = {}
    for run in runs:
        got = health.load(run); ran = {a: r for a, r in got.items() if "log" in r and "alive" in r}
        shows = {a for a, r in ran.items() if r.get("windows") or r.get("first window")}
        should = {a for a in ran if a in mac and any(mac[a])}; stuck = sorted(should - shows); fine = sorted(should & shows)
        print(f"\n== {Path(run).name}: {len(got)} apps asked, {len(ran)} ran; {len(should)} of these show a window on macOS at their start, {len(fine)} of them here. Without one: {len(stuck)}; never ran and not judged: {len(got) - len(ran)}; no recording: {len([a for a in ran if a not in mac])}")
        kinds, looked = collections.defaultdict(list), {}
        for a in stuck:
            h = looked[a] = health.look(ran[a]); wait = h.get("waits") or ""
            if h["outcome"] in ("alive", "alive, no window", "alive, never looked into"): kind = "waits for events: nothing is stuck, something never came" if not wait or "events" in wait else wait
            elif h["outcome"] == "hang": kind = h["signature"]
            else: kind = f"{h['outcome']}: {h.get('it said') or h.get('signature') or '?'}"
            kinds[kind].append(a)
        for k, some in sorted(kinds.items(), key=lambda x: (-len(x[1]), x[0])): print(f"  {len(some):3}  {k[:170]}\n       {', '.join(some)}")
        have = {a: {("stack", p) for p in places(ran[a], health)} | {("log", l) for l in log_lines(ran[a])} for a in stuck + fine}
        rows = []
        for f in set().union(*(have[a] for a in stuck)) if stuck else ():
            with_, others = [a for a in stuck if f in have[a]], sum(f in have[a] for a in fine)
            if len(with_) < 2 or len(with_) / len(stuck) <= 2 * others / max(len(fine), 1): continue
            rows.append((f, with_, others, fisher(len(with_), len(stuck), others, len(fine))))
        same = collections.defaultdict(list)
        for r in rows: same[(tuple(r[1]), r[2])].append(r)  # what the same apps share is one hint, not many
        print("  shared by several of them and rare among the apps with a window:")
        for (with_, others), some in sorted(same.items(), key=lambda x: (x[1][0][3], -len(x[0][0])))[:12]:
            some.sort(key=lambda r: (r[0][0] != "stack", min((places(ran[a], health).index(r[0][1]) for a in with_ if r[0] in have[a] and r[0][0] == "stack"), default=99)))
            print(f"  {len(with_):3} here, {others} of {len(fine)} there, chance {some[0][3]:.3f}  [{some[0][0][0]}] {some[0][0][1][:140]}" + (f"  (and {len(some) - 1} more lines)" if len(some) > 1 else "") + f"\n       {', '.join(with_)}")
        whole[Path(run).name] = {"stuck": {a: {"kind": k, "stack": places(ran[a], health)[:12]} for k, s in kinds.items() for a in s}, "with a window": fine}
    if len(whole) > 1:
        n = collections.Counter(a for w in whole.values() for a in w["stuck"]); print("\n== in more than one run:", ", ".join(f"{a} ({c})" for a, c in n.most_common() if c > 1))
    if save: Path(save).write_text(json.dumps(whole, indent=1, ensure_ascii=False) + "\n")
if __name__ == "__main__": main(sys.argv[1:] or sys.exit(__doc__))
