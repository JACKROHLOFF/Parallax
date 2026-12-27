#!/usr/bin/env python3
"""findings_answers.py: what "91.1 %", "85.7 %, 63.8 %" and factory/objc/scores.tsv say once an empty shell has been held against the same questions. Computes everything (null_baseline.py; a minute or two) and writes findings/answers.json.
The two percentages of compat/calls and the 7,668 programs are read from ../../DARLING_HANDOFF.md and ../STRATEGY.md; the recording that had 7,668 programs is found in git and unpacked beside the repository, in a temporary folder."""
import concurrent.futures, io, lzma, re, subprocess, sys, tarfile, tempfile
from pathlib import Path

sys.dont_write_bytecode = True
import null_baseline as n
from common import DEV, write_findings

ROOT = Path(subprocess.run(["git", "-C", str(DEV), "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=True).stdout.strip())
REAL = str((DEV / "factory/objc/learned/real").relative_to(ROOT))
num = lambda s: int(s.replace(",", ""))
TOOL = "python3 -B null_baseline.py"


def quoted():
    hand, plan = (DEV.parent / "DARLING_HANDOFF.md").read_text(), (DEV / "STRATEGY.md").read_text()
    row = re.search(r"of ([\d,]+) recorded calls that say something.*?\*\*Foundation ([\d.]+) %, AppKit ([\d.]+) %\*\*", hand)
    real = re.search(r"asked again here \(([\d,]+) small programs\) \| ([\d.]+) % right \| ([\d.]+) %", plan)
    return num(row[1]), {"foundation": float(row[2]), "appkit": float(row[3])}, num(real[1]), float(real[3])


def state_with(programs, folder):
    """Unpacks the state of learned/real that had so many programs: its commit"""
    for rev in subprocess.run(["git", "-C", str(ROOT), "log", "--format=%h", "--", REAL], capture_output=True, text=True, check=True).stdout.split():
        tar = tarfile.open(fileobj=io.BytesIO(subprocess.run(["git", "-C", str(ROOT), "archive", rev, REAL], capture_output=True, check=True).stdout)); to = Path(folder, rev); to.mkdir()
        for m in tar:
            if m.isfile(): (to / Path(m.name).name).write_bytes(tar.extractfile(m).read())
        if sum(lzma.open(f).read().count(b"\n") - 1 for f in to.glob("*.jsonl.xz")) == programs: return rev, to
    raise SystemExit(f"no state of {REAL} has {programs} programs")


def part(what): return n.run((what,))[what]


def then_real(programs):
    with tempfile.TemporaryDirectory() as t: rev, folder = state_with(programs, t); return rev, n.real(folder=folder)


def main():
    say, percent, programs, right = quoted()
    with concurrent.futures.ProcessPoolExecutor(4) as pool:  # they don't depend on each other
        jobs = {w: pool.submit(part, w) for w in ("factory", "real", "fresh", "calls")}; old = pool.submit(then_real, programs); out = {w: j.result() for w, j in jobs.items()}; rev, then = old.result()
    calls, fac = out["calls"], out["factory"]; a, x = calls["appkit"], {g: c["darling"][f"{g}-x86_64"] for g, c in calls.items()}
    asked = {"appkit": round(x["appkit"]["right"] / percent["appkit"] * 100)}; asked["foundation"] = say - asked["appkit"]  # NSXMLNode's differences are fine and count as right in Foundation: AppKit has no such line
    score = {g: n.between({"informative": c["informative"], "trivial": c["loose"]}, {"informative": x[g]["right informative"], "trivial": x[g]["right loose"]}, asked[g]) for g, c in calls.items()}
    strict = {g: n.between({"informative": c["questions"] - c["nil"], "trivial": c["nil"]}, {"informative": x[g]["right"] - x[g]["right nil"], "trivial": x[g]["right nil"]}, asked[g]) for g, c in calls.items()}
    now = out["real"]; shell, w = then["shells"]["shell"], now["weighting"]; all_ = fac["all"]; app = fac["scores"]["AppKit"]
    stale = [k for k, s in fac["scores"].items() if not s["the same recording"]]; low = sorted((r for r in fac["frameworks"].items() if r[1]["questions"] >= 1000), key=lambda r: r[1]["informative"] / r[1]["questions"])[:5]
    kinds = {k: [v, a["kinds"].get(k, 0)] for k, v in x["appkit"]["right by kind"].items()}
    write_findings("answers", [
        {"id": "answers-real-shell", "area": "answers", "title": f"Of the questions of real apps ({right} % right) an empty shell would be said to answer {shell['%']} %", "status": "measured", "measures": "factory/objc/retrace.py report, STRATEGY.md", "misleads": "too good",
         "numbers": {"quoted %": right, "programs": programs, "recording": rev, "retrace.py's number for each shell %": {m: s["%"] for m, s in then["shells"].items()}, "questions": then["questions"], "informative": then["informative"], "informative share %": then["informative share %"],
                     "today's recording": {"programs": now["programs"], "questions": now["questions"], "informative": now["informative"], "shells %": {m: s["%"] for m, s in now["shells"].items()}}},
         "reproduce": f"{TOOL} real; for the state of the quoted number: python3 -B findings_answers.py", "repair": "Print the informative score beside the raw one after each run: null_baseline.py real --answers $LAB/factory/objc", "files": ["factory/objc/retrace.py:328", "STRATEGY.md:18"]},
        {"id": "answers-real-cut", "area": "answers", "title": "After its first wrong answer the rest of a program leaves the count, so a worse implementation is asked less", "status": "measured", "measures": "factory/objc/retrace.py report", "misleads": "too good",
         "numbers": {"questions that count at most": then["questions"], "questions that retrace.py counts": {m: s["of"] for m, s in then["shells"].items()}, "right of all, if the rest counts too %": {m: s["% of all"] for m, s in then["shells"].items()}},
         "reproduce": f"{TOOL} real", "repair": "Count the questions behind the first fault as not reached, in the denominator; keep the faults as they are (a consequence is no fault of its own). The size of the effect on Darling's own number needs its answers", "files": ["factory/objc/retrace.py:338"]},
        {"id": "answers-real-setters", "area": "answers", "title": f"{n.share(then['void'], then['questions'])} % of the questions of real apps have the answer \"void\": right as soon as nothing crashes or is missing", "status": "measured", "measures": "factory/objc/retrace.py report", "misleads": "too good",
         "numbers": {"void": then["void"], "questions": then["questions"], "today": {"void": now["void"], "questions": now["questions"]}}, "reproduce": f"{TOOL} real --json out/null_baseline.json (real.void)",
         "repair": "What the object says afterwards (the look step) is compared and listed as a fault, but isn't in the percentage: count it, or leave void out", "files": ["factory/objc/retrace.py:327", "factory/objc/retrace.py:337"]},
        {"id": "answers-appkit-calls", "area": "answers", "title": f"AppKit's {percent['appkit']} % of generated calls: {x['appkit']['of what is right, %, an empty shell gives']} % of what is right is nil, 0 or nothing changed", "status": "measured", "measures": "compat/calls/against.py, cloud/truth.sh", "misleads": "too good",
         "numbers": {g: {"macOS's answers": c["questions"], "an empty shell %": c["nil %"], "a loose one, at most %": c["loose %"], "informative": c["informative"], "Darling right": x[g]["right"], "of these informative": x[g]["right informative"], "quoted %": percent[g],
                         "asked, worked out from the quoted numbers": asked[g], "informative score lies between %": score[g], "or, if only nil, 0 and nothing changed say nothing": strict[g]} for g, c in calls.items()} | {"AppKit right by kind of answer [right, of all recorded]": kinds},
         "reproduce": f"{TOOL} calls", "repair": "truth.sh all: null_baseline.py calls --answers appkit=$LAB/scratch/truth/appkit-x86_64.tsv --cases appkit=$LAB/scratch/truth/appkit.cases gives the exact score and the classes", "files": ["compat/calls/against.py:74", "compat/calls/runtime.m:201"]},
        {"id": "answers-calls-list", "area": "answers", "title": "The list of the generated calls isn't in the repository, so the exact informative score and its classes need the lab", "status": "measured", "measures": "compat/calls", "misleads": "blind to",
         "numbers": {"recorded": sum(c["questions"] for c in calls.values()), "counted": say, "left out for odd values": sum(c["questions"] for c in calls.values()) - say, "lists of calls in the repository": sum(p.suffix == ".cases" for p in DEV.rglob("*.cases"))},
         "reproduce": "find .. -name '*.cases'", "repair": "Keep GROUP.cases.xz (only numbers, names and pool places) beside macos/GROUP.tsv.xz, if its origin allows; or keep Darling's answers of an accepted state", "files": ["compat/calls/macos/appkit.cases.md5", "compat/calls/generate.py:166"]},
        {"id": "answers-factory-shell", "area": "answers", "title": f"factory/objc/scores.tsv: AppKit's {app['raw %']} % stands beside {app['echo %']} % for an empty shell that keeps what is set", "status": "measured", "measures": "factory/objc/ask.py here, scores.tsv, repair.py wanted", "misleads": "too good",
         "numbers": {"all frameworks": {k: all_[k] for k in ("questions", "nil %", "shell %", "echo %", "informative")}, "the committed scores": {k: s for k, s in fac["scores"].items() if s["the same recording"]}, "learned/fresh": {k: out["fresh"]["all"][k] for k in ("questions", "nil %", "shell %", "echo %", "informative")}},
         "reproduce": f"{TOOL} factory fresh", "repair": "Keep right, of, informative right, informative in scores.tsv, and rank by the last two (repair.py wanted)", "files": ["factory/objc/ask.py:533", "factory/repair.py:76"]},
        {"id": "answers-factory-uneven", "area": "answers", "title": "Two frameworks' scores can't be compared: the share of questions that say something differs widely", "status": "measured", "measures": "factory/objc/scores.tsv", "misleads": "too good",
         "numbers": {"least informative of those with 1000 questions, informative share %": {k: n.share(r["informative"], r["questions"]) for k, r in low}, "classes": len(fac["classes"]), "classes without one informative question": sum(c["informative"] == 0 for c in fac["classes"].values())},
         "reproduce": f"{TOOL} factory --frameworks 200", "repair": "Compare informative scores", "files": ["factory/objc/ask.py:533"]},
        {"id": "answers-factory-again", "area": "answers", "title": "A fifth of the factory's questions are the same history asked again, and each counts", "status": "measured", "measures": "factory/objc/ask.py score", "misleads": "too good",
         "numbers": {"questions": all_["questions"], "different": all_["unlike"], "repeated %": n.share(all_["questions"] - all_["unlike"], all_["questions"]), "looked at right after the making, with the same answer": all_["twice"]}, "reproduce": f"{TOOL} factory --json out/null_baseline.json (factory.all)",
         "repair": "Count each history once. Whether that raises or lowers Darling's score is open without its answers", "files": ["factory/objc/ask.py:533"]},
        {"id": "answers-factory-stale", "area": "answers", "title": f"{len(stale)} of {len(fac['scores'])} committed scores belong to another recording than the committed one; {len(fac['frameworks']) - len(fac['scores'])} frameworks have none", "status": "measured", "measures": "factory/objc/scores.tsv", "misleads": "blind to",
         "numbers": {"stale": {k: {"scored on": fac["scores"][k]["of"], "questions now": fac["frameworks"][k]["questions"]} for k in stale}, "scored": len(fac["scores"]), "recorded": len(fac["frameworks"])}, "reproduce": f"{TOOL} factory", "repair": "Run ask.py here all once and commit scores.tsv with the recording's hash (the fourth column)", "files": ["factory/objc/scores.tsv:1"]},
        {"id": "answers-real-weight", "area": "answers", "title": f"{w['selectors that hold half of the questions']} of {w['different selectors']} selectors hold half of the questions of real apps", "status": "measured", "measures": "factory/objc/retrace.py report", "misleads": "too good",
         "numbers": w, "reproduce": f"{TOOL} real --json out/null_baseline.json (real.weighting)", "repair": "Weighting doesn't change a shell's share much, so counting informative questions matters more than the weights", "files": ["factory/objc/retrace.py:44"]},
        {"id": "answers-darling-informative", "area": "answers", "title": "On the questions that say something, Darling's score for real apps may be some ten points below the quoted one", "status": "hypothesis", "measures": "factory/objc/retrace.py report", "misleads": "too good",
         "numbers": {"quoted %": right, "if every wrong answer were an informative one and all questions counted, informative %": n.share(then["informative"] - (100 - right) / 100 * then["questions"], then["informative"])},
         "reproduce": "python3 -B findings_answers.py", "settle": "null_baseline.py real --answers $LAB/factory/objc in the lab, on the answers of the run that gave the quoted number", "repair": "Report it beside the raw number", "files": ["STRATEGY.md:18"]},
    ])


if __name__ == "__main__": main()
