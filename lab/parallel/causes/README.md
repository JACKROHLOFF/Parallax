# causes: find what wrong answers share by trying, write repairs, keep what the gate passes

**Where this stands, what was shown and what is assumed: [CONSOLIDATION.md](CONSOLIDATION.md).** Everything below is older (22:50 UTC): the loop has been closed since, its passes have to be read by somebody, and `others.py`, `numbers/`, `lift/apps.py` came in.

## How it works

1. `sites.py TARGET,...` makes a copy of Darling's source in which each condition, comparison, constant, statement, returned and stored value, rounding, exception name and the start and end of each method is a numbered place that can be switched while the program runs (`cz.h`). 356,678 places in 1,278 files, 8 to 17 minutes on 4 processors, once for a tree. With nothing switched on it answers as the original does (checked on Foundation: 135 of 15,554 calls differ, all by files, clock or addresses; AppKit not compared yet).
2. `lab.py` plays recorded calls of `compat/calls` with one place switched, each in a forked child (`cz.m`), calls with the same switch together. 500 to 1,800 trials a second, no compiling. It sees only the part `work` of the evaluation guard's cut (`../eval/lib.py`).
3. `trace.py GROUP` notes which places each call passes (Foundation: 47 s, 2,700 places a call).
4. `causes.py GROUP` (`search.py`) tries: every switch at every place that a wrong call passes, macOS's own value put in where something is returned or stored, then rules (guards on arguments, values set at the end of a method or an initializer, `x ?: empty`, max, min, not). Result: `CZ/GROUP.switches.tsv`.
5. `engine.py GROUP ROUND` turns switches that heal and lose nothing into source changes (`edit.py`), asks `../eval/gate`, keeps what passes, learns which kinds hold (`learned.json`) and logs everything (`tried.tsv`). **Never run yet.**

Beside it: `pairs/pairs.py` writes the properties that Darling lacks altogether (getter and setter) from macOS's headers; `lift/lift.py` ranks causes by the apps that one repair would lift; `again.py` checks whether hand-made repairs are found again.

## First numbers (Foundation, the tree before the four `fix-*` lanes)

| | |
|---|---|
| Trials | 947,413 in 751 s on a busy machine |
| Wrong answers of the work part, by code that is there | 1,007 |
| healed by at least one switch | 603 |
| healed by one that is a rule and loses nothing in what was asked | 264, by 371 switches |
| Hand-made patches of `fix-foundation` in whose functions a rule heals something | 5 of 7 (often only a small part: +1 to +4 answers) |

**What was learned.** Most switches with a high count heal by destroying: when `NSInvocation` or `setObject:forKey:` does nothing, every call that macOS answers with "nothing changed" comes out right. `engine.py` therefore leaves out what loses anything, what only takes something away, and values out of the question itself. One changed place is a small space: it finds wrong conditions, constants, start values and exceptions, not missing work. Generators over many classes (`pairs/`) carry further for each hour.

## Lift: which repair frees the most apps

`lift/lift.py farm` over four recorded runs of real apps in Darling (118 app runs, older trees, symptoms and not causes in code): 51 apps have one listed symptom left, 22 have two. "A menu item isn't there" touches 42 and stands alone in 28; "a label isn't there" touches 30 and stands alone in 5. After 5 repairs in the order of lift 44 apps are free, in the order of touches 39; after 20 repairs 94 and 93. Not known: symptoms below the printed list, functions "behind another", whether one symptom is one cause (menu items certainly are several). `lift.py player` and `lift.py compare` are written and untried.
