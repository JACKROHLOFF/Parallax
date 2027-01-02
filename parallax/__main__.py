"""The commands. ``parallax --help``"""

from __future__ import annotations

import argparse
import json
import os
import random
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from pathlib import Path

from . import __doc__ as purpose
from . import bisect, build, campaign, case, cycle, fast, find, mend, repair, report, runner, runs, screen, survey, system, trial, twin, verdict
from .runner import Layer

CODES = {"harmful": 1, "open": 2}  # what a comparison ends with; 3: it couldn't be done


def cmd_survey(args) -> int:
    system = survey.System.read(args.system, args.arch)
    print(f"{len(system.images)} libraries read from {', '.join(map(str, args.system))}")
    per_app = {app.stem: survey.gaps(app, system, args.arch) for app in args.apps}
    for app, some in per_app.items():
        needed = sum(not gap.weak for gap in some)
        print(f"  {app}: " + (f"{needed} missing" if needed else "the loader finds everything") + (f", {len(some) - needed} optional" if len(some) > needed else ""))
    ranked = [(gap, users) for gap, users in survey.rank(per_app) if args.optional or not gap.weak]
    for gap, users in ranked[: args.limit]:
        where = f"is only in {gap.hint}" if gap.kind == "elsewhere" else f"from {gap.library}" if gap.kind == "symbol" else "(the whole library)"
        print(f"{len(users):4}  {gap.name}  {where}  [{', '.join(users[:4])}{', ...' if len(users) > 4 else ''}]")
    if len(ranked) > args.limit:
        print(f"... and {len(ranked) - args.limit} more (--limit)")
    return 0


def how(args) -> dict:
    """What run, trial and calibrate have in common."""
    if missing := screen.Display().missing:
        print(f"windows can't be looked at from outside: {missing} not found", file=sys.stderr)
    seconds = args.seconds or (600 if args.explore else 30)
    return {"seconds": seconds, "explorer": build.explorer(args.arch) if args.explore else None, "functions": args.functions, "keep_home": args.keep_home}


def cmd_run(args) -> int:
    layer, common = Layer.named(args.layer, args.prefix), how(args)
    for app in args.apps:
        for number in range(args.times):
            log = args.logs / f"{app.stem}-{args.version}-{time.strftime('%Y%m%dT%H%M%S')}.log" if args.logs else None
            if log:
                log.parent.mkdir(parents=True, exist_ok=True)
            picture = args.pictures / f"{app.stem}-{args.version}.png" if args.pictures else None
            if picture:
                picture.parent.mkdir(parents=True, exist_ok=True)
            result = runner.run(app, args.version, layer, log_to=log, picture_to=picture, damage=args.damage, **common)
            runs.append(args.record, result)
            held = [name for name, held in result.facts.items() if held]
            print(f"{result.app} {number + 1}/{args.times}: " + (f"not measured: {result.trouble}" if result.trouble else f"{len(held)} of {len(result.facts)} facts hold" if args.explore else ", ".join(held) or "nothing held"))
            if args.explore and args.verbose:
                print("\n".join(f"    {'+' if held else '-'} {name}" for name, held in result.facts.items()))
            for cause in result.causes[:8]:
                print(f"    {cause}")
    return 0


def show(account: verdict.Account, limit: int) -> int:
    print(f"{account.verdict()}: {account.total} facts, " + ", ".join(f"{len(some)} {name}" for name, some in account.facts.items() if some))
    for kind in ("worse", "open", "better", "perhaps better"):
        ranked = sorted(account.facts[kind], key=lambda fact: -account.doubt.get(fact, 0))
        for fact in ranked[:limit]:
            doubt = f"  ({account.doubt[fact]:.0%} likely a loss)" if fact in account.doubt else ""
            print(f"  {kind}: {fact[0]}: {fact[1]}{doubt}")
        if len(ranked) > limit:
            print(f"  {kind}: {len(ranked) - limit} more (--limit)")
    for title, some in (("cause gone", account.causes_gone), ("new cause", account.causes_new)):
        for app, names in list(some.items())[:limit]:
            print(f"  {title}: {app}: {names[0][:150]}{f' and {len(names) - 1} more' if len(names) > 1 else ''}")
        if len(some) > limit:
            print(f"  {title}: {len(some) - limit} more applications (--limit)")
    for app, why in account.not_measured.items():
        print(f"  not measured: {app}: {why}")
    up, down = (len(account.leaning[way]) for way in ("better", "worse"))
    if up + down > 1:
        print(f"as a whole: {up} applications lean towards better, {down} towards worse; so uneven by chance: {verdict.chance_of_lean(up, down):.1g}")
    if account.fewest_runs:
        odds = ", ".join(f"{verdict.chance_to_miss(rate, account.fewest_runs):.0%} if it shows in {rate:.0%} of the runs" for rate in (0.5, 0.25))
        print(f"with {account.fewest_runs} runs a breakage would have been missed: {odds}")
    return CODES.get(account.verdict(), 0)


