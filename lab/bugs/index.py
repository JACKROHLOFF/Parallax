#!/usr/bin/env python3
"""index.py [--check]: INDEX.md and index.json from the bug files beside it. --check changes nothing and ends with 1 if a file lacks something or index is old.
Order: first.txt (seen failing in real apps, by the lead); then by weight = cost x reach. Bugs of the tests and numbers stand in a list of their own; repeats and not reproduced ones come last.
Cost: judged.tsv, 1 counts 4, 2 counts 2, 3 counts 1. Reach: the share of apps, not the number, because the areas count in different sets: 219 surveyed apps (what they link or name), 446 recorded at the border (what they asked for or were told), 396 explored.
An upper bound by imports counts a tenth of its share: for the three bugs that two agents counted both ways, the imports gave 3, 20 and 22 times the share of apps that used the thing while they were recorded (ui-live-scroll-never-told, files-spotlight-query-never-begins, files-no-voice-to-speak). Three pairs are few: read the weight as an order, not as a measure."""
import json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
AREAS, STATES = ("ui", "files", "runtime", "discovery", "lead"), ("new", "confirmed", "not reproduced", "can't test here")
PARTS = ("Expected", "Actual", "Evidence", "Reproduce", "Affected", "Suggested repair", "Test result")


def number(text):
    m = re.match(r"\D{0,12}(\d[\d,]*)", text or ""); return int(m[1].replace(",", "")) if m else None


def read(path):
    """Lenient: takes `key: value` lines between --- or at the top, with or without '- ' and '**'."""
    text, head = path.read_text(errors="replace"), {}
    top = text.split("\n## ", 1)[0]
    for line in top.splitlines():
        m = re.match(r"[-*\s]*\**([A-Za-z][A-Za-z ]{1,20}?)\**\s*:\**\s*(.*)", line)
        if m: v = m[2].strip(); head.setdefault(m[1].strip().lower(), v[1:-1] if len(v) > 1 and v[0] == v[-1] and v[0] in "\"'" and v[0] not in v[1:-1] else v)
        elif line.startswith("# "): head.setdefault("title", line[2:].strip())
    area = head.get("area", path.stem.split("-")[0]).lower()
    said = (head.get("certainty") or head.get("measured or hypothesis") or "").lower()
    b = {"slug": path.stem, "title": head.get("title", path.stem), "area": area, "status": head.get("status", "new").lower().replace("’", "'"),
         "certainty": "hypothesis" if "hypoth" in said and "measured" not in said else "measured" if "measured" in said else said or "?",
         "apps": number(head.get("apps")), "functions": 10**6 if head.get("functions", "").startswith("all") else number(head.get("functions")),
         "counted": head.get("counted", ""), "needs": head.get("needs", ""), "duplicates": head.get("duplicates", "").removesuffix(".md")}
    have = [h.strip().lower() for h in re.findall(r"^#+ (.*)", text, re.M)]
    b["lacks"] = [p for p in PARTS if not any(p.lower() in h for h in have)]
    if area not in AREAS: b["lacks"].append(f"area {area}?")
    if not any(b["status"].startswith(s) for s in STATES): b["lacks"].append(f"status {b['status']}?")
    if b["certainty"] not in ("measured", "hypothesis"): b["lacks"].append("measured or hypothesis")
    return b


def reach(b):
    """share of apps in percent, and what kind of count it is"""
    said = b["counted"].lower()
    if not b["apps"]: return None, ""
    if "upper" in said or "surveyed" in said or "implement" in said: return 100 * b["apps"] / 219, "could meet it"
    if "explorer" in said: return 100 * b["apps"] / 396, "have it on their way"
    if "150 explored" in said: return 100 * b["apps"] / 150, "have it on their way"
    return 100 * b["apps"] / 446, "asked for it" if "asked" in said else "used it"


WORDS = {"open": "open", "repaired": "**repaired in the integrated source**", "joined": "**repaired in the joined tree**", "partly": "partly repaired", "newer": "repaired in newer upstream", "patch": "patch waits", "wrong": "claim doesn't hold", "run": "only a run can tell", "read": "not checked"}


