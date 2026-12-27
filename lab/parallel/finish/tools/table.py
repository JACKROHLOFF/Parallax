"""table.py VERDICTS_JSON_DIR: CONSOLIDATION.md's table of patches from the gate's verdicts (v-NUMBER.json) and git."""
import json, os, re, subprocess, sys
F = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = sys.argv[1]
KNOWN = {
 "03": ("in the whole run it breaks nsurl-subclass-refcount as a program of today (one check older than the documented rule)", "needs a check: the guard on that test"), "16": ("in the whole run it breaks layout-scroll-transient (its precondition, not its result)", "needs a check: the guard on that test"),  # what the verdict can't say
 "13": ("brings no test of its own; 1 recorded answer is its proof", ""), "20": ("brings no test of its own; proof is recorded answers", ""), "02": ("changes a test, not code; the evaluation guard said yes", "take"), "12": ("the gate can't see its use; proof is 34 recorded walks through macOS's spelling panel, read, not run again", "take, use not shown by a test"),
 "15": ("needs 14", ""), "24": ("needs 23", ""), "27": ("the first version (734b59e0) was rejected, 3 right answers lost (AM, PM); this is the repaired one, in the one build since version 2", ""),
 "28": ("flag read: two lines that raised are gone; macOS raises in none of the 141 recorded searches of the work part", "take"),
 "29": ("written minutes before the pause. The recipe lays it already. NSApplication.h grows by one byte in the private part. GUESS: a second Quit while the app thinks asks it again", ""),
 "26": ("same files as lead 02 (NSDatePickerCell) and lead 06 (NSMatrix), other places", ""), "01": ("same file as lead 01, 30 lines apart or less: fits", ""), "23": ("same file as lead 01, near: fits", "")}
def verdict(k):
    for n in os.listdir(D):
        m = re.fullmatch(r"v-(.*)\.json", n)
        if m and k in m[1].split("+") and os.path.getsize(f"{D}/{n}") > 5:
            t = open(f"{D}/{n}").read(); l = [x for x in t.split("\n") if x.startswith("{")]
            if l: return m[1], json.loads(l[-1])
    return None, None
print("| Patch | Commit | Shown so far, and by which run | State | Note |\n|---|---|---|---|---|")
for d in ("patches", "wip"):
    for x in sorted(os.listdir(f"{F}/{d}")):
        if not x.endswith(".patch"): continue
        k = x[:2]; c = subprocess.run(["git", "-C", F, "log", "-1", "--format=%h", "--", f"{d}/{x}"], capture_output=True, text=True).stdout.strip(); name, v = verdict(k); note, state = KNOWN.get(k, ("", ""))
        if not v: shown, s = "light test only for its own test; no verdict yet", "needs a check"
        elif v["verdict"] == "error": shown, s = "gate failed", "needs a check"
        else:
            a = {p: sum(g.get(p, {}).get("won", 0) for g in v.get("answers", {}).values()) for p in ("work", "near", "far")}; lost = v.get("lost", 0); t = v.get("tests", {}); asked = sum(z["asked"] for z in t.values()); tl = sum(len(z["lost"]) for z in t.values()); tw = sum(len(z["won"]) for z in t.values())
            shown = f"light test, gate {'with ' if '+' in name else ''}{name if '+' in name else ''}: {v['verdict'].upper()}; answers +{a['work']}/{a['near']}/{a['far']}, lost {lost}; tests asked {asked}, won {tw}, lost {tl}"
            s = {"pass": "take", "nothing": "take, no use shown", "read": "take after reading the flag", "reject": "possibly harmful"}[v["verdict"]]
        if d == "wip": state, note = "needs a check: do not lay", "own test fails one check (red out of an archive without keys); one question for the Mac, in the patch's head"
        print(f"| `{d}/{x[:-6]}` | {c} | {shown} | {state or s} | {note} |")
