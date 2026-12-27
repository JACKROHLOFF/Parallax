#!/usr/bin/env python3
"""choose.py N NEEDS... [KEY=VALUE]: which N apps to run in a real Darling, so that they touch as much as possible of what all surveyed apps ask for.

Runs on a real Darling are the scarce thing here: one machine, minutes for each app. The usual list goes by popularity, and popular apps are alike (every fourth is Electron). This tool takes the app next that adds most, each name weighed by how many apps ask for it ("weight"): what it proves counts for all of them. It says after each app how much of all requests the chosen ones touch.
It also says how far the survey itself has come (Good and Turing's estimate): the share of what an app nobody has read yet will ask for that no app read so far asks for.
NEEDS: folders or packs of survey files (needs-*.tar.xz).
HAVE=file: apps that already run, one a line: they count as chosen.   MAX_MB=n: only downloads up to that size (from FACTS=folder).   ONLY=names,classes,messages (all)   OUT=file: the list as TSV"""
import collections, heapq, json, os, sys, tarfile
from pathlib import Path


def apps(places):
    for p in map(Path, places):
        if p.is_dir():
            for f in sorted(p.glob("*.json")): yield f.stem, json.loads(f.read_text())
        else:
            with tarfile.open(p) as t:
                for m in t:
                    if m.name.endswith(".json"): yield Path(m.name).stem, json.load(t.extractfile(m))


def main():
    options = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a); rest = [a for a in sys.argv[1:] if "=" not in a]
    count, only = int(rest[0]), set(options.get("ONLY", "names,classes,messages").split(","))
    wants, number = {}, {}
    known_messages = collections.Counter()
    for name, app in apps(rest[1:]):
        some = set()
        for part in ("hard", "weak"):
            for lib, names in app.get(part, {}).items():
                for n in names:
                    kind = "classes" if n.startswith("_OBJC_CLASS_$_") else "swift" if n.startswith("_$s") else "names"
                    if kind in only: some.add(n)
        if "messages" in only: some |= {"-" + m for m in app.get("sent", ())}; known_messages.update(app.get("sent", ()))
        wants[name] = {number.setdefault(x, len(number)) for x in some}
    asked = collections.Counter(x for w in wants.values() for x in w)
    # A message that one app alone sends is mostly its own; it says nothing about macOS.
    own = {number["-" + m] for m, k in known_messages.items() if k == 1}
    for w in wants.values(): w -= own
    for x in own: del asked[x]
    whole, once = sum(asked.values()), sum(k == 1 for k in asked.values())
    print(f"{len(wants)} apps ask {whole} times for {len(asked)} things; {once} of them are asked for by one app alone")
    names = {number[n] for n in number if n[0] != "-"}
    mine = {a: w & names for a, w in wants.items()}; total = sum(map(len, mine.values())); alone = sum(asked[x] == 1 for x in names if x in asked)
    fresh = [sum(asked[x] == 1 for x in w) for w in mine.values() if w]
    if fresh: print(f"next unread app: about {100 * alone / total:.2f} % of the names it asks for will be new to the survey (Good-Turing), {sum(fresh) / len(fresh):.1f} names on average; {sum(not f for f in fresh)} of {len(fresh)} apps ask for nothing that another doesn't ask for as well")

    seen, chosen = set(), []
    facts = options.get("FACTS")
    def fits(a):
        if "MAX_MB" not in options: return True
        f = Path(facts) / f"{a}.json"
        return f.exists() and json.loads(f.read_text()).get("download", 9e9) <= float(options["MAX_MB"]) * 1e6
    if "HAVE" in options:
        for a in open(options["HAVE"]).read().split(): seen |= wants.get(a, set())
        print(f"already run: {100 * sum(asked[x] for x in seen) / whole:.1f} % of all requests")
    heap = [(-sum(asked[x] for x in w - seen), a) for a, w in wants.items() if fits(a)]; heapq.heapify(heap)
    lines, got = [], sum(asked[x] for x in seen)
    while heap and len(chosen) < count:
        gain, a = heapq.heappop(heap); now = -sum(asked[x] for x in wants[a] - seen)
        if heap and now > heap[0][0]: heapq.heappush(heap, (now, a)); continue
        if not now: break
        new = len(wants[a] - seen); seen |= wants[a]; got -= now; chosen.append(a)
        lines.append((len(chosen), a, new, f"{100 * got / whole:.1f}", f"{100 * len(seen & asked.keys()) / len(asked):.1f}"))
        if len(chosen) <= 40: print(f"{len(chosen):4} {a:32} +{new:6} things   {100 * got / whole:5.1f} % of all requests, {100 * len(seen & asked.keys()) / len(asked):5.1f} % of all things")
    if options.get("OUT"): Path(options["OUT"]).write_text("place\tapp\tnew things\t% of requests\t% of things\n" + "".join("\t".join(map(str, l)) + "\n" for l in lines))


if __name__ == "__main__":
    if len(sys.argv) < 3: sys.exit(__doc__)
    main()