def states(bugs):
    """what the bug is worth against the newest source: the lead's reading (reconciled.tsv) before the probes (source-state.json, by reconcile.py)"""
    said, probes = {}, json.loads((HERE / "source-state.json").read_text())["bugs"] if (HERE / "source-state.json").exists() else {}
    for line in (HERE / "reconciled.tsv").read_text().splitlines():
        if line.strip() and not line.startswith("#"): w, slug, why = line.split("\t"); said[slug] = (w, why)
    for b in bugs:
        probe = probes.get(b["slug"], {})
        b["newest"], b["newest_why"] = said.get(b["slug"]) or (("open", "the place in the source is as it was (probes.tsv)") if probe.get("integrated") == "there" else ("read", "a probe changed: read it" if probe else "no probe"))
        b["probes"] = probe
        if b["newest"] in ("repaired", "wrong") and probe.get("integrated") == "there" and b["newest"] == "repaired": sys.exit(f"{b['slug']}: said to be repaired, but its probe still finds the fault")
    return said


def architecture(bugs):
    """ARCHITECTURE.md: architecture.json with reach.json (recordings), the tester's verdicts and shown.json (runs of real apps)"""
    data, reach, shown = (json.loads((HERE / f).read_text()) for f in ("architecture.json", "reach.json", "shown.json"))
    by, seen = {b["slug"]: b for b in bugs}, {}
    for p in data["pieces"]:
        for s in p["bugs"]:
            if s in seen or s not in by: sys.exit(f"architecture.json: {s} " + (f"stands in {seen[s]} and {p['id']}" if s in seen else "isn't a bug"))
            seen[s] = p["id"]
    left = [b["slug"] for b in bugs if b["cost"] != "T" and not b["duplicates"] and b["slug"] not in seen]
    if left: sys.exit(f"in no piece of architecture.json: {left}")
    L = ["# The changes that would unlock the most", "", "Written by `index.py` from `architecture.json` (the lead's order and words), `reach.json`, `shown.json` and the bug files. For programs: `architecture.json` and `index.json`.", "",
         "Three kinds of evidence, never added together:", "",
         f"- **Could reach**: functions that people have on macOS with this on their way, of {reach['functions']} in {reach['apps']} explored apps. In brackets each function counted once, for the first piece on its way: only these may be added up. It is what depends on the piece, not what a repair brings. A dash: the recordings can't show it.",
         "- **Seen in an experiment**: bugs that the tester saw fail in a small program on Darling, and that the joined tree still has. No app was involved.",
         "- **Shown in real apps**: lost functions whose first cause was this, in six saved runs (Intel `fun-2`; ARM `un-1b`, `un-2`, `un-3`; Intel `before-1` of 25 December, integrated source without the lanes; Intel `v4-1` of 26 December, the one build version 4). Each lost function has one cause. The first four are older than the integrated source. **Only `before-1` and `v4-1` compare before and after**, for all repairs together. 30 to 44 % of the lost functions have no cause in the reports. This column sorts causes by their wording, so a function can change its piece without being better (Settings in FSNotes went from 'scenes' to 'no effect'), and it leaves out what an ended app took with it. The last column uses `roots.py`, which puts that under the app and sets aside what nobody tried: where the two differ, go by the last column.", "",
         "**All repairs of all teams together have improved the 78 known apps** (518 and 485 functions before, 556 and 539 in two runs of version 4). **In 96 apps that nobody had run before no gain is shown** (version 4 against the old state: 30 of 45 came through, now 31; the next state against version 4: 32 of 47, then 31). Of the pieces only the system's panels and the apps that ended before show it. **No single repair of Duet 2 is shown to have done it.** The order is a judgement from the three columns: what real apps lost comes first, then what fails in experiments, then reach alone. The last column says what would change it.", "",
         "| | Change | Could reach | Seen in an experiment | Shown in real apps | Bugs still open | Repair at hand | What would change the order |", "|---|---|---|---|---|---|---|---|"]
    for i, p in enumerate(data["pieces"], 1):
        r, mine = reach["pieces"].get(p["id"]), [by[s] for s in p["bugs"]]
        opened = [b for b in mine if b["newest"] not in ("repaired", "joined", "wrong")]; confirmed = [b for b in opened if b["status"] == "confirmed"]
        in_runs = [(x["report"].replace("functions-", "").replace("-functions", "").replace(".txt", ""), x["pieces"].get(p["id"], {}).get("functions", 0), len(x["pieces"].get(p["id"], {}).get("apps", []))) for x in shown]
        said = ", ".join(f"{t} {f} ({a} apps)" for t, f, a in in_runs if f)
        if p["id"] == "system-panels": said = (said + "; besides " if said else "") + ", ".join(f"{x['report'].replace('functions-', '').replace('-functions', '').replace('.txt', '')} {x['panels'][0]} of {x['panels'][1]} right" for x in shown)
        ready = [b for b in opened if b["newest"] in ("patch", "newer")]
        p["now"] = {"could reach": r, "all functions": bool(p.get("all")), "confirmed and open": [b["slug"] for b in confirmed], "open": [b["slug"] for b in opened], "repair at hand": [b["slug"] for b in ready], "lost in runs": {t: f for t, f, _ in in_runs}}
        L.append(f"| {i} | **{p['title']}** (`{p['id']}`). {p['unlocks']} | " + ("all" if p.get("all") else f"{r['on the way']} in {r['apps']} apps ({r['first']})" if r else "–") + f" | {len(confirmed) or ''} | {said} | {len(opened)} of {len(mine)} | {len(ready) or ''} | {p['would_change']} |")
    n = {}
    for x in shown:
        for k in ("controls-found-again", "effects-of-actions", "standard-commands"): n.setdefault(k, []).append(str(x["pieces"].get(k, {}).get("functions", 0)))
    L += ["", "## Lost in real apps, and in no piece above", "", "Functions in the same six runs, in the order `" + "`, `".join(x["report"].replace("functions-", "").replace(".txt", "") for x in shown) + "`:", "",
          f"- **A control isn't found again, or a click shows something else**: {', '.join(n['controls-found-again'])}. The largest group of the older runs. STRATEGY.md found much of it to be the tester's eye. Nobody has divided it into faults of Darling and of the eye: that is the most useful single measurement left.",
          f"- **An action has no effect, or its effect isn't seen**: {', '.join(n['effects-of-actions'])}. No shared cause known.",
          f"- **Standard menu commands** (Close All, Quit and Keep Windows, Show Tab Bar, full screen): {', '.join(n['standard-commands'])}. The integrated source makes most of these items by now (`NSApplicationStandardMenuItems.m`).", "",
          "## Each change", ""]
    for i, p in enumerate(data["pieces"], 1):
        L += [f"### {i}. {p['title']} (`{p['id']}`)", "", f"Where: {p['where']}.", ""] + [f"- [{by[s]['title']}]({s}.md): {by[s]['status']}; {WORDS[by[s]['newest']]}" + (f" ({by[s]['newest_why']})" if by[s]["newest"] not in ("open", "read") else "") for s in p["bugs"]] + [""]
    return "\n".join(L), data["pieces"]


