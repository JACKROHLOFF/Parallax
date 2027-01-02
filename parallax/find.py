"""From a difference between macOS and Darling to a test, with nobody in between.

macOS was asked thousands of generated calls, and its answers are kept (lab/compat/calls). Where Darling answers otherwise, this
writes some of a method's calls down as a test in Darling's manner. The other calls of that method stay sealed: a change that only
learns the shown answers by heart fails them. A test is worth nothing before a real Mac has passed it: that is `confirm`, and it
also catches every answer that was read wrongly here.
"""

from __future__ import annotations

import fnmatch
import functools
import json
import math
import os
import platform
import random
import re
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, field
from pathlib import Path

CALLS = Path(__file__).resolve().parent.parent / "lab/compat/calls"
SHOWN = 4  # so many of the calls that differ stand in the test, at most half of them
GUARDS = 3  # and so many that Darling answers rightly already
TIMES = 3
# Their answers belong to a computer and its user, not to a method.
PLACES = re.compile(r"NSBundle|NSFileManager|NSUserDefaults|NSProcessInfo|NSNotificationCenter|NSUndoManager|NSAppleEvent.*|NSOperationQueue|NSFileVersion|NSFileWrapper|NSUserActivity|NSCache|NSTimer")
NOT_SAID = re.compile(r"^(|absent|no class|no receiver|throws|other arguments|argument .*|ends.*)$")
LOCAL = re.compile(r"/Users|/var/folders|/private|/tmp|calls-|0x\*|[0-9A-F]{8}-[0-9A-F]{4}-")


class Unclear(ValueError):
    """This answer can't be written down as a check"""


# ---- what macOS said, read back ----

def unescape(text: str) -> str:
    """The recorder wrote \\\\ for a backslash and \\uXXXX for what isn't plain ASCII, one for each UTF-16 unit"""
    units = re.sub(r"\\\\|\\u([0-9a-f]{4})", lambda m: chr(int(m[1], 16)) if m[1] else "\\", text)
    try:
        return units.encode("utf-16", "surrogatepass").decode("utf-16")
    except UnicodeDecodeError:
        raise Unclear("half a character") from None


def literal(text: str) -> str:
    """As Objective-C writes it"""
    if len(text) >= 600 or "\0" in text:
        raise Unclear("cut off, or with a zero in it")
    plain = "".join({"\\": "\\\\", '"': '\\"', "\n": "\\n", "\t": "\\t", "\r": "\\r"}.get(c, c) for c in text)
    if all(32 <= ord(c) < 127 for c in plain):
        return f'@"{plain}"'
    # octal takes three digits at most, so that nothing that follows is drawn into it
    return '[NSString stringWithUTF8String: "' + "".join(c if 32 <= ord(c) < 127 else "".join(f"\\{b:03o}" for b in c.encode()) for c in plain) + '"]'


def whole(text: str) -> str:
    """An integer that C reads as it stands"""
    n = int(text)
    if n == -(2**63):
        return "LLONG_MIN"
    return f"{n}ULL" if n >= 2**63 else f"{n}LL" if abs(n) >= 2**31 else str(n)


NUMBER = r"-?(?:\d+(?:\.\d+)?(?:e[-+]?\d+)?|inf|nan)"