def cmd_compare(args) -> int:
    harm = verdict.PRIOR_FOREIGN if args.reference else verdict.PRIOR_HARM
    return show(verdict.compare(runs.load(args.before), runs.load(args.after), frozenset(args.wanted), harm), args.limit)


def cmd_trial(args) -> int:
    sides = trial.Side(Layer.named(args.before, args.before_prefix)), trial.Side(Layer.named(args.after, args.after_prefix))
    return show(trial.trial(args.apps, *sides, args.folder, args.least, args.most, **how(args)), args.limit)


def cmd_calibrate(args) -> int:
    accounts = trial.calibrate(args.apps, Layer.named(args.layer, args.prefix), args.folder, tuple(args.damage or trial.DAMAGE), least=args.least, most=args.most, **how(args))
    for what, account in accounts:
        # An honest "nothing" and a miss look the same from here: whether an application uses a method isn't known.
        lost, asked = len(account.facts["worse"]), len(account.facts["open"])
        print(f"{account.verdict():20} {lost:4} facts called lost, {asked:3} open of {account.total}  {what}")
    return 0 if not accounts[0][1].facts["worse"] else 1


def cmd_case(args) -> int:
    some = [run for file in args.records for run in runs.load(file)]
    if args.cause:
        print(case.write(some, args.cause, args.logs))
    else:
        if not case.causes(some):
            print(f"no causes in {len(some)} runs")
        for cause, apps in case.causes(some)[: args.limit]:
            print(f"{len(apps):4}  {cause}  [{', '.join(apps[:4])}{', ...' if len(apps) > 4 else ''}]")
    return 0


def cmd_repair(args) -> int:
    common, words = how(args), {}
    sides = trial.Side(Layer.named(args.before, args.before_prefix)), trial.Side(Layer.named(args.after, args.after_prefix))

    def judge() -> str:
        account = trial.trial(args.apps, *sides, args.folder, args.least, args.most, **common)
        show(account, 20)
        return words.setdefault("verdict", account.verdict())

    outcome = repair.attempt(args.case.read_text(), args.source, args.agent, args.build, args.name, [app.stem for app in args.apps], judge)
    print(f"{outcome}: the change, if there is one, is on the branch parallax/{args.name}")
    return CODES.get(outcome, 0 if outcome in ("better", "no difference proven") else 3)


def cmd_bisect(args) -> int:
    commits, common = bisect.commits(args.source, args.good, args.bad), how(args)
    if len(commits) < 2:
        raise ValueError("there is no change between the two")
    args.folder.mkdir(parents=True, exist_ok=True)
    before = subprocess.run(["git", "-C", str(args.source), "rev-parse", "--abbrev-ref", "HEAD"], capture_output=True, text=True).stdout.strip()
    before = commits[0] if before == "HEAD" else before
    history = bisect.History(args.source, commits, args.build, args.layer, args.folder)
    file = lambda version: args.folder / f"{commits[version][:12]}.jsonl"
    ask = lambda run: bisect.holds(run, args.fact, args.cause)
    print(f"{len(commits) - 1} changes; the question: " + (f'no cause with "{args.cause}"' if args.cause else args.fact))

    def look(version: int) -> bool | None:
        layer = history.make(version)
        if layer is None:
            print(f"  {commits[version][:12]} can't be built: {args.folder}/build-{commits[version][:12]}.log")
            return None
        result = runner.run(args.app, commits[version], Layer.named(layer, args.prefix), **common)
        runs.append(file(version), result)
        if ask(result) is None:
            print(f"  {commits[version][:12]}: not measured: {result.trouble or 'the run was cut short before that'}")
        return ask(result)

    known = lambda version: [held for run in runs.load(file(version)) if run.app == args.app.stem and (held := ask(run)) is not None] if file(version).exists() else []
    try:
        found = bisect.bisect(len(commits), look, known, lambda: frozenset(history.made), most=args.most)
    finally:
        subprocess.run(["git", "-C", str(args.source), "checkout", "--quiet", before])
    if found.kind == "open":
        print(f"open: after {found.count} runs the first and the last version don't surely differ in this")
        return CODES["open"]
    print(f"{found.kind} by one of these, after {found.count} runs:")
    for change, chance in found.suspects[: args.limit]:
        print(f"  {chance:4.0%}  {history.subject(change)}")
    if found.skipped:
        print(f"  {len(found.skipped)} versions couldn't be built or measured")
    return 0 if found.suspects[0][1] >= bisect.SURE else CODES["open"]


