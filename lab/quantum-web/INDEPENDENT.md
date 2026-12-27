# My own approach, written before I opened the report

Written on 24 December 2026, before reading anything on `docs/quantum-web` (the commit that adds this file is older than my first fetch of that branch). It says how I would speed up compatibility work, what I expect to measure, and what would prove me wrong. `RESULTS.md` says later which of it held.

## The problem in one picture

An app is the same machine code on macOS and in Darling. Seen from the outside it is a function: from all the answers that it got from the system so far to the next question that it asks. Three things follow.

1. **Every difference begins in an answer.** With the same input, the first thing that differs between two runs, in the order of cause and effect, is something that the system answered, never something that the app did. What the app does differently afterwards is a consequence.
2. **The first wrong answer hides all others.** After it the two runs ask different questions, and comparing them says nothing. If an app meets 30 faults on its way to a usable window, they show themselves one at a time: repair, build, run, and then the next one. This, and not writing code, is what makes the work slow: the number of rounds is the depth of the pile.
3. **A wrong answer to a question that was the same is a complete description of the fault.** It names the method, the state of the object (everything that was asked of it before) and the right answer. That is a test, and it is also the example from which the framework factory can write the method.

The same picture holds at every border: app over frameworks, frameworks over Mach and BSD, driver over registers. For hardware it is turned round: the lower side is the same (the chip), the upper sides differ (Apple's driver and ours). There the question is which of the many things that Apple's driver writes are needed for the effect.

## What I would build

**A. Teaching by force.** When Darling's answer differs from the recorded macOS answer, note it and give the app macOS's answer. It then goes on along macOS's way, and one run shows every fault along it instead of the first. (Training a network that predicts sequences does the same: it is given the right previous word, not its own wrong one.) Numbers, texts and structures can be given as they are. For an object that Darling can't make, a stand-in is given that answers from the recording. The pile then has depth one for finding, and all repairs can be written side by side.

**B. The frontier of difference.** Two runs of the same test on two builds of Darling (before and after a change) have the same inner structure. Give every call a fingerprint made of its method, its arguments, its answer and the fingerprints of the calls below it, and go down from the top only where fingerprints differ. What is left at the bottom are the calls that got the same and gave something else: the roots, all at once, from one pair of runs. Today `blame.py` finds them by switching halves of 20,000 methods off, about 15 to 20 runs for each test.

**C. Which code did this run touch?** The Objective-C runtime looks a method up slowly once and then remembers it. Writing down only these slow look-ups costs nearly nothing and tells which methods a program used. With that table: a failing test has a few hundred suspects instead of 20,000; a method that all failing and no passing tests use is the culprit without any further run; and after changing one method only the tests that use it need to run (seconds instead of nine minutes).

**D. Asking the question that decides.** The factory writes rules from macOS's answers to questions that were chosen beforehand. Where several rules fit, or none does, it should make up the question on which the remaining candidates differ, ask macOS that, and go round again. Rules stay simple because each question removes about half of the candidates.

**E. State is what the answers depend on.** Put every object that macOS showed into a table: how it was made and changed, and what each property said. A property that always follows from others isn't state, it is derived; the smallest set from which all others follow is what our class has to store. Two histories after which every later answer is the same are the same state. That replaces guessing which instance variables are needed.

**F. Choosing work by what it is worth.** A cause that is shared by many apps shows itself as the same wrong answer in many recordings. A model of the kind that doctors use (illnesses that each cause several symptoms, with some noise) tells which few causes explain most of what is seen, how sure that is, and which run would tell most next.

**G. Knowing how far there is to go.** Counting what only one app of many asks for gives an honest estimate of how likely the next unknown app is to ask for something nobody has met (the same estimate that is used for undiscovered species). It says whether repairing app by app can ever be enough.

These feed each other: A finds many faults for each run, each of them is an example for the factory (D, E), C makes checking what was written nearly free, F chooses what to run next, and every answer stays in the collection for all later runs.

## What I expect, with numbers that can turn out wrong

| | Expectation | Compared with |
|---|---|---|
| P1 | For the tests that the factory broke, one pair of runs puts the guilty method among the first three for at least 80 % of them | `blame.py`: about 15 to 20 runs for each test |
| P2 | Forcing the recorded answers shows at least five times as many separate faults in one run of an app | the first differing answer, as `seam.py first` gives it today |
| P3 | At least half of the wrong answers that one app shows are also met by another of the 90 | none known |
| P4 | After changing one method, the tests that use it take under 20 seconds and catch at least 95 % of what the full run catches | the full run: 2,360 tests, 5 to 9 minutes |
| P5 | An app that nobody has looked at asks, more often than not, for at least one public name that no app looked at so far needs | the 219 surveyed apps, leaving one out each time |

## What could spoil it

- Two runs on the same system differ by themselves: threads, time, random numbers. The comparison has to go by content and origin, not by position, and has to be measured against macOS compared with itself.
- A stand-in object may be asked something that was never recorded. How often that happens decides how far A reaches.
- Swift calls that the compiler wrote into the app itself don't cross a border where anything can be recorded.
- An answer that differs need not matter to the app. The list needs an order by what happens when it is forced and when it isn't.
- A method can be used by a test and still be found by no fingerprint if it hands over memory instead of values.
- On hardware nothing can be tried from this session: no restart, no change to the start-up system. Only the reasoning and what macOS itself reports can be tested here.

## About the word "quantum"

I don't know yet what the report means by it. My own starting point: there is no quantum hardware here, so nothing will be faster for physical reasons. The mathematics could still be useful where it is about combining many possibilities at once, for example testing many changes in one run and working out the guilty ones afterwards, or describing hidden state by the rank of a table of answers. Whether it does better than the plain versions of the same ideas has to be measured.