class Reader:
    """Reads one value of an answer, wherever it stands"""

    def __init__(self, text: str):
        self.text, self.at = text, 0

    def take(self, pattern: str) -> re.Match | None:
        if found := re.compile(pattern).match(self.text, self.at):
            self.at = found.end()
        return found

    def need(self, pattern: str) -> re.Match:
        if not (found := self.take(pattern)):
            raise Unclear(self.text[self.at : self.at + 40])
        return found

    def done(self) -> bool:
        return self.at == len(self.text)

    def string(self) -> str:
        """Quotes inside of a string aren't marked. The first one that something fitting follows ends it; a Mac says if that was wrong."""
        return unescape(self.need(r'"((?:[^"]|"(?!$|, |\)|: |; \w+=| now | error: |>))*)"')[0][1:-1])

    def some(self, count: int, one):
        out = []
        self.need(r"\(")
        while not self.take(r"\)"):
            if out:
                self.need(", ")
            out.append(one())
        if len(out) != count:
            raise Unclear("not all of it was written down")
        return out

    def object(self) -> str:
        """An expression that makes the same object"""
        if self.text.startswith('"', self.at):
            return literal(self.string())
        if self.take(r"null\b"):
            return "[NSNull null]"
        if found := self.take(r"url (\S+?)(?=$|[,)>]|: |; )"):
            return f"[NSURL URLWithString: {literal(unescape(found[1]))}]"
        if found := self.take(r"decimal (\S+?)(?=$|[,)>]|: |; )"):
            return f"[NSDecimalNumber decimalNumberWithString: {literal(found[1])}]"
        if found := self.take(r"data (\d+) ([0-9a-f]*)"):
            if int(found[1]) * 2 != len(found[2]):
                raise Unclear("not all of the data was written down")
            inside = "".join(f"\\x{found[2][i:i + 2]}" for i in range(0, len(found[2]), 2))
            return f'[NSData dataWithBytes: "{inside}" length: {found[1]}]'
        if found := self.take(r"date (-?\d+\.\d+)"):
            return f"[NSDate dateWithTimeIntervalSinceReferenceDate: {float(found[1]):.15g}]"
        if found := self.take(r"array(\d+)(?=\()"):
            return self.made("NSArray arrayWithObjects", "NSArray array", self.some(int(found[1]), self.object))
        if found := self.take(r"set(\d+)(?=\()"):
            return self.made("NSSet setWithObjects", "NSSet set", self.some(int(found[1]), self.object))
        if found := self.take(r"dictionary(\d+)(?=\()"):
            pairs = self.some(int(found[1]), self.pair)
            return self.made("NSDictionary dictionaryWithObjectsAndKeys", "NSDictionary dictionary", [f"{value}, {key}" for key, value in pairs])
        if found := self.take(NUMBER):
            if not exact(found[0]):
                raise Unclear("a rounded number inside of an object")
            return f"[NSNumber numberWithDouble: {found[0]}]" if re.search(r"[.e]", found[0]) else f"[NSNumber numberWithLongLong: {whole(found[0])}]"
        raise Unclear(self.text[self.at : self.at + 40])

    def pair(self) -> tuple[str, str]:
        key = self.object()
        self.need(": ")
        return key, self.object()

    @staticmethod
    def made(some: str, none: str, parts: list[str]) -> str:
        return f"[{some}: {', '.join(parts)}, nil]" if parts else f"[{none}]"


def exact(number: str) -> bool:
    """The recorder keeps six digits. One with fewer is what it was."""
    return "inf" not in number and "nan" not in number and len(re.sub(r"e.*|\D", "", number).strip("0")) < 6


def number(what: str, said: str) -> str:
    if "nan" in said:
        return f"isnan({what})"
    if "inf" in said:
        return f"{what} == {'-' * said.startswith('-')}INFINITY"
    return f"{what} == {said}" if exact(said) and "." not in said and "e" not in said else f"NEAR({what}, {said})"


STRUCTS = {"struct _NSRange": ("location", "length"), "struct CGPoint": ("x", "y"), "struct CGSize": ("width", "height"), "struct CGRect": ("origin.x", "origin.y", "size.width", "size.height")}


def checks(reader: Reader, kind: str, what: str) -> list[str]:
    """What has to be true of the expression `what`, of this type, if macOS said what stands next in the reader"""
    if kind in STRUCTS:
        said = re.findall(NUMBER, reader.need(r"\{\{[^{}]*\} \{[^{}]*\}\}|\{[^{}]*\}")[0])
        if len(said) != len(STRUCTS[kind]):
            raise Unclear("another structure")
        if kind == "struct _NSRange":
            return [f"NSEqualRanges({what}, NSMakeRange({', '.join('NSNotFound' if n == str(2**63 - 1) else whole(n) for n in said)}))"]
        return [number(f"({what}).{part}", n) for part, n in zip(STRUCTS[kind], said)]
    if kind in ("double", "float"):
        return [number(what, reader.need(NUMBER)[0])]
    if not kind.endswith("*") and kind != "id":
        if kind.startswith("struct") or kind in ("Class", "SEL", "a block"):
            raise Unclear(kind)
        said = reader.need(r"-?\d+")[0]
        return [f"{what} == {'NSNotFound' if said == str(2**63 - 1) else whole(said)}"]
    if kind.startswith(("const ", "struct ")) or kind in ("char *", "void *"):
        raise Unclear(kind)
    if reader.take(r"nil\b"):
        return [f"{what} == nil"]
    if found := reader.take(r"<(\w+)>"):
        if found[1] in ("object", "NSObject"):
            raise Unclear("an object of no public class")
        return [f"[{what} isKindOfClass: [{found[1]} class]]"]
    if found := reader.take(NUMBER):
        return [number(f"[{what} doubleValue]", found[0])]
    if found := reader.take(r"date (-?\d+\.\d+)"):
        return [f"fabs([{what} timeIntervalSinceReferenceDate] - {float(found[1]):.15g}) < 0.002"]
    if found := reader.take(r"url (\S+)"):  # the whole address was written down, also of one that is relative to another
        return [f"[[{what} absoluteString] isEqual: {literal(unescape(found[1]))}]"]
    return [f"[{what} isEqual: {reader.object()}]"]


