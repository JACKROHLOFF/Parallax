"""parallax mac: macOS itself as the measure, in as many versions as somebody wants to hold Darling against. docs/macs.md"""

from __future__ import annotations

import argparse
import json
import shlex
import sys
from collections import Counter
from dataclasses import asdict
from pathlib import Path

from . import fast, machines, macs, proving, recording, references

REFERENCES = Path("references")


def group_of(suite: str) -> str:
    return suite.removeprefix("calls-") if suite.startswith("calls-") else ""


def judged(group: str, darling: Path, folder: Path, like: str = "") -> tuple[list[references.Judged], list[references.Reference]]:
    """Darling's answers to the generated calls against all versions, without those that say nothing about Darling (lab/compat/calls/fine.tsv)"""
    import fnmatch
    some = recording.everything(folder)
    fine = [line.split("\t")[0] for line in (recording.CALLS / "fine.tsv").read_text().splitlines() if line and line[0] != "#"]
    names = {row[0]: f"{row[1]} {row[2]}{row[3]}" for row in (line.split("\t") for line in darling.with_suffix(".cases").read_text().splitlines())} if darling.with_suffix(".cases").exists() else {}
    skip = {key for key, name in names.items() if any(fnmatch.fnmatchcase(name, one) for one in fine)}
    return references.judge(some, f"calls-{group}", references.lines(darling.read_text(errors="replace")), like, lambda key: key in skip), [one for one in some if one.who["kind"] in macs.KINDS and f"calls-{group}" in one.suites]


def cmd_doctor(args) -> int:
    found = machines.doctor()
    for good, what, more in found:
        print(f"{'ok' if good else 'NO' if good is not None else '--':4} {what}" + (f": {more}" if more else ""))
    return 0 if all(good is not False for good, _, _ in found) else 1


def cmd_images(args) -> int:
    for one in machines.images() if args.all else {machines.order(one.version)[0]: one for one in reversed(machines.images())}.values():
        print(f"{one.version:8} {one.build:9} {one.size / 1e9:5.1f} GB  {one.url}")
    return 0


def cmd_list(args) -> int:
    for name, mac in macs.known().items():
        on = mac.how == "made" and machines.Running(mac.folder / "run").pid is not None
        print(f"{name:16} {mac.kind:8} {mac.how:8} " + (f"macOS {mac.about['version']} ({mac.about['build']})" + (", Intel programs too" if mac.about.get("intel") else "") if mac.about else shlex.join(mac.words)) + (", running" if on else "") + (", a spare one" if mac.spare else ""))
    for path in sorted(macs.HOME.glob("*/making/stage.json")):
        print(f"{path.parent.parent.name:16} virtual  made     unfinished: {json.loads(path.read_text())['stage'] or 'nothing done'}")
    return 0


def make(wanted: str, args, name: str = "") -> macs.Mac:
    file = getattr(args, "image", None)
    image = None if file else machines.find(wanted)
    name = name or getattr(args, "name", "") or f"macos-{image.version if image else wanted}"
    mac = machines.make(name, image, file, args.disk, args.cpus, args.memory, getattr(args, "keep_image", False), args.rosetta)
    print(f"{mac.name}: macOS {mac.about['version']} ({mac.about['build']}) is ready")
    return mac


def cmd_make(args) -> int:
    if (args.name or args.image) and len(args.versions) != 1:
        raise ValueError("--name and --image go with one version")
    for wanted in args.versions:
        make(wanted, args)
    return 0


def cmd_add(args) -> int:
    how, words = ("here", []) if args.here else ("command", ["ssh", "-o", "BatchMode=yes", args.ssh, "{script}"] if args.ssh else shlex.split(args.command))
    mac, who = macs.add(args.name, "virtual" if args.virtual else "native", how, words, args.begin, args.end, args.spare)
    print(f"{mac.name}: macOS {who.version} ({who.build}), {who.kind}, {who.machine}, {who.model}" + (", Intel programs too" if who.intel else "") + ("" if who.desktop else ". Nobody is signed in at its screen, so nothing with windows can be asked"))
    return 0


