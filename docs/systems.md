# Rebuild a subsystem after macOS

For whoever improves a part of Darling they don't know yet, human or agent. It replaces adding missing methods one by one: most of what breaks apps isn't missing, it
behaves a little differently, and the differences act on each other.

**What it does.** You write a small program that uses the subsystem at random. macOS answers thousands of sequences in seconds. From the answers you work out the rules, write
them as a Python program, and prove that program against macOS. Then you change Darling until it follows the same rules, and check it with sequences that nobody has seen.

**What came out of the first systems**: [campaign/evidence](../campaign/evidence), with the raw answers, so that everything can be counted again without a Mac or a Darling
(`parallax system recount`). Shares say where to look next. They don't say that an app works: for that, [replay real work](#6-replay-real-work).

## What counts as proof

The checks were attacked with [results that are wrong and look right](../tests/test_deceit.py), after an independent review had got past them. They stay as tests. So:

- **Everything is compared exactly.** Another time in an appointment, a lost line break, a different kind of space: each is a failure. Nothing is excused because it looks like a time or an
  identifier. What macOS itself does differently each time is known from a second session on macOS (`twin --again`), and a user's document that can't be compared is called that.
- **Every crash counts**, also after a first difference, after the last step, after the last look and while quitting. So do a hang, an exit code that isn't 0 and a program that ends itself.
- **Missing evidence is no success.** A recording that isn't whole or was changed, a step that did nothing, files that weren't recorded, a run that stopped in the middle, a reference that is the
  same system: the answer is "not enough evidence", with its own exit code (3).
- **Rules never see macOS's answer.** A model that could repeat it would prove nothing.

## Once per computer

`~/.config/parallax/machines.json` names two machines. Each is a command that gets a folder, runs its `go.sh` there and prints what that prints. The Darling one also gets the
Darling to use. Examples: [lab/systems](../lab/systems).

```json
{"macos": "/path/to/on-macos", "darling": "/path/to/on-darling"}
```

Use a macOS that you can throw away and that has no network. Without a Mac you can still repair Darling after the systems that are recorded here: everything but `record` and
`--unseen` works without one.

## The way to work

### 1. Choose by what breaks, at the earliest point

Run a real task in an app on both systems and find the **first** step where they differ. Later differences mostly follow from it. In FSNotes, a lost note, a wrong file name
and misplaced text all came from one fact: after a program changes the text, macOS moves the insertion point and Darling didn't.

### 2. Write the probe

```sh
python3 -m parallax system new systems/NAME      # a working example to change
```

- Do everything that a program **and** a person can do to the object, also at the wrong time, twice, with empty and out-of-range values.
- Print, in order, everything that is **told** (delegate methods, notifications, exceptions). Then print **all** of the state, not what you expect to matter. The first text probe
  didn't print formatting, so it couldn't show that replacing text across two styles lost both.
- Few kinds of actions in short texts find more than many in long ones, because they meet.

```sh
python3 -m parallax system record systems/NAME   # asks macOS, if macOS agrees with itself
```

It refuses a probe whose answers change by themselves, or whose sequences depend on each other.

### 3. Work out the rules, and prove them

Group macOS's answers by what was done and by the situation before. Write the simplest rule into `model.py`, run `rules`, read the first exception, and correct the rule. Don't
collect special cases: when exceptions pile up, something that you don't print or don't track decides. For selections that was the end at which the selection began.

```sh
python3 -m parallax system rules systems/NAME    # where do the rules and macOS differ?
python3 -m parallax system blind systems/NAME    # which mistakes would the probe miss?
```

`blind` plants one mistake at a time in your rules (another comparison, one too many, a step forgotten). A mistake that no sequence shows is one that Darling could have
while every check passes. Extend the probe until few are left. For a part whose rules you can't write as a whole, leave `model.py` and go on with step 4; `text` was done so.

### 4. Repair Darling

```sh
python3 -m parallax system check systems/NAME --layer DARLING
```

It groups sequences by the **first** difference. Read Darling's code for the largest group and ask what whole mechanism is missing, not which value is wrong. Put the rule in the one place
where macOS has it: in the text storage, not in each command that edits. That usually means deleting code. Fix, build, check again.

A crash always fails the check, whatever the share.

### 5. Prove it on what nobody has seen

```sh
python3 -m parallax system check systems/NAME --layer NEW --before OLD --unseen
```

The share on unseen sequences has to be close to the one you worked with. If it is clearly lower, you repaired the sequences and not the rules. `--before` names what got lost.
Then run Darling's own tests, before and after. Use them only to see what you broke. Of 100 on text, undo and menus, **33 fail on a real Mac**, and none noticed the repairs above.

### 6. Replay real work

```sh
python3 -m parallax twin MACOS_SESSION DARLING_SESSION
```

The same task in the same app on both, with the state after every step. Lost or misplaced text, a missing file, a crash or a step that wasn't reached is a **failure**, whatever else is
alike. Do it with apps you didn't look at while repairing. See [lab/systems](../lab/systems) for how sessions are recorded.

**Is it the repair?** Keep each repair in a set of its own ([campaign/repairs/sets](../campaign/repairs/sets)), freeze the sets before an unfamiliar app, and when something unrelated stops the app, repair
that in a further set. Then build the combinations. In MiaoYan, a Markdown editor that no repair was made for (all four builds with the unrelated crash repaired):

| | The words typed are kept | The title becomes the file name |
|---|---|---|
| neither set | no | no |
| `editing` | **yes** | no |
| `fields` | no | **yes** |
| both | **yes** | **yes** |

Write down what you expect before the run ([campaign/predictions.md](../campaign/predictions.md)), and what each app cost ([campaign/ledger.md](../campaign/ledger.md)).

## Traps we fell into

| Trap | What guards against it |
|---|---|
| A recording from an older version of the probe | recordings carry the version of the probe and are ignored when it changes |
| The reference Mac is arm64, Darling is x86_64. Some constants differ, e.g. `NSTextAlignmentCenter` is 1 or 2 | print names, not numbers |
| Reading the state for printing tells something itself (`canRedo` posts a notification) | `SAY` copies what was told first |
| The pasteboard, the kill buffer and defaults outlive a sequence | `record` runs 40 of them alone, each in a fresh process, and compares |
| macOS isn't sure itself | up to 2% of the sequences are left out, and the recording names them. Above that, look for the one thing that is unsteady and ask differently. For text it was the edited range that macOS reports after it has fixed the attributes |
| A damaged Darling answers nothing, and that looks like a bad repair | no answer is an error, never a result |
| A repair fits the sequences you looked at | `--unseen` |
| Sessions side by side on one computer: keys arrive while the app is busy, and letters get lost | run them one at a time before believing a failure |
| A reference Mac that still has the files of the last session | a fresh clone for each, and only files that the session changed |
| Counting apps that stay open or show a window | don't. It was 28 and 20 of 43 before and after the three repairs above |
| Following an explorer that only clicks | it gave FSNotes 436 of 436 while the app lost a note |

## What to hand over

`probe.m`, `model.py` (or why there is none), `macos/`, `notes.md` with the rules in words, the change to Darling, and the output of step 5 and 6, failures included.
