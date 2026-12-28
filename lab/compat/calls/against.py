#!/usr/bin/env python3
"""against.py GROUP ANSWERS [CASES]: Darling's answers to the generated calls (run_calls.sh) against genuine macOS's, which are kept in macos/GROUP.tsv.xz, so no Mac is needed. Says how many are the same and lists the
methods that answer otherwise, those first that the most real apps call.

  TOP=40 methods, FROM=0    CLASS=NSString,NSURL only these     SHOWN=3 examples for each     ODD=1 also calls with values that no app means to give (nil where an object belongs, not a number, out of range)
  AGREE=FILE the calls that agreed when the state was last accepted (ACCEPT=1 writes it): says which of them don't any more, first of all
  ALL=1 one line for each call that differs     MACOS=FILE other answers of macOS than the ones that are kept here
Differences that are meant to stay are in fine.tsv (CLASS -SELECTOR<TAB>reason); * stands for anything."""
import collections, fnmatch, json, lzma, os, re, sys, tarfile
from pathlib import Path
from pools import ARGUMENTS
from generate import APPKIT_ONLY, Table

here = Path(__file__).resolve().parent
group, answers = sys.argv[1:3]
OUTSIDE = [(re.compile(r"/Volumes/SystemRoot/probes/calls-\d+|/Users/[\w./-]*?/work-calls|/Volumes/My Shared Files/[\w-]*|/private/tmp/calls-\w+"), "<here>"), (re.compile(r"/Volumes/SystemRoot"), ""), (re.compile(r"/private(?=/(?:var|tmp|etc)\b)"), ""),
           (re.compile(r"/Users/\w+"), "~"), (re.compile(r"<here>/home"), "~"), (re.compile(r"/var/folders/[^\"\\ ]*?/[TCX](?=[/\"])"), "/tmp"), (re.compile(r"[0-9A-F]{8}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{12}", re.I), "UUID"),
           (re.compile(r"<\w+: 0x\*>"), "<>")]


def lines(path):
    path = Path(path)
    data = lzma.open(path).read() if path.suffix == ".xz" else path.read_bytes()
    return data.decode("utf-8", "replace").splitlines()


def load(path):
    return dict(line.split("\t", 1) for line in lines(path) if "\t" in line)


def clean(s):
    for pattern, word in OUTSIDE:
        s = pattern.sub(word, s) if s else s
    return s


def odd(value):
    return bool(re.fullmatch(r"nil|NULL|Nil|NAN|NSNotFound|ERROR", value)) and value != "ERROR"


def demand():
    """How many of the surveyed apps send each message"""
    sent = collections.Counter()
    for t in (here.parent / "demand").glob("needs-*.tar.xz"):
        with tarfile.open(t) as f:
            for m in f:
                if m.name.endswith(".json"):
                    sent.update(set(json.load(f.extractfile(m)).get("sent", [])))
    return sent


mac, dar = load(os.environ.get("MACOS") or here / f"macos/{group}.tsv.xz"), load(answers)
cases = {p[0]: p[1:] for p in (line.split("\t") for line in lines(sys.argv[3] if len(sys.argv) > 3 else str(answers).rsplit("-", 1)[0] + ".cases"))}
kinds = [k for k in ARGUMENTS if group != "foundation" or not APPKIT_ONLY.search(k + " " + " ".join(ARGUMENTS[k][:1]))]
values = [[v for v in ARGUMENTS[k] if group != "foundation" or not APPKIT_ONLY.search(v)] for k in kinds]
fine = [line.split("\t")[0] for line in lines(here / "fine.tsv") if line and line[0] != "#"] if (here / "fine.tsv").exists() else []
only = os.environ.get("CLASS", "").split(",") if os.environ.get("CLASS") else None


def said(argument):
    m = re.fullmatch(r"(\d+):(\d+)", argument)
    return values[int(m[1])][int(m[2])] if m and int(m[1]) < len(values) and int(m[2]) < len(values[int(m[1])]) else argument