def cmd_up(args) -> int:
    mac = macs.get(args.name)
    if mac.how != "made":
        raise ValueError(f"{mac.name} isn't a machine that Parallax starts")
    machines.up(mac, *(["network=yes"] if args.network else []))
    print(f"{mac.name} is up, a fresh copy. parallax mac exec {mac.name} -- COMMAND")
    return 0


def cmd_down(args) -> int:
    machines.down(macs.get(args.name))
    return 0


def cmd_look(args) -> int:
    machines.look(args.name)
    return 0


def cmd_prove(args) -> int:
    return proving.tell(macs.get(args.name))


def cmd_remove(args) -> int:
    machines.remove(args.name)
    return 0


def cmd_exec(args) -> int:
    mac = macs.get(args.name)
    words = args.words[1:] if args.words[:1] == ["--"] else args.words
    if not words or args.words[0] in ("--ready", "--seconds"):  # argparse takes everything after the name for the command, and that would then run as one
        raise ValueError("parallax mac exec [--ready] [--seconds N] NAME -- COMMAND")
    script = f"cd / && exec {shlex.join(words)}" if len(words) > 1 else words[0]

    def hear(part: bytes) -> None:
        sys.stdout.buffer.write(part)
        sys.stdout.buffer.flush()

    def ask(line: macs.Line) -> int:
        said = line.run(script, seconds=args.seconds, hear=hear)
        sys.stderr.buffer.write(said.err)
        return said.code

    if args.ready:
        return ask(mac.line())
    with mac.session() as session:
        return ask(session.line)


def chosen(args) -> list[macs.Mac]:
    some = [macs.get(name) for name in args.on] if args.on else list(macs.known().values())
    if not some:
        raise ValueError("there is no Mac to ask yet: parallax mac make 15 26 27, or parallax mac add")
    return some


def finish(wrong: dict[str, str], args) -> int:
    page = report(args.to, None, 20)
    (args.to / "REPORT.md").write_text(page)
    print(f"{args.to / 'REPORT.md'}: what differs between them")
    for what, why in wrong.items():
        print(f"not recorded: {what}: {why}", file=sys.stderr)
    return 1 if wrong else 0


def cmd_record(args) -> int:
    return finish(recording.sweep(chosen(args), [recording.suite(name) for name in args.suites], args.to, args.rounds, tuple(args.processors), args.again, args.together), args)


def cmd_sweep(args) -> int:
    """All in one: make what is missing, ask what wasn't asked, say what differs"""
    some = []
    for wanted in args.versions:
        image = machines.find(wanted)
        some.append(next((mac for mac in macs.known().values() if mac.about.get("build") == image.build), None) or make(wanted, args))
    some += [macs.get(name) for name in args.on or []]
    return finish(recording.sweep(some, [recording.suite(name) for name in args.suites], args.to, args.rounds, tuple(args.processors), False, args.together), args)


def report(folder: Path, suites: list[str] | None, limit: int) -> str:
    some = recording.everything(folder)
    names = suites or sorted({name for one in some for name in one.suites})
    out = ["# What differs between versions of macOS", ""]
    for name in names:
        called = recording.calls_by_number(group_of(name)) if group_of(name) else {}
        out.append(references.page(references.compare(some, name), limit, lambda key, called=called: called.get(key, key)))
    return "\n".join(out)


def suite_name(name: str) -> str:
    return f"calls-{name}" if name in fast.GROUPS else name


def cmd_differences(args) -> int:
    names = [suite_name(name) for name in args.suites]
    print(report(args.references, names, args.limit))
    if args.json:
        some = recording.everything(args.references)
        found = {name: references.compare(some, name) for name in names or sorted({name for one in some for name in one.suites})}
        args.json.write_text(json.dumps({name: {"macs": [one.name for one in its.macs], "same": its.same, "unsteady": sorted(its.unsteady), "differences": [asdict(one) for one in its.differences]} for name, its in found.items()}, indent=1) + "\n")
    return 0