# ---- one call of a test ----

@dataclass
class Call:
    number: str
    receiver: str  # source text, or the class for a class method
    arguments: list[str]
    macos: str
    darling: str

    @property
    def differs(self) -> bool:
        return self.macos != self.darling


def written(call: Call, of: str, sign: str, selector: str, types: dict[str, str]) -> list[str]:
    """The lines that ask this call and check what macOS answered. types: what the method returns ("") and what each getter does"""
    if NOT_SAID.match(call.macos) or LOCAL.search(call.macos):
        raise Unclear("nothing that can be compared")
    words = ["&error" if text == "ERROR" else text for text in call.arguments]
    said = f"[{'receiver' if sign == '-' else of} " + (" ".join(f"{word}:{value}" for word, value in zip(selector.split(":"), words)) if words else selector) + "]"
    lines = [f"{of} *receiver = {call.receiver};"] if sign == "-" else []
    lines += ["NSError *error = nil;"] if "&error" in words else []
    if call.macos.startswith("raises "):
        return [*lines, f"CHECK_RAISES(@\"{call.macos[7:]}\", {said});"]
    reader, kind = Reader(call.macos), types[""]
    if kind == "void":
        reader.need("void ")
        lines.append(f"{said};")
        found = []
        while part := reader.take(r"(?:; )?(\w+)="):
            if part[1] not in types:
                raise Unclear(f"what {part[1]} returns")
            found += checks(reader, types[part[1]], f"[receiver {part[1]}]")
        if reader.take(r" ?now "):
            found.append(f"[{'[receiver array]' if 'OrderedSet' in of else 'receiver'} isEqual: {reader.object()}]")
        if not found:
            raise Unclear("macOS changed nothing that can be seen")
    else:
        found = checks(reader, kind, said if "&error" not in words else "answer")
        if "&error" in words:
            lines.append(f"{'id' if kind.endswith('*') else '__typeof__(' + said + ')'} answer = {said};")
    if reader.take(r" error: "):
        if reader.take("nil"):
            found.append("error == nil")
        else:
            told = reader.need(r"error (\w+) (-?\d+)")
            found.append(f"[[error domain] isEqual: @\"{told[1]}\"] && [error code] == {told[2]}")
    if not reader.done():
        raise Unclear(reader.text[reader.at : reader.at + 40])
    return lines + [f"CHECK({one});" for one in found]


HEAD = """// CFLAGS: -framework Foundation
// {sign}[{of} {selector}]: what macOS {version} answers.
// Written by a program (parallax fast find) from recorded calls to the public method, from outside. No ARC.
#import <Foundation/Foundation.h>
#include <limits.h>
#include <math.h>
#include <stdio.h>

static int failures;

static void failed(int line, const char *what, NSException *raised)
{{
    printf("FAIL line %d: %s%s%s\\n", line, what, raised ? " raised " : "", raised ? [[raised name] UTF8String] : "");
    failures++;
}}

#define CHECK(...) \\
    do {{ @try {{ if (!(__VA_ARGS__)) failed(__LINE__, #__VA_ARGS__, nil); }} @catch (NSException *e) {{ failed(__LINE__, #__VA_ARGS__, e); }} }} while (0)
"""
RAISES = """#define CHECK_RAISES(which, ...) \\
    do { NSString *name = nil; @try { (void)(__VA_ARGS__); } @catch (NSException *e) { name = [e name]; } if (![name isEqual: which]) failed(__LINE__, #__VA_ARGS__ " has to raise " #which, nil); } while (0)
"""
NEAR = "#define NEAR(a, b) (fabs((double)(a) - (double)(b)) <= 1e-5 * fmax(1e-3, fabs((double)(b))))\n"


