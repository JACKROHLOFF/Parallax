#!/usr/bin/env python3
"""consensus.py: what macOS itself does, found by asking which steps do the same thing in many programs that have nothing to do with each other.

    consensus.py [FOLDER] [-n 5]      writes system-behaviour.json: every control that at least N programs have (same kind, words and action) and that did the same thing in at least 80 % of them
    consensus.py show [WORD]          what the table says, one line each, by how many programs have it

A button that one program has is that program's own. "Show Colors [orderFrontColorPanel:]" in 60 programs that open the same window with the same contents is AppKit's, and the recordings of all 60 are one
specification of it, with what differs between programs left out by itself. Names of the program, of its files and numbers of its windows are replaced before comparing. Blind lists stay shut."""
import collections, json, re, sys
from pathlib import Path
sys.dont_write_bytecode = True
import panel_facts as facts

OUT = Path(__file__).resolve().parent / "system-behaviour.json"
NOT = re.compile(r"^(mark|undo|title|setting|focus|in front|size|menu on|menu off)$")
LEAF = re.compile(r"^(?:window '.*?' > )?(.*)$", re.S)


def plain(text, names):
    text = facts.squash(text)
    for n in names: text = text.replace(n, "<app>")
    text = re.sub(r"\b\d{1,2}[:.]\d\d(?:[:.]\d\d)?\b", "<time>", text)
    return re.sub(r"/(?:Users|private|var|tmp|Volumes)/[^'\",\]]*", "<path>", text)


def collect(folder, least):
    steps = collections.defaultdict(dict); tried = collections.Counter()
    for name, app, seen in facts.recordings(folder):
        use = seen.get("use") or {}; functions = (use.get("explored") or {}).get("functions") or []
        names = sorted({x for x in [seen.get("name"), app, *(m[1] for f in functions for m in [re.search(r"(?:About|Hide|Quit) (.+?) \[", f["name"])] if m and m[1] not in ("Others", "This App"))] if isinstance(x, str) and len(x) > 2}, key=len, reverse=True)
        for f in functions:
            leaf = plain(f["name"].split(" / ")[-1], names); leaf = LEAF.match(leaf)[1]; did = []
            for d in f.get("did") or []:
                if NOT.match(d[0]): continue
                line = plain(facts.change(d), names)
                did.append(line)
            if leaf not in steps or app not in steps[leaf]: steps[leaf][app] = list(dict.fromkeys(did))
    out = []
    for leaf, by in steps.items():
        n = len(by)
        if n < least: continue
        count = collections.Counter(c for did in by.values() for c in did); shape = collections.Counter(re.sub(r"( \d+x\d+)?: .*", "", c) if c.startswith("window") else c for did in by.values() for c in {re.sub(r"( \d+x\d+)?: .*", "", x[13:]) and "window comes: " + re.sub(r"( \d+x\d+)?: .*", "", x[14:]) if x.startswith("window comes") else x for x in did})
        always = {c: k for c, k in count.most_common() if k >= .8 * n}; mostly = {c: k for c, k in shape.most_common() if k >= .8 * n and c not in always}
        nothing = sum(not did for did in by.values())
        if always or mostly or nothing >= .8 * n:
            out.append({"step": leaf, "programs": n, "always": always, "alike": mostly, "nothing": nothing, "seen in": sorted(by)[:5], "sometimes": {c: k for c, k in count.most_common(6) if .2 * n <= k < .8 * n}})
    return sorted(out, key=lambda r: (-r["programs"], r["step"])), len(steps)


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["show"]:
        for r in json.loads(OUT.read_text()):
            line = f"{r['programs']:4} {r['step']}: " + ("; ".join([*r["always"], *r["alike"]]) or "changes nothing")
            if len(args) < 2 or args[1].lower() in line.lower(): print(line[:400])
    else:
        least = int(args[args.index("-n") + 1]) if "-n" in args else 5; folder = Path(args[0]) if args and args[0] != "-n" else facts.FARM
        table, whole = collect(folder, least); OUT.write_text(json.dumps(table, ensure_ascii=False, indent=1) + "\n")
        print(f"{whole} different steps; {len(table)} of them are the system's own: at least {least} programs have them and they did the same there")
        print("the uses of these in all programs together:", sum(r["programs"] for r in table))