def cmd_judge(args) -> int:
    darling = args.darling or fast.WORK / f"calls/{args.group}.tsv"
    if not darling.exists():
        raise ValueError(f"Darling's answers aren't there ({darling}): parallax fast calls {args.group}")
    found, asked = judged(args.group, darling, args.references, args.like)
    counted = Counter(one.verdict for one in found)
    print(f"{args.group}: Darling against macOS {references.span({one.version for one in asked})}" + (f", to be like {args.like} where they differ" if args.like else ""))
    for verdict, meaning in references.VERDICTS.items():
        print(f"{counted[verdict]:6} {verdict}: {meaning}")
    called = recording.calls_by_number(args.group)
    for verdict in ("wrong", "wrong for all", "right for some"):
        some = [one for one in found if one.verdict == verdict][: args.limit]
        if some:
            print(f"\n{verdict}:")
        for one in some:
            print(f"  {called.get(one.key, one.key)}\n    Darling  {references.told(one.darling or 'ends')}")
            for answer in dict.fromkeys(one.answers.values()):
                print(f"    {references.span({other.version for other in asked if one.answers.get(other.name) == answer}):8} {references.told(answer)}")
    if args.json:
        args.json.write_text(json.dumps([asdict(one) for one in found], indent=1) + "\n")
    return 0


