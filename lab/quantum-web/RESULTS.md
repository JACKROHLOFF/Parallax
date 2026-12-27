# Results

Everything here can be run again with the programs named in each entry. Dates are of 2026. What was expected beforehand is in `INDEPENDENT.md` (P1 to P5) and `EXPERIMENTS.md`.

## Where things stood before I read the second review (24 December, 22:15 UTC)

This part was committed before I fetched the "Deep Review" of the same day, so that both investigations stay independent up to here.

### The first report, checked again

- **Method 5 (faults that explain each other) is reproduced exactly** from its own model: 154 cases, 31 patterns of pass and fail, 81 plans of five checks; the adaptive plan needs 626 checks in all, 4.065 on average; with three faults 468 of 540 would be accepted although they are wrong, with one more check none, at 770 checks (5.000). One remark: the 540 cases with three faults are only 510 different ones.
- **Method 1 (linked settings) is reproduced as far as the text says how it was counted**: 31,927 sessions, and the four quoted recordings are as quoted. Counted more loosely than in the report, 128 of 1,155 switched settings also changed something else (the report: 106 of 870), the same 11 to 12 %.
- Methods 2, 3, 4 and 6 couldn't be checked: their programs were in archives that weren't in the repository yet.
- **My judgement:** careful, honest and small. Every demonstration but the first is on made-up problems, and none on a real fault of Darling. Its best lessons are worth keeping: note how something is wrong and not only that it is; a model of the faults that is too narrow is wrong with great confidence; a score on the questions that a rule was made from proves nothing; protect what works before automating a repair. What it doesn't deal with: faults that hide behind the first one, which code a run touched, how different the next unknown app will be, and any real app.

### P5: how new is an app that nobody has looked at? (held)

219 surveyed apps link 33,659 different public names, and 11,192 of these are asked for by a single app. Leaving each app out in turn, **74.4 % of the apps ask for at least one name that none of the other 218 needs** (half of them for 5 or more, on average 51). The number of names grows with the number of apps to the power of 0.36 and shows no sign of ending: 8,885 for 10 apps, 14,350 for 20, 18,543 for 40, 23,586 for 80, 30,673 for 160. So repairing app by app can't be enough. Whole frameworks have to be there before anybody asks. This is the strongest argument for the factory.

### How often the factory's rules are right about what they haven't seen (`factory/objc/unseen.py`)

Each rule was learned again without one of its questions and then had to say what macOS had answered there: 217,007 tries over all frameworks.

| | right | wrong | no rule |
|---|---|---|---|
| all | 91.6 % | 6.5 % | 1.9 % |
| without those that always give nothing | 89.9 % | 7.2 % | 3.0 % |

By kind of rule: hands back what it was given 96 %, a constant 92 %, depends on a test 86 %, makes a text 42 %, does something to each member of a list 10 %. 39,648 rules rest on a single question. More than half of the wrong ones come from questions that were the only one of their kind (what happens with nil), which the real rule has seen; so this is a cautious number and not yet the true one. The true one needs questions that no rule was made from: experiment 2. On the way this measurement found two faults that had silently stopped the writer in Foundation and CoreData.

### The search for guilty methods as it was (`factory/blame.py`, the baseline of P1)

206 libraries differ between the two builds, 38,268 methods were written. The first of 26 broken tests was explained after 401 seconds (`appkit-event-pressure`: `-[NSEvent stage]`), 180 of them spent on reading method tables. The run is going on.

### Teaching by force (`seam/teach.h`), first check

The recorder can now give an app macOS's answers where the system's own differ. On macOS itself, taught with its own recording, my test program shows no false alarm in 46 places. With eight answers changed on purpose all eight were found in one run, seven of them were given to the program, which went on with them, and the eighth (the number of things in a dictionary) was rightly only noted.

## The second review's first recommendation, on real systems (24 December, macOS 27.3.1 26C91 and Darling c84a55145e on ARM)