def program(of: str, sign: str, selector: str, version: str, calls: list[list[str]], helpers: str) -> str:
    """The test as a file"""
    body = "\n".join("        @autoreleasepool {\n" + "".join(f"            {line}\n" for line in lines) + "        }" for lines in calls)
    used, wanted = [], body
    for line in reversed(helpers.strip().splitlines()):  # a helper may use one above it
        if (name := re.match(r"static .*?(\w+)\(", line)) and re.search(rf"\b{name[1]}\(", wanted):
            used.insert(0, line)
            wanted += line
    out = HEAD.format(sign=sign, of=of, selector=selector, version=version) + (RAISES if "CHECK_RAISES(" in body else "") + (NEAR if "NEAR(" in body else "")
    if used:
        out += "\n" + "\n".join(used) + "\n"
    zone = "        [NSTimeZone setDefaultTimeZone: [NSTimeZone timeZoneForSecondsFromGMT: 0]];\n" if re.search(r"Date|Calendar|TimeZone", body) else ""
    return f'{out}\nint main(void)\n{{\n    @autoreleasepool {{\n{zone}{body}\n    }}\n    if (failures == 0)\n        printf("ok\\n");\n    return failures != 0;\n}}\n'


# ---- which methods, and which of their calls ----

@dataclass
class Case:
    """One test that was written here, kept as NAME.json beside NAME.m"""

    name: str
    group: str
    method: str  # -[NSString length]
    shown: list[str]  # the numbers of the calls in the test that differ
    guards: list[str]  # of those in it that don't
    sealed: list[str]  # of those that differ and that nobody is shown
    asked: int  # how many applications send this message, if somebody has counted
    macos: str  # the version that was asked
    place: str = "external/foundation/tests"
    checked: dict = field(default_factory=dict)  # what a Mac said of it: see confirm
    darling: dict = field(default_factory=dict)  # what a whole Darling said of it, if somebody asked one: Parallax doesn't