def cmd_report(args) -> int:
    sides = [runs.load(args.before)] + ([runs.load(args.after)] if args.after else [])
    page = report.page(sides, args.pictures or [], args.title)
    args.out.write_text(page)
    print(f"{args.out}: {len({run.app for side in sides for run in side})} applications, {len(page) // 1024} KB, one file that opens without a network")
    return 0


def cmd_build(args) -> int:
    out = build.build(args.source, args.out or args.source.with_suffix(""), args.arch) if args.source else build.explorer(args.arch)
    print(out)
    return 0


def cmd_mend(lab: fast.Lab, args) -> int:
    if args.what == "repair" and args.attempts < 1:
        raise ValueError("--attempts must be positive")
    measure = mend.Measure(lab)
    before = mend.known_state(lab, measure)
    if args.what == "failing":
        names = before.failing
        if args.draw:
            names = random.Random(args.seed).sample(names, min(args.draw, len(names)))
        print("\n".join(names))
        print(f"{len(before.passing)} of Darling's tests pass, {len(before.failing)} don't, {len(before.unsteady)} change from run to run", file=sys.stderr)
        return 0
    good = True
    for name in args.tests:
        for one in mend.series(name, measure, before, args.agent, args.minutes, args.attempts):
            kept = mend.record(args.out, one, args.agent)
            print(f"{one.outcome:30} {name}\n{'':30} {mend.OUTCOMES[one.outcome]}" + (f"\n{'':30} {one.detail}" if one.detail else ""))
            if one.sealed:
                print(f"{'':30} sealed calls: {one.sealed['right']} of {one.sealed['asked']} are right now")
            for remark in one.remarks:
                print(f"{'':30} to be read by a person: {remark}")
            for lost in one.lost[:10]:
                print(f"{'':30} lost: {lost}")
            print(f"{'':30} {kept}", flush=True)
        good &= one.outcome == "repaired"
    return 0 if good else 1


