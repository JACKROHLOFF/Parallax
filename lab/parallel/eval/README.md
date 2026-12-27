# eval: is a number true?

One gate for every change to Darling's code that is tried in `bare/`. It answers in one line of JSON, so that programs can ask it thousands of times and nobody has to look. It repairs nothing. State of 25 December 2026; the audits are in `AUDITS.md`.

    export TREE=~/darling-tree WORK=~/bare-work      # as in bare/README.md: unpack.sh, new.sh
    ./gate base                                      # once per machine, and after each merge: freezes the tree as the base and measures it
    ./gate check                                     # can this base be trusted? a change that is known to break a test has to be refused, a comment has to be nothing (`gate base` asks this itself)
    ./gate my.patch                                  # quick: the calls that run through what changed (../trace), and the 120 nearest tests. 3 to 30 seconds
    ./gate --complete my.patch                       # the same with the factory's sessions and every test program that the change can reach: 20 seconds to 3 minutes, enough for a merge if `complete` says true
    ./gate --full a.patch b.patch                    # everything there is, whatever it can reach: once for a whole batch
    ./gate --reverse merged.patch                    # for a change that is in the base already: takes it out, and says what it brought and what it cost
    ./gate --dir folder/patches ; ./gate --diff ~/my-tree    # a folder's patches in order; whatever a changed tree has beyond the base
    ./ask.py appkit NSButton,NSCell                  # what is wrong in the part that may be looked at, as JSON lines
    ./imitation.py my.patch                          # only the reading: what looks like imitating the recording
    ./judge.py verdicts.tsv patches/*.patch          # one line for each patch, for everybody to read; the whole verdicts beside it in verdicts/
    ./held.py ~/gate-base/looks.jsonl                # how many repairs hold, for each hour, from the gate's own log

## The verdict

Exit code and `verdict`: `pass` 0 (more is right, nothing is lost), `read` 3 (the same, but `flags` names places a reader has to see), `nothing` 4 (no harm, and no recorded call or test program tells a difference), `reject` 1, `error` 2 (the gate itself failed; says nothing about the change).

| Field | |
|---|---|
| `applies`, `reasons` | the first patch that doesn't fit, and git's words |
| `compiled` | objects made anew; `failed`: files that compile without the change and not with it; `not_built_here`: touched files that no target of this machine compiles, so nothing is known about them |
| `answers` | per group and part: `asked`, `won`, `lost`, `unsteady`, `odd_*` (calls with values no app means to give: counted beside, never decisive); `won_new` in `near`: right answers that the work part doesn't show for this method, which no fixed value can win |
| `sessions` | the same for the factory's recordings (`--full`, or `--sessions` in the quick form): 111,000 steps about AppKit and Foundation that macOS answered to other questions, asked for another purpose. `fresh` and `fresh2` are histories drawn at random, which no rule was ever made from |
| `functions`, `wide` | functions whose machine code differs; `wide`: why the quick form asked everything (something that runs at every start, shared data, a new C file) |
| `work_won`, `work_lost` | names, of the work part only |
| `tests` | Darling's own test programs, each as a program of `today` (SDK 27) and of `2018` (SDK 10.14), always both: `won`, `lost`, `unsteady`; `tests_left`: how many more run through the change when only the nearest `--most` 120 were asked; `complete`: nothing was left out that the change can reach; `not_asked`: what was |
| `twice` | methods that are written twice since the change |
| `flags` | see `imitation.py` |
| `evidence` | `none`, `compiled` or `light test`. The gate can't say more: full Darling and real apps are the lab's |

**Steady by asking, not by a list.** Whatever answers otherwise than the base is asked three times on the change and at least twice more on the base, in the same minute. Lost: wrong at least twice of three, and right every time on the base. Won: right every time, and wrong on the base. Everything else is `unsteady` and named. So a call that hangs on the clock or a test that sometimes runs out of time can neither fail a change nor win for it.

**On a shaken heap as well.** The last of these askings, on the change and on the base, runs with `shake.c` in front of malloc: fresh memory, and 256 bytes behind every block, hold one strange byte. An answer that was read from memory which nobody wrote, or beyond its own object, changes there. Such an answer is right by accident, and any change of any object's size can turn it: before this, a harmless patch was refused for one. `./gate shake` lists them for the base (`accident` in `measured.pickle`): of 33,218 answers 5, all real faults of Darling: `-[NSTextBlock widthValueTypeForLayer:edge:]` with a layer that doesn't exist (three, right by accident) and `-[NSIndexPath indexAtPosition:]` beyond the end (two, wrong; macOS says NSNotFound).

**Alone in its place.** The base lies frozen in `~/gate-base` (`GATE_BASE`); each gate lays a private layer over it (an overlay in its own mount namespace, at the paths the objects were built with), so nothing has to be copied or compiled again, any number can run at once, and your own TREE is never touched. Every program of the guest gets the guest's disk as it was. All gates of a computer share twice as many slots as it has processors. It needs root in the container, as our machines have it.

**Each call with the past it had on macOS.** Some answers follow from the call before (`+[NSDecimalNumber setDefaultBehavior:]`). `calls.sh` cuts the list into as many pieces as there are processors, so such answers changed with the machine. The gate lets those calls share a process that shared one on the Mac (24 pieces, a new one after each call that ended it), and asks a changed answer again with everything that came before it.

## The base of 25 December

The lead architect's joined tree (`bare-tree-2`), counted the same way as the tree before it; every number the same in three runs:

| Right answers (light test) | our packed tree | joined tree |
|---|---|---|
| Foundation, of 12,975 | 11,144 (85.9 %) | 11,388 (87.8 %) |
| AppKit, of 15,601, with the recording put right (`AUDITS.md`, 1) | 10,660 (68.3 %) | 11,278 (72.3 %); 11,275 without the three that are right by accident |

## The cut: work, near, far, sealed

`lib.py` cuts macOS's recorded answers (compat/calls: 28,577 counted calls of Foundation and AppKit; factory/objc/learned: the other frameworks, and 76,000 further answers about Foundation and AppKit) by rule, without a list: same recordings and same word (`SALT`), same cut.

1. **Causes.** All methods about one thing are one: `title`, `setTitle:`, `isTitle`, in every class. A setter's recorded answer names the other values that it changed; those causes are joined. That gives 4,642 causes. A repair of the getter can therefore never show its own setter as "proof".
2. **Three causes hold more than 2 % of the calls each** (sizes, paths, glyphs). They would decide a part alone and belong to work.
3. The other causes are drawn: 22 % `far`, 10 % `sealed`, the rest work.
4. **`near`**: of methods in work with four or more recorded calls, a quarter of the calls, drawn by receiver and arguments. It tells a rule from a table of examples.

| Counted calls (methods) | work | near | far | sealed |
|---|---|---|---|---|
| Foundation, 12,975 | 7,312 (1,820) | 1,961 (659) | 2,259 (515) | 1,443 (253) |
| AppKit, 15,601 | 9,531 | 1,568 | 3,346 | 1,156 |

**Rules.** Look for repairs in work only (`ask.py` shows nothing else). `near` and `far` are given as counts. `sealed` is counted by `--full` only. Choose between candidates by work; use the proof part to throw out, not to pick: every look is written into `~/gate-base/looks.jsonl`, and a proof that was asked a hundred times for the best of a hundred candidates is worth little.

**What the cut can't undo.** Everything merged before 25 December 21:30 UTC was found and tried on all of these calls, and the recordings lie open in the repository: this is an agreement, not a lock. For those older repairs the independent witness is the factory's recording (`factory/objc/learned`: other questions, asked for another purpose), see `AUDITS.md`. The blind app lists 4, 8, 12 and 15 are not touched here at all.

## Evidence, in four words

`compiled` < `light test` (bare: Darling's code, no kernel, no servers, no real screen) < `full Darling` (a build in the lab) < `real app`. A report says the lowest one that all of its claim has reached.