class Table:
    """All recorded calls of a group, macOS's answers beside Darling's. `folder` is where calls.sh left Darling's, `sent` how many applications send each message."""

    def __init__(self, group: str, folder: Path, sent: dict[str, int] | None = None, goals: dict[str, str] | None = None, version: str = ""):
        """goals: for each call what it should answer, if several versions of macOS were asked (see references.py). Calls that aren't in there are left out. version: which ones they were"""
        sys.path.insert(0, str(CALLS))
        kept, sys.argv = sys.argv, ["against.py", group, str(folder / f"{group}.tsv"), str(folder / f"{group}.cases")]
        quiet, sys.stdout = sys.stdout, open(os.devnull, "w")
        try:
            import against  # it says what differs, and reads everything on the way
            import generate
        finally:
            sys.stdout.close()
            sys.argv, sys.stdout = kept, quiet
        self.group, self.version = group, version or (CALLS / f"macos/{group}.from").read_text().split()[0]
        table = generate.Table(folder / "survey.tsv", group)
        self.helpers = table.helpers()
        plain = lambda kind: {"v": "void"}.get(kind, generate.plain(kind))
        self.types = defaultdict(dict)  # class -> selector without arguments -> what it returns
        for (of, sign, selector), kinds in table.methods.items():
            if sign == "-" and ":" not in selector:
                self.types[of][selector] = plain(kinds[0])
        self.returns = {key: plain(kinds[0]) for key, kinds in table.methods.items()}
        self.sent = Counter(sent or {})
        self.calls: dict[tuple[str, str, str], list[Call]] = defaultdict(list)
        mac = against.mac if goals is None else goals
        for n, (of, sign, selector, receiver, *arguments) in against.cases.items():
            if goals is not None and n not in goals:
                continue
            texts = [against.said(a) for a in arguments]
            if any(against.odd(text) for text in texts) or PLACES.fullmatch(of) or any(fnmatch.fnmatchcase(f"{of} {sign}{selector}", one) for one in against.fine):
                continue
            who = table.receivers(of)[int(receiver)] if sign == "-" else of
            self.calls[of, sign, selector].append(Call(n, who, texts, against.clean(mac.get(n)) or "", against.clean(against.dar.get(n)) or "ends"))

    def case(self, key: tuple[str, str, str], chance: random.Random) -> tuple[Case, str, str] | None:
        """A test of this method and one of its sealed calls, if enough of them differ to show some and to seal some"""
        of, sign, selector = key
        types, differ, good = {**self.types[of], "": self.returns[key]}, [], []
        calls = list(self.calls[key])
        chance.shuffle(calls)
        for call in calls:
            try:
                (differ if call.differs else good).append((call, written(call, of, sign, selector, types)))
            except Unclear:
                pass
        room, good = min(SHOWN, len(differ) // 2), good[:GUARDS]
        shown, sealed = differ[:room], sorted(differ[room:], key=lambda one: int(one[0].number))
        if not shown:
            return None
        name = re.sub(r"[^a-z0-9]+", "-", (of + "-" + re.sub(r"([A-Z])", r"-\1", selector)).lower()).strip("-") + "-macos"
        chosen = sorted(shown + good, key=lambda one: int(one[0].number))
        text, hidden = (program(of, sign, selector, self.version, [lines for _, lines in some], self.helpers) for some in (chosen, sealed))
        numbers = ([call.number for call, _ in some] for some in (shown, good, sealed))
        return Case(name, self.group, f"{sign}[{of} {selector}]", *numbers, self.sent[selector], self.version), text, hidden


def draw(table: Table, count: int | None, seed: str, least: int = 0, only: str = "") -> list[tuple[Case, str, str]]:
    """Methods that at least `least` applications call, in an order that only the seed decides"""
    keys = [key for key in sorted(table.calls) if table.sent[key[2]] >= least and (not only or key[0] in only.split(","))]
    chance, out = random.Random(seed), []
    chance.shuffle(keys)
    for key in keys:
        if count is not None and len(out) == count:
            break
        if one := table.case(key, random.Random(f"{seed} {key}")):
            out.append(one)
    return out


def keep(folder: Path, one: Case, text: str = "", hidden: str = "") -> Path:
    """NAME.m is the test, NAME.sealed.m the same for the sealed calls, NAME.json what is known of both"""
    folder.mkdir(parents=True, exist_ok=True)
    for end, content in ((".m", text), (".sealed.m", hidden)):
        if content:
            (folder / (one.name + end)).write_text(content)
    (folder / f"{one.name}.json").write_text(json.dumps(asdict(one), indent=1) + "\n")
    return folder / f"{one.name}.m"


def load(path: Path) -> Case:
    return Case(**json.loads(Path(path).with_suffix(".json").read_text()))


# ---- what a real Mac says ----

# The program may read, and nothing else: it can't write a file, reach a network, or ask a service of the computer it runs on.
WALLS = "(version 1)(allow default)(deny file-write*)(deny network*)(deny mach-lookup)(deny process-exec* (subpath \"/bin\") (subpath \"/usr\"))(deny signal)"


def confirm(path: Path) -> dict:
    """What a Mac says of the test, and of its sealed calls: if those were wrong, a good repair would be blamed for it.
    On a Mac with an Apple processor both are asked as Intel programs, too, as Darling's are: some answers, such as the integer of a number that has none, belong to the processor."""
    if platform.system() != "Darwin":
        raise ValueError("this needs a Mac: copy the folder with the cases to one and run it there")
    said = {}
    for processor in processors():
        for file, prefix in ((path, ""), (path.with_suffix(".sealed.m"), "sealed calls: ")):
            said = asked(file, processor)
            if said["result"] != "passes":
                return {**said, "result": prefix + said["result"]}
    return {**said, "machine": " ".join(processors())}


@functools.cache
def processors() -> tuple[str, ...]:
    own = platform.machine()
    return (own, "x86_64") if own != "x86_64" and subprocess.run(["arch", "-x86_64", "/usr/bin/true"], capture_output=True).returncode == 0 else (own,)


def asked(path: Path, processor: str) -> dict:
    """Compiles this program on this Mac and runs it TIMES times. The answers that it holds were recorded once; now they are asked again."""
    version = subprocess.run(["sw_vers", "-productVersion"], capture_output=True, text=True, check=True).stdout.strip()
    with tempfile.TemporaryDirectory() as place:
        out = Path(place, "test")
        made = subprocess.run(["xcrun", "clang", "-arch", processor, "-w", "-O1", "-fno-objc-arc", "-mmacosx-version-min=11.0", "-framework", "Foundation", "-o", str(out), str(path)], capture_output=True, text=True)
        if made.returncode:
            return {"macos": version, "machine": processor, "result": "doesn't compile", "said": next((line.split("error: ")[-1] for line in made.stderr.splitlines() if "error: " in line), "")}
        ends, said = [], ""
        for _ in range(TIMES):
            try:
                done = subprocess.run(["sandbox-exec", "-p", WALLS, str(out)], capture_output=True, text=True, errors="replace", timeout=20, cwd=place, env={"HOME": place, "PATH": "/usr/bin:/bin", "TZ": "UTC"})
                ends.append(done.returncode)
                said = said or (" | ".join(done.stdout.splitlines()[:3]) if done.returncode else "")
            except subprocess.TimeoutExpired:
                ends.append(None)
    result = "passes" if ends == [0] * TIMES else "changes" if 0 in ends else "fails"
    return {"macos": version, "machine": processor, "result": result, "said": said}


def summary(cases: list[Case]) -> str:
    said = Counter(one.checked.get("result", "not checked on a Mac") for one in cases)
    return ", ".join(f"{count} {how}" for how, count in said.most_common())