Its 60 prepared sequences for `NSOutlineView` had only ever been run against made-up answers. Asked twice on each side: 960 writes in 60 orders, every session complete, both sides said the same both times.

- macOS: none of the sixteen settings changes another one, in any of the orders.
- Darling, without and with the factory's parts: no write in any order brings a new difference.
- The only difference is there before the first write: `allowsColumnSelection` is on in Darling and off on macOS. One look at a new view shows it.

That is what `EXPERIMENTS.md` predicted before the run. The design is sound, but it looks for interactions where there are none; the 4,322 rules for each setting were all "never". Whether that is typical is asked below with the random histories of all frameworks, which is the fairer comparison: how many of the wrong answers there need more than one earlier step?

## Which methods a test uses (experiment 1, 24 December, Darling c84a55145e with the factory's third state, on ARM)

The recorder (`mac-suite/suite/touched.c`) rode along in all of Darling's own tests: 2,295 of them ran, 2,161 passed. It takes the place of a logging function in Darling's runtime that is only called when a method is looked up for the first time, so it costs little: a test that fails or passes without it does the same with it. A test uses 365 methods in the middle case and 3,771 at most. The index over everything (26,750 methods, which test uses which) has 386 KB.

**P1 (the guilty method is among the first three suspects in 80 % of the cases): holds, and by far.** Suspects are the methods that the factory wrote and the failing test used, first the one that the fewest passing tests use. The baseline is this morning's search by halves (`factory/blame.py`), which had traced 25 of 26 tests in 1,206 seconds, to 12 methods and one library.

| | search by halves | recording |
|---|---|---|
| tests explained | 25 of 26 | 24 of 25 by the first suspect |
| suspects to choose from | 34,335 | 2 at most |
| time for the choice | 1,206 s | 0.05 s, once the tests have been recorded |

The one that isn't explained is no method (a whole library is to blame, by a constant), and there the list of suspects is empty, which says so at once. In six tests a second method was guilty too. It isn't among the first suspects, because the test never got that far: the first wrong answer hides the later ones, here as everywhere. With the first one switched off it shows up.

Strongest other explanation: these are tests of one thing each, so few methods come into question to begin with. An app uses thousands of written methods; there the order counts, and this result doesn't say how good it is.

## The same thing under other names (experiment 6, 24 December, recordings of macOS 27.3.1)

1. **Shapes: holds.** 108,384 learned rules have 4,431 shapes, 24 times fewer (expected: 20 times). The 50 most frequent cover 82.7 % (expected: more than 80 %). The first ten are: nil, "done", 0, one more object, NO, keeps its argument, says nothing, 1, takes the argument of the same name, YES.
2. **Prediction without asking: fails.** Learned from the other 152 frameworks, the predictor gets 40.7 % of the answers right that say something; the declarations alone give 36.4 %; the rules that were learned from the answers 93.6 %. Expected were 60 %. For answers that say nothing it is even worse than the declarations (86.6 % against 92.2 %). It also thinks too well of itself: where it was sure to 90 % and more, it was right in 68 %. Counting each framework as one witness instead of each class changed that little (39.7 %).
3. **The same function elsewhere: fails, but not without use.** Of 5,812 questions without a rule (or with nothing better than a table) 2,017 have a twin that gives the same answers to the same arguments, 434 in another framework; only 296 (5 %) have a twin that has a rule. Expected were 10 %. Most twins are in the same class: `-secondsForBeats:` and what `currentPositionInSeconds` says after `setCurrentPositionInBeats:` are one function under two names, and neither was understood.

**What follows from this.** The behaviours are few, and they are the same everywhere; but a name doesn't tell which of them a method has. Only looking tells. So nothing is won by guessing from names, and much by knowing the shapes beforehand: about four bits decide between them, so a few well chosen questions should do where the factory now asks a fixed list. And a class explains itself best: what a method does is often what another method of the same object gives.