count, differs, asked, agree = collections.Counter(), collections.defaultdict(list), collections.Counter(), set()
for n, (cls, sign, selector, receiver, *arguments) in cases.items():
    texts = [said(a) for a in arguments]
    strange = any(odd(t) for t in texts)
    a, b = clean(mac.get(n)), clean(dar.get(n))
    if strange and not os.environ.get("ODD") or only and cls not in only or a is None and b is None:
        continue
    count["asked"] += 1
    asked[cls, sign + selector] += 1
    if a == b:
        count["same"] += 1
        agree.add(int(n))
    elif any(fnmatch.fnmatch(f"{cls} {sign}{selector}", f) for f in fine):
        count["fine"] += 1
    else:
        differs[cls, sign + selector].append((receiver, texts, a, b))
        count["absent" if b == "absent" else "no answer" if b is None or "ends (" in b else "exception" if "raises" in b and "raises" not in (a or "") else "other"] += 1
print(f"{group}: {count['same'] + count['fine']} of {count['asked']} answers are macOS's ({100 * (count['same'] + count['fine']) / max(count['asked'], 1):.1f}%), {count['fine']} of them differ for a good reason. "
      f"The others: {count['other']} another answer, {count['absent']} method missing, {count['exception']} raise, {count['no answer']} end the program. {len(differs)} of {len(asked)} methods.")


def ranges(numbers):
    out = []
    for n in sorted(numbers):
        if out and out[-1][1] == n - 1: out[-1][1] = n
        else: out.append([n, n])
    return " ".join(f"{a}-{b}" if a != b else str(a) for a, b in out)


if path := os.environ.get("AGREE"):  # the number of a call is only good together with the list of calls: its size stands in the first line
    path, now = Path(path), f"{len(cases)} calls"
    if path.exists() and (kept := path.read_text().split("\n", 1))[0] == now:
        before = {n for r in kept[1].split() for a, _, b in [r.partition("-")] for n in range(int(a), int(b or a) + 1)}
        worse = [n for n in sorted(before - agree) if str(n) in dar and (not only or cases[str(n)][0] in only)]
        print(f"since the last accepted state: {len(agree - before)} answers more are macOS's, {len(worse)} no longer are" + (":" if worse else ""))
        for n in worse[:int(os.environ.get("WORSE", "25"))]:
            cls, sign, selector, receiver, *arguments = cases[str(n)]
            print(f"  WORSE {sign}[{cls} {selector}] #{receiver} {', '.join(said(a)[:50] for a in arguments)}  macOS {(clean(mac.get(str(n))) or 'ends')[:110]} | Darling {(clean(dar.get(str(n))) or 'ends')[:110]}")
    if os.environ.get("ACCEPT") and not only: path.parent.mkdir(exist_ok=True); path.write_text(now + "\n" + ranges(agree) + "\n"); print("accepted")
sent = demand()
rows = sorted(differs.items(), key=lambda m: (-sent[m[0][1][1:]], m[0]))
start, top, most = (int(os.environ.get(k, v)) for k, v in (("FROM", 0), ("TOP", 40), ("SHOWN", 3)))
survey = Path(sys.argv[3]).with_name("survey.tsv") if len(sys.argv) > 3 else None
table = Table(survey, group) if survey and survey.exists() and rows[start:start + top] else None


def message(cls, name, receiver, texts):
    """The call as somebody would type it. Without the survey nobody knows here what the receiver was: then its number"""
    who = cls if name[0] == "+" else table.receivers(cls)[int(receiver)] if table else f"#{receiver}"
    asks = " ".join(f"{word}:{text}" for word, text in zip(name[1:].split(":"), texts)) if texts else name[1:]
    return f"[{who} {asks}]" if name[0] == "+" or len(who + asks) < 80 else f"receiver = {who}\n  [receiver {asks}]"


for (cls, name), found in rows[start:start + top]:
    print(f"{name[0]}[{cls} {name[1:]}]  {len(found)} of {asked[cls, name]} calls differ" + (f", {sent[name[1:]]} of the surveyed apps send it" if sent else ""))
    shown = set()
    for receiver, texts, a, b in found:
        key = ((a or "")[:30], (b or "")[:30])
        if not os.environ.get("ALL") and (key in shown or len(shown) >= most):
            continue
        shown.add(key)
        print(f"  {message(cls, name, receiver, texts)[:300]}\n    macOS    {(a or 'ends')[:170]}\n    Darling  {(b or 'ends')[:170]}")