def main(check):
    bugs = [read(p) for p in sorted(HERE.glob("*-*.md")) if p.name.split("-")[0] in AREAS]
    first = [l.split("#")[0].strip() for l in (HERE / "first.txt").read_text().splitlines()] if (HERE / "first.txt").exists() else []
    first = [f for f in first if f]
    cost = {}
    for line in (HERE / "judged.tsv").read_text().splitlines():
        if line.strip() and not line.startswith("#"): l, slug = line.split("\t")[:2]; cost[slug] = l
    for b in bugs:
        b["cost"] = cost.get(b["slug"], "3"); share, b["reach"] = reach(b)
        b["share"] = None if share is None else round(share, 1)
        b["weight"] = round({"1": 4, "2": 2, "3": 1, "T": 0}[b["cost"]] * (share or 0) * (0.1 if b["reach"] == "could meet it" else 1), 1)
        b["repeats"] = [o["slug"] for o in bugs if o["duplicates"] == b["slug"]]
    def key(b):
        done = 3 if b["duplicates"] else 2 if b["status"].startswith("not reproduced") else 1 if b["cost"] == "T" else 0.5 if b["newest"] in ("repaired", "joined") else 0
        return done, first.index(b["slug"]) if b["slug"] in first else len(first), -b["weight"], b["cost"], b["slug"]
    joined = states(bugs)
    bugs.sort(key=key)
    for i, b in enumerate(bugs, 1): b["rank"] = i
    count = lambda s: sum(b["status"].startswith(s) for b in bugs)
    L = ["# Bugs, in the order to test and repair them", "", "Written by `index.py`; only the lead runs it. For programs: `index.json`. Format: `README.md`.", "",
         f"{len(bugs)} files, {sum(bool(b['duplicates']) for b in bugs)} of them repeats: " + ", ".join(f"{count(s)} {s}" for s in STATES) + ".", "",
         "The numbers of apps aren't comparable by themselves: \"could meet it\" means that the app links or names the thing, \"asked for it\" that it did so while it was recorded on macOS, \"used it\" that macOS made the call, \"have it on their way\" that recorded functions lead through it. None says that the app fails here. How they are weighed: head of `index.py`. Cost (1 worst) is the lead's judgement, `judged.tsv`.", ""]
    head = ["| | Bug | Status | In the newest source | Cost | Apps | Weight | Needs |", "|---|---|---|---|---|---|---|---|"]
    def row(b):
        apps = "" if b["apps"] is None else f"{b['apps']} ({b['share']:.0f} %) {b['reach']}"
        return f"| {b['rank']} | [{b['title'].replace('|', '/')}]({b['slug']}.md)" + (f" (also `{'`, `'.join(b['repeats'])}`)" if b["repeats"] else "") + f" | {b['status']}" + (", hypothesis" if b["certainty"] == "hypothesis" else "") + f" | {WORDS[b['newest']]} | {b['cost']} | {apps} | {b['weight'] or ''} | {b['needs']} |"
    app = [b for b in bugs if b["cost"] != "T" and not b["duplicates"]]
    L += [f"## In Darling ({len(app)})", ""] + head + [row(b) for b in app]
    tools = [b for b in bugs if b["cost"] == "T" and not b["duplicates"]]
    L += ["", f"## In the tests and numbers ({len(tools)})", "", "They mislead whoever chooses the next repair. Not weighed against the others.", "", "| | Bug | Status | Needs |", "|---|---|---|---|"] + [f"| {b['rank']} | [{b['title'].replace('|', '/')}]({b['slug']}.md) | {b['status']} | {b['needs']} |" for b in tools]
    twice = [b for b in bugs if b["duplicates"]]
    if twice: L += ["", "## Repeats", ""] + [f"- `{b['slug']}` is `{b['duplicates']}`" for b in twice]
    groups = json.loads((HERE / "groups.json").read_text())
    by = {b["slug"]: b for b in bugs}
    for g in groups["groups"]: g["weight"] = round(sum(by[x]["weight"] for x in g["bugs"] if x in by), 1); g["confirmed"] = sum(by[x]["status"] == "confirmed" for x in g["bugs"] if x in by)
    groups["groups"].sort(key=lambda g: -g["weight"])
    L += ["", "## Pieces of work that answer several bugs", "", groups["about"], "", "| Work | Bugs | Confirmed | Weight together | Why together |", "|---|---|---|---|---|"]
    L += [f"| **{g['title']}** (`{g['id']}`) | " + ", ".join(f"[{by[x]['rank'] if x in by else '?'}]({x}.md)" for x in g["bugs"]) + f" | {g['confirmed']} of {len(g['bugs'])} | {g['weight']} | {g['why']} |" for g in groups["groups"]]
    lacking = [b for b in bugs if b["lacks"]]
    if lacking: L += ["", "## Files that lack something", ""] + [f"- `{b['slug']}`: {', '.join(b['lacks'])}" for b in lacking]
    gone = [x for g in groups["groups"] for x in g["bugs"] if x not in by] + [f for f in first if f not in {b["slug"] for b in bugs}] + [b["duplicates"] for b in bugs if b["duplicates"] and not (HERE / f"{b['duplicates']}.md").exists()]
    if gone: L += ["", f"Named but not there: {', '.join(gone)}"]
    arch, pieces = architecture(bugs)
    now = {w: sum(b["newest"] == w for b in bugs) for w in WORDS}
    L[2:2] = [(HERE / "now.md").read_text().strip(), "", "Against the newest source: " + ", ".join(f"{n} {WORDS[w].strip('*')}" for w, n in now.items() if n) + ". \"Open\" is said of the text, by `probes.py`, not of behaviour. How each was read: `reconciled.tsv`.", ""]
    new = {"ARCHITECTURE.md": arch + "\n", "INDEX.md": "\n".join(L) + "\n", "index.json": json.dumps({"schema": 3, "bugs": bugs, "work": groups["groups"], "architecture": pieces}, indent=1, ensure_ascii=False) + "\n"}
    old = any(not (HERE / n).exists() or (HERE / n).read_text() != t for n, t in new.items())
    if not check: [(HERE / n).write_text(t) for n, t in new.items()]
    print(f"{len(bugs)} bugs, {len(lacking)} lack something" + (f"; named but not there: {gone}" if gone else "") + ("; index is old" if check and old else ""))
    sys.exit(bool(check and (old or lacking or gone)))


if __name__ == "__main__": main("--check" in sys.argv)