def cmd_find(args) -> int:
    if args.what == "confirm":
        paths = sorted({path for given in args.cases for path in (given.glob("*.json") if given.is_dir() else [given.with_suffix(".json")])})
        with ThreadPoolExecutor(max(1, (os.cpu_count() or 2) // 2)) as pool:
            said = list(pool.map(find.confirm, [path.with_suffix(".m") for path in paths]))
        cases = [find.load(path) for path in paths]
        for path, one, one.checked in zip(paths, cases, said):
            find.keep(path.parent, one)
            print(f"{one.checked['result']:16} {one.name}" + (f"\n{'':16} {one.checked['said'][:300]}" if one.checked["said"] else ""))
        print(find.summary(cases), file=sys.stderr)
        return 0
    lab = fast.Lab(args.work)
    lab.compile()
    asked = lab.call("bash", fast.HERE / "calls.sh", args.group, env={"TOP": "0"}, capture_output=True, text=True, errors="replace")
    if asked.returncode:
        raise ValueError("the recorded calls got no answers, so there is nothing to compare:\n" + "\n".join(asked.stderr.splitlines()[-5:]))
    table = find.Table(args.group, lab.work / "calls", json.loads(args.sent.read_text()) if args.sent else None)
    drawn = find.draw(table, args.draw, args.seed, args.least, args.classes)
    for one, *texts in drawn:
        print(f"{find.keep(args.out, one, *texts)}  {one.method}: {len(one.shown)} shown, {len(one.sealed)} sealed")
    print(f"{len(drawn)} tests. Before one is worth anything, a Mac has to pass it: parallax fast confirm {args.out}", file=sys.stderr)
    return 0


def cmd_fast(args) -> int:
    if args.what in ("find", "confirm"):
        return cmd_find(args)
    if args.what == "setup":
        if gone := fast.missing():
            print("missing: " + ", ".join(gone) + "\non Ubuntu 24.04:  sudo apt install " + " ".join(sorted(set(gone.values()))), file=sys.stderr)
            if not args.anyway:
                return 3
        lab = fast.Lab(args.work, args.source)
        if not lab.setup():
            return 3
        if broken := lab.compile(quiet=True):
            print(f"{len(broken)} files of Darling don't compile here: the lab works, but not all of it. The first: {broken[0]}", file=sys.stderr)
            return 2
        print("ready. Try:  parallax fast run examples/hello.m")
        return 0
    lab = fast.Lab(args.work)
    if args.what == "campaign":
        log = campaign.run(mend.Measure(lab), args.agent, args.out, args.budget, args.attempts, args.minutes, args.resume)
        return 0 if not log["queue"] and not mend.State(**log["state"]).failing else 1
    if args.what in ("failing", "repair"):
        return cmd_mend(lab, args)
    broken = lab.compile()
    if broken and args.what == "prove":
        print(f"{len(broken)} files of Darling don't compile here, so a test can fail for that reason alone. The first: {broken[0]}", file=sys.stderr)
    if args.what != "prove":
        for line in broken[:10]:
            print("doesn't compile:", line, file=sys.stderr)
        return lab.run(args.program, args.words) if args.what == "run" else lab.calls(args.group, args.classes)
    known, proofs = lab.compiled(), []
    for patch in args.patches:
        proofs.append(one := lab.prove(patch, broken, known))
        print(f"{one.verdict:20} {patch}" + (f"\n{'':20} {one.detail}" if one.detail and one.verdict != "proven" else ""), flush=True)
        if args.json:
            args.json.write_text(json.dumps([asdict(proof) for proof in proofs], indent=1) + "\n")
    lab.compile(quiet=True)
    return 0 if all(proof.verdict == "proven" for proof in proofs) else 1


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="parallax", description=purpose)
    commands = parser.add_subparsers(required=True, metavar="COMMAND")

    def command(name: str, function, text: str) -> argparse.ArgumentParser:
        one = commands.add_parser(name, help=text, description=text)
        one.set_defaults(run=function)
        return one

    def looks(one, explore=True):
        one.add_argument("--explore", action=argparse.BooleanOptionalAction, default=explore, help="try every menu item and control (default: %(default)s)")
        one.add_argument("--functions", type=int, default=200, metavar="N", help="with --explore: so many at most (default: %(default)s)")
        one.add_argument("--seconds", type=float, help="for one run (default: 30, with --explore at most 600)")
        one.add_argument("--keep-home", action="store_true", help="let applications use the home folder and the settings that are there (default: an empty one for each run)")
        one.add_argument("--arch", default="x86_64", choices=build.ARCHS, help="processor of the applications (default: %(default)s)")

    def layer(one):
        one.add_argument("--layer", metavar="LAYER", help="the program darling of an installation, or a command with {environment} and {executable} in it (default: the installed Darling; on a Mac the Mac itself)")
        one.add_argument("--prefix", type=Path, metavar="FOLDER", help="Darling's folder for the state of its Mac (DPREFIX)")

    def pair(one):
        for side in ("before", "after"):
            one.add_argument(f"--{side}", required=True, metavar="LAYER", help="as --layer of run")
            one.add_argument(f"--{side}-prefix", type=Path, metavar="FOLDER", help="its DPREFIX: the two shouldn't share one")
        turns(one)

    def turns(one):
        one.add_argument("--folder", type=Path, required=True, help="for the runs and logs; an interrupted trial goes on from there")
        one.add_argument("--least", type=int, default=3, help="runs on each side in any case (default: %(default)s)")
        one.add_argument("--most", type=int, default=12, help="runs on each side at most (default: %(default)s)")

    one = command("survey", cmd_survey, "What do these applications need that the system doesn't offer? Runs nothing.")
    one.add_argument("apps", nargs="+", type=Path)
    one.add_argument("--system", action="append", type=Path, required=True, help="what programs see as /, e.g. /usr/libexec/darling; several are layers, the first wins")
    one.add_argument("--arch", default="x86_64", choices=("x86_64", "arm64", "i386"))
    one.add_argument("--limit", type=int, default=40)
    one.add_argument("--optional", action="store_true", help="also what programs start without (weak references)")

    one = command("run", cmd_run, "Start applications and write down what they show and do.")
    one.add_argument("apps", nargs="+", type=Path)
    one.add_argument("--record", type=Path, required=True, help="file that the runs are added to")
    one.add_argument("--version", required=True, help="your name for this version of the layer")
    one.add_argument("--times", type=int, default=3, help="applications don't behave the same every time (default: %(default)s)")
    one.add_argument("--logs", type=Path, metavar="FOLDER", help="keep all that the applications write")
    one.add_argument("--pictures", type=Path, metavar="FOLDER", help="keep a picture of each application's windows, for report")
    one.add_argument("--damage", metavar="METHOD", help='this method does nothing, e.g. "-[NSAlert runModal]": an experiment')
    one.add_argument("--verbose", action="store_true", help="every fact")
    layer(one)
    looks(one)

    one = command("compare", cmd_compare, "Did a change help, and did it break anything? Ends with 1 if harmful, 2 if open.")
    one.add_argument("before", type=Path)
    one.add_argument("after", type=Path)
    one.add_argument("--reference", action="store_true", help="BEFORE was recorded on macOS itself: expect many differences")
    one.add_argument("--wanted", nargs="*", default=[], metavar="APP", help="applications that the change was made for")
    one.add_argument("--limit", type=int, default=20)

    one = command("trial", cmd_trial, "Run two versions in turns until the judge is sure. Ends like compare.")
    one.add_argument("apps", nargs="+", type=Path)
    pair(one)
    one.add_argument("--limit", type=int, default=20)
    looks(one)

    one = command("calibrate", cmd_calibrate, "Would these applications notice a breakage? The layer against itself, whole and with planted damage.")
    one.add_argument("apps", nargs="+", type=Path)
    one.add_argument("--damage", action="append", metavar="METHOD", help=f"a method that is to do nothing; several times (default: {', '.join(trial.DAMAGE)})")
    layer(one)
    turns(one)
    looks(one)

    one = command("case", cmd_case, "List the causes in some records, the most shared first, or write one of them up for whoever repairs it.")
    one.add_argument("records", nargs="+", type=Path)
    one.add_argument("--cause", metavar="WORDS", help="write up the most shared cause with these words in it")
    one.add_argument("--logs", type=Path, metavar="FOLDER", help="where run or trial kept the logs")
    one.add_argument("--limit", type=int, default=40)

    one = command("report", cmd_report, "One page to look at: what works, what changed, what stops the rest.")
    one.add_argument("before", type=Path, help="the only version, or the first of two")
    one.add_argument("after", type=Path, nargs="?")
    one.add_argument("--pictures", type=Path, action="append", metavar="FOLDER", help="what run --pictures or trial kept; several times")
    one.add_argument("--title", default="What works on this version")
    one.add_argument("--out", type=Path, default=Path("report.html"))

    one = command("bisect", cmd_bisect, "Which change did it? Also for what doesn't happen every time.")
    one.add_argument("app", type=Path, help="an application, or any program: by default the question is whether it ends without an error")
    one.add_argument("--source", type=Path, required=True, help="git checkout of the layer's source, without uncommitted changes")
    one.add_argument("--good", required=True, metavar="REVISION", help="the older version")
    one.add_argument("--bad", default="HEAD", metavar="REVISION", help="the newer version (default: HEAD). Works the other way round, too: what repaired it?")
    one.add_argument("--build", required=True, metavar="COMMAND", help="builds what is checked out; runs in the source, with the commit in $PARALLAX_COMMIT. If it fails, that version is left out")
    one.add_argument("--layer", required=True, metavar="LAYER", help="as --layer of run: what the build made. With {commit} in it, every build is kept")
    one.add_argument("--prefix", type=Path, metavar="FOLDER", help="Darling's folder for the state of its Mac (DPREFIX)")
    one.add_argument("--fact", default="goes on or ends by itself without an error", help="what to ask, in the words of run --verbose (default: %(default)s)")
    one.add_argument("--cause", metavar="WORDS", help="ask instead whether a cause with these words is absent")
    one.add_argument("--folder", type=Path, required=True, help="for the runs and logs; an interrupted search goes on from there")
    one.add_argument("--most", type=int, default=120, help="runs in all (default: %(default)s)")
    one.add_argument("--limit", type=int, default=10)
    looks(one, explore=False)

    one = command("cycle", lambda args: cycle.execute(args, how), "Find a missing application effect, try repairs and retest it alongside other apps. Never merges.")
    one.add_argument("apps", nargs="*", type=Path, help="reference applications and any extra regression checks")
    one.add_argument("--reference", type=Path, help="at least three complete exploratory runs on a known good system per target app")
    one.add_argument("--folder", type=Path, required=True, help="new folder for this experiment")
    one.add_argument("--goal", help="focus on one exact APP=EFFECT from the reference")
    one.add_argument("--recorded", type=Path, help="plan from previous runs instead of launching apps")
    one.add_argument("--candidate", type=Path, help="judge these runs against --recorded")
    one.add_argument("--before", help="unchanged layer, as in run --layer")
    one.add_argument("--after", help="candidate layer with {source} for the temporary checkout")
    one.add_argument("--source", type=Path, help="local Git checkout to copy for each repair")
    choices = one.add_mutually_exclusive_group()
    choices.add_argument("--agent", help="trusted command that reads the task on stdin and edits the copy")
    choices.add_argument("--patch", type=Path, action="append", help="try this patch instead, one per attempt")
    one.add_argument("--build", help="trusted build and test command in the copy")
    one.add_argument("--attempts", type=int, default=1, help="maximum attempts (default 1)")
    one.add_argument("--minutes", type=float, default=15, help="agent time limit per attempt")
    one.add_argument("--build-minutes", type=float, default=90, help="build time limit per attempt")
    one.add_argument("--rounds", type=int, default=8, help="paired rounds per application (minimum 4)")
    looks(one)

    one = command("repair", cmd_repair, "EXPERIMENT: let a coding agent write a repair, then screen, build and try it. Nothing is merged.")
    one.add_argument("case", type=Path, help="what parallax case wrote")
    one.add_argument("apps", nargs="+", type=Path, help="applications to judge it by: those of the case and, above all, others")
    one.add_argument("--source", type=Path, required=True, help="git checkout of the layer's source")
    one.add_argument("--agent", required=True, metavar="COMMAND", help="reads the task from its input and works in the source")
    one.add_argument("--build", required=True, metavar="COMMAND", help="makes the version that --after starts; runs in the source")
    one.add_argument("--name", required=True, help="the change goes to the branch parallax/NAME")
    pair(one)
    looks(one)

    one = command("fast", cmd_fast, "Darling's Foundation and AppKit without building Darling: try a change in seconds. Works from a clone of Parallax.")
    some = one.add_subparsers(dest="what", required=True, metavar="WHAT")
    for name, text in {
        "setup": "compile Darling's source once, some minutes",
        "run": "compile what changed in Darling, then run a program of yours",
        "calls": "compare Darling's answers with those of macOS",
        "prove": "does a patch's own test fail without it and pass with it? The source is as before afterwards",
        "failing": "which of Darling's own tests fail here, each time? Measures everything twice the first time",
        "find": "EXPERIMENT: write tests from calls that Darling answers otherwise than macOS. Some calls of each method stay sealed",
        "confirm": "on a Mac: does macOS pass the tests that find wrote? In a sandbox without a network and without writing",
        "campaign": "discover failures and accumulate a replayed patch across multiple agent calls",
        "repair": "EXPERIMENT: let a coding agent repair what makes one of Darling's own tests fail, and judge its change. Nothing is merged",
    }.items():
        sub = some.add_parser(name, help=text, description=text[0].upper() + text[1:] + ".")
        sub.add_argument("--work", type=Path, default=fast.WORK, metavar="FOLDER", help="for the objects, about 1 GB (default: %(default)s)")
        if name == "setup":
            sub.add_argument("--source", type=Path, required=True, metavar="FOLDER", help="Darling's source with its submodules. You can edit it afterwards; setup itself may add links to headers")
            sub.add_argument("--anyway", action="store_true", help="also when something is missing on this computer")
        elif name == "run":
            sub.add_argument("program", type=Path, help="a source file (.m or .c) that uses Foundation or AppKit")
            sub.add_argument("words", nargs="*", help="for the program")
        elif name == "calls":
            sub.add_argument("group", choices=fast.GROUPS)
            sub.add_argument("classes", nargs="?", default="", metavar="CLASS,CLASS", help="only these")
        elif name == "find":
            sub.add_argument("group", choices=["foundation"])
            sub.add_argument("classes", nargs="?", default="", metavar="CLASS,CLASS", help="only these")
            sub.add_argument("--draw", type=int, metavar="N", help="only N methods, by lot")
            sub.add_argument("--seed", default="1", help="the same seed draws the same ones (default: %(default)s)")
            sub.add_argument("--sent", type=Path, metavar="FILE", help="JSON: how many applications send each message")
            sub.add_argument("--least", type=int, default=0, metavar="N", help="only messages that at least N of them send")
            sub.add_argument("--out", type=Path, default=Path("cases"), metavar="FOLDER", help="(default: %(default)s)")
        elif name == "confirm":
            sub.add_argument("cases", nargs="+", type=Path, metavar="CASE", help="what find wrote: files or folders. The answer is written beside them")
        elif name == "failing":
            sub.add_argument("--draw", type=int, metavar="N", help="only N of them, by lot")
            sub.add_argument("--seed", type=int, default=1, help="the same seed draws the same ones (default: %(default)s)")
        elif name == "campaign":
            sub.add_argument("--agent", required=True, help="trusted command reading a task from stdin inside Darling's source")
            sub.add_argument("--budget", required=True, type=int, help="maximum agent invocations this run")
            sub.add_argument("--attempts", type=int, default=2, help="maximum attempts per target (default 2)")
            sub.add_argument("--minutes", type=float, default=30, help="minutes per invocation")
            sub.add_argument("--out", required=True, type=Path, help="fresh results folder outside the source")
            sub.add_argument("--resume", action="store_true", help="verify and continue a previous run")
        elif name == "repair":
            sub.add_argument("tests", nargs="+", metavar="TEST", help="as fast failing names them, or files that fast find wrote and a Mac has passed")
            sub.add_argument("--agent", required=True, metavar="COMMAND", help="reads a task from its input and works in the current folder, which is Darling's source. It isn't walled in: that is up to you")
            sub.add_argument("--attempts", type=int, default=1, help="maximum agent calls per test, feeding back measured failures (default: %(default)s)")
            sub.add_argument("--minutes", type=float, default=30, help="for the agent, each time (default: %(default)g)")
            sub.add_argument("--out", type=Path, default=Path("attempts"), metavar="FOLDER", help="a record of each attempt, and its patch (default: %(default)s)")
        else:
            sub.add_argument("patches", nargs="+", type=Path)
            sub.add_argument("--json", type=Path, metavar="FILE", help="write the results there, too")

    one = command("build", cmd_build, "Build the explorer, or a small Objective-C program of your own, for macOS. Needs clang and lld, no SDK.")
    one.add_argument("source", nargs="?", type=Path)
    one.add_argument("--out", type=Path)
    one.add_argument("--arch", default="x86_64", choices=build.ARCHS)

    system.arguments(command("system", system.cmd, "Rebuild a whole subsystem after macOS: ask it at random by the thousand, prove its rules, hold Darling to them. docs/systems.md"))

    twin.arguments(command("twin", twin.cmd, "The same real task on macOS and on the layer: is the work done and kept, and where do they first differ?"))

    args = parser.parse_args(argv)
    try:
        return args.run(args)
    except (OSError, ValueError) as error:
        print(f"parallax: {error}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