def commands(command) -> None:
    """Adds them all. command: as in __main__"""
    one = command("mac", lambda args: args.does(args), "macOS itself as the measure: make and ask Macs of many versions, virtual and native ones, and see what differs.")
    some = one.add_subparsers(required=True, metavar="WHAT")

    def what(name, function, text):
        sub = some.add_parser(name, help=text, description=text[0].upper() + text[1:] + ".")
        sub.set_defaults(does=function)
        return sub

    def size(sub):
        sub.add_argument("--disk", type=int, default=machines.DISK, metavar="GB", help="at most; it only takes what it needs (default: %(default)s)")
        sub.add_argument("--cpus", type=int, default=machines.CPUS, help="(default: %(default)s)")
        sub.add_argument("--memory", type=int, default=machines.MEMORY, metavar="GB", help="(default: %(default)s)")
        sub.add_argument("--rosetta", action="store_true", help="fetch Rosetta into it, so that it answers Intel programs, too, as Darling runs them. You accept Apple's licence for it")

    def asking(sub):
        sub.add_argument("--on", nargs="+", metavar="NAME", help="these Macs" + (" (default: all)" if sub.prog.endswith("record") else ", too, such as a native one"))
        sub.add_argument("--to", type=Path, default=REFERENCES, metavar="FOLDER", help="(default: %(default)s)")
        sub.add_argument("--rounds", type=int, default=recording.ROUNDS, help="what doesn't answer the same each time is set apart (default: %(default)s)")
        sub.add_argument("--processors", nargs="+", choices=recording.PROCESSORS, default=recording.PROCESSORS, help="as which kind of program (default: all that the Mac can run)")
        sub.add_argument("--together", type=int, choices=(1, 2), default=2, help="machines at a time (default: %(default)s, as many as Apple allows)")

    suites = "foundation, appkit (generated calls), asked, differences (programs of this repository), or a folder with programs of your own"
    what("doctor", cmd_doctor, "is everything there to make macOS machines on this computer?")
    sub = what("images", cmd_images, "which versions of macOS can be made, and where Apple keeps them")
    sub.add_argument("--all", action="store_true", help="every release, not only the newest of each version")
    sub = what("make", cmd_make, "make a machine for each of these versions, from Apple's own image. Nothing to click; goes on where it was interrupted")
    sub.add_argument("versions", nargs="+", metavar="VERSION", help="27, 15.6, or a build such as 24G90")
    sub.add_argument("--name", help="(default: macos-VERSION)")
    sub.add_argument("--image", type=Path, metavar="FILE", help="a restore image that you have, e.g. of a version that is too new for our list")
    sub.add_argument("--keep-image", action="store_true", help="don't delete the image (up to 27 GB) afterwards")
    size(sub)
    sub = what("add", cmd_add, "register a Mac that is there already: this one, one behind ssh, or a machine of another tool")
    sub.add_argument("name")
    way = sub.add_mutually_exclusive_group(required=True)
    way.add_argument("--here", action="store_true", help="this Mac")
    way.add_argument("--ssh", metavar="USER@HOST", help="with a key, since nobody can type a password")
    way.add_argument("--command", metavar="COMMAND", help="runs a shell script on it, which stands where {script} does, or at the end")
    sub.add_argument("--virtual", action="store_true", help="it is a virtual machine. It is asked, too, and has to agree")
    sub.add_argument("--begin", default="", metavar="COMMAND", help="starts it, if it isn't always there")
    sub.add_argument("--end", default="", metavar="COMMAND", help="ends it")
    sub.add_argument("--spare", action="store_true", help="nobody's files are on it: a machine that is thrown away, or an installation only for this. Then programs may run outside of a sandbox. Never for a Mac that somebody uses")
    what("list", cmd_list, "the Macs that can be asked")
    sub = what("record", cmd_record, "put questions to Macs, and keep the answers. Only what is missing, unless --again")
    sub.add_argument("suites", nargs="+", metavar="SUITE", help=suites)
    sub.add_argument("--again", action="store_true")
    asking(sub)
    sub = what("sweep", cmd_sweep, "all in one: make the machines that are missing, ask what wasn't asked, say what differs. Goes on where it was interrupted")
    sub.add_argument("versions", nargs="+", metavar="VERSION", help="as for make")
    sub.add_argument("--suites", nargs="+", default=["foundation", "appkit", "asked", "differences"], metavar="SUITE", help=suites + " (default: all four of ours)")
    asking(sub)
    size(sub)
    sub = what("differences", cmd_differences, "what differs between the Macs that answered, and whether the version is the reason")
    sub.add_argument("suites", nargs="*", metavar="SUITE", help="(default: all)")
    sub.add_argument("--references", type=Path, default=REFERENCES, metavar="FOLDER", help="(default: %(default)s, and what the lab recorded before)")
    sub.add_argument("--limit", type=int, default=20)
    sub.add_argument("--json", type=Path, metavar="FILE", help="everything, for programs")
    sub = what("judge", cmd_judge, "Darling's answers against all versions at once: which are wrong by any of them, and which only by some")
    sub.add_argument("group", choices=fast.GROUPS)
    sub.add_argument("--darling", type=Path, metavar="FILE", help="its answers (default: the last ones of fast calls)")
    sub.add_argument("--like", default="", metavar="VERSION", help="which macOS Darling should be like where the versions differ")
    sub.add_argument("--references", type=Path, default=REFERENCES, metavar="FOLDER", help="(default: %(default)s, and what the lab recorded before)")
    sub.add_argument("--limit", type=int, default=5)
    sub.add_argument("--json", type=Path, metavar="FILE", help="everything, for programs")
    sub = what("up", cmd_up, "start a fresh copy of a machine, and leave it running")
    sub.add_argument("name")
    sub.add_argument("--network", action="store_true", help="with a network. Usually there is none")
    sub = what("exec", cmd_exec, "run a command on a Mac")
    sub.add_argument("name")
    sub.add_argument("--ready", action="store_true", help="it runs already (up): don't start a copy for this")
    sub.add_argument("--seconds", type=float, default=300)
    sub.add_argument("words", nargs=argparse.REMAINDER, metavar="-- COMMAND")
    for name, function, text in (("down", cmd_down, "switch a machine's copy off and throw it away"), ("look", cmd_look, "show the screen of a copy, also of a machine that isn't finished"), ("prove", cmd_prove, "can this Mac's answers be relied on? Checks on the real one what tests elsewhere can only play. Do this once after make or add"), ("remove", cmd_remove, "forget a Mac. A machine is deleted with it")):
        what(name, function, text).add_argument("name")
