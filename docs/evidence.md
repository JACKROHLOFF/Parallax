# How the judge decides

The question is simple to ask: is the layer better after this change? It is easy to answer wrongly. An application opens its window in nine runs of ten; after the change it fails twice in a row. Bad luck, or damage?

## The method

A *fact* is something that a run shows ("menu File > New: shows window 'Untitled'"). It has some unknown rate at which it holds. For each fact the judge compares two worlds: in one the rate is the same before and after, in the other it is lower after. It asks how much likelier the runs are in the second world, over all possible rates (a Bayes factor under Jeffreys' prior), and weighs that against how rarely a change breaks something at all: about three facts in a thousand.

That expectation keeps false alarms away when hundreds of facts are looked at. A second property matters as much: you may look, run more, and look again. By Ville's inequality the chance that a fact is *ever* called worse without cause stays below 0.02 %, however often you look. With a common significance test, looking again and again produces a false alarm sooner or later.

**Many applications together** can prove what none of them proves alone. If eighteen lean towards better and three towards worse, that is hardly an accident, although each has only two or three runs. So the report ends with a sign test: each application has one vote, whatever its number of facts, and the same number of runs from both sides counts. Below a chance of 0.1 % this decides the verdict too. This test, unlike the one above, isn't made for looking again and again: take it from a finished comparison.

## What it notices, and what it doesn't

`python3 examples/rates.py` simulates 2,000 facts for each line, with these results:

| Holds before → after | 3 + 3 runs | 8 + 8 runs | 16 + 16 runs |
|---|---|---|---|
| nothing changed, 100 % | 0 % worse, 0 % open | 0 %, 0 % | 0 %, 0 % |
| nothing changed, 90 % | 0 % worse, 21 % open | 0 %, 10 % | 0 %, 13 % |
| nothing changed, 50 % | 0 % worse, 35 % open | 0 %, 25 % | 0 %, 11 % |
| 100 % → 0 % | 0 % worse, **100 % open** | **100 % worse** | 100 % worse |
| 90 % → 30 % | 0 % worse, 90 % open | 3 %, 95 % open | 25 %, 74 % open |
| 100 % → 50 % | 0 % worse, 86 % open | 0 %, 96 % open | 11 %, 89 % open |
| 100 % → 75 % | 0 % worse, 58 % open | 0 %, 63 % open | 0 %, 93 % open |

Read it like this:

- **Three runs never convict.** Even a total loss is only "open". It takes eight runs on each side. `trial` knows this: it goes on while anything is open.
- **A partial loss needs patience:** 24 runs a side for 100 % → 50 %, 55 for 100 % → 75 %. Until then it stands as "open", which blocks a clean verdict without claiming damage.
- **The judge is strict on purpose.** It would rather ask for more runs than accuse a good change or pass a bad one. If that is too expensive for your use, that is a fair point to discuss: the constants stand at the top of `verdict.py`, with their reasons.

## Finding the change

`git bisect` believes every answer. If an application fails in one start of two, one lucky start sends the search into the wrong half, and it names an innocent change without a doubt. `parallax bisect` lets each run move a probability instead, over all changes and all pairs of rates at once, makes the next run where it is expected to teach the most, and ends at 95 % or says that it isn't sure.

`python3 examples/search_rates.py` hides a guilty change among 32, a hundred times for each line:

| the fact holds before → after | right | wrong | says it isn't sure | runs in all | git bisect, 1 run each | git bisect, as many runs |
|---|---|---|---|---|---|---|
| 100% → 0% | 100% | 0% | 0% | 15 | 100% | 100% |
| 100% → 50% | 99% | 1% | 0% | 47 | 13% | 76% |
| 95% → 65% | 55% | 3% | 42% | 82 | 11% | 72% |
| 70% → 10% | 96% | 4% | 0% | 46 | 29% | 88% |
| 50% → 0% | 96% | 4% | 0% | 46 | 25% | 80% |

The last column gives `git bisect` as many runs as Parallax needed, spread evenly, and tells it the threshold that separates good from bad best, which nobody knows in real life. Two things to see: what always fails needs no Parallax, and a small difference (95 % → 65 %) is hard for everybody. There Parallax says in about half of the cases that it can't tell; the others don't have a way to say so.

This idea isn't new; noisy binary search is an old field. What is here is a version of it that needs no rates from you, takes builds into account and works on applications.

It assumes that one change did it. If the rate went down in two steps, it will name one of them or spread the blame.

## Tried with real damage

Simulations only show that the arithmetic is right. `calibrate` asks the whole chain, on a real Darling: the same version against itself, and against itself with one method that does nothing. The small application `examples/garden.m`, 37 facts in a run:

| Planted | Runs on each side | Verdict | Facts called lost |
|---|---|---|---|
| nothing | 3 | no difference proven | 0 |
| `-[NSWindow setTitle:]` | 8 | harmful | 31 |
| `-[NSControl setStringValue:]` | 8 | harmful | 9 |
| `-[NSAlert runModal]` | 8 | harmful | 13 |

The recordings are in `examples/planted/`, so you can judge them yourself; `python3 examples/check.py` does. One small and very steady application is an easy subject. That a breakage is found *here* says nothing about one that no application comes through, and that is why `calibrate` exists for yours.

## Where it is weak

- **Runs are taken as independent.** If a busy computer slows down ten runs in a row, they aren't. `trial` runs the versions in turns for this reason.
- **Facts are judged one by one.** Twenty facts of one application that all fell to the same crash count as twenty losses, though they have one cause. In the first line of planted damage above, 31 facts are one breakage: the window's name is a part of each. The number of lost facts isn't the size of the damage.
- **It believes the facts.** "Draws something in its windows" also holds for a window that says that the application can't run. Better facts are the most useful contribution to this project.
- The prior of three in a thousand is an estimate from one project's changes, not a law.
