# Experiments: what I expect before I look

Each entry is written before its experiment runs, with the strongest other explanation and with what would count as failure. The results are in `RESULTS.md`, also the bad ones. Times are of the lab on this MacBook (14 cores, at most six sandboxes).

## 1. Which methods does a test use? (written 24 December 2026, before the first full run)

**What:** `mac-suite/suite/touched.c` rides in every test and writes each Objective-C method down the first time that the runtime looks it up. From one run of all of Darling's own tests comes a table, tests by methods. It is used for two things: finding the methods that broke a test (P1), and choosing which tests to run after a change (P4).

**Baseline:** `factory/blame.py`, which switches halves of the 38,268 written methods off until the test passes again, on the 26 tests that pass without the factory's parts and fail with them. Counted: runs of a test, and minutes for all 26.

**Expected:** with the table, the written methods that a failing test uses are a few hundred of 38,268, so halving starts six or seven steps further on. Ordering them by how many passing tests also use them puts the guilty one among the first three for at least 80 % of the tests.

**Strongest other explanation if it looks good:** the 26 tests share a few guilty methods, so any order that puts often used methods of NSCell and NSControl first would do as well. Therefore the same is measured with a plain order (methods sorted by how many failing tests use them, without looking at the passing ones), and causes are counted, not tests.

**Failure:** fewer than half of the guilty methods among the first ten; or guilty methods that the table doesn't show at all (then the ride misses something: methods called through a stored pointer, C functions, or categories that the runtime put in its cache beforehand).

## 2. How good is the factory with questions that it wasn't made from? (written before any answer of Darling to them)

**What:** `factory/objc/ask.py fresh` draws histories at random: an object is made in some way, then up to five setters and methods follow in any order, with odd values among them. macOS answers them. No rule is made from them. Darling is asked the same, once without and once with the factory's parts.

**Baseline:** the score on the questions that the rules were made from, which is what `ask.py here` has measured until now (75 to 95 % for the frameworks looked at so far).

**Expected:** at least ten points lower than on the training questions; without the factory's parts under half of that.

**Strongest other explanation if the drop is small:** random histories mostly do things that nothing depends on. So the answers are also counted without those that say nothing (no change, nil).

**Failure of the factory (not of the experiment):** below 60 %. Then more rules is the wrong way to go on, and better questions come first.

## 3. Teaching by force (written before the first forced run)

**What:** the border recorder (`seam/`) writes down every message and function call of an app into the system, with the answers, on macOS and in Darling. At the first place where Darling's answer differs, the app gets macOS's answer and goes on. All places where that was necessary are the app's list of faults.

**Baseline:** the first differing answer, which is all that a comparison without force can be sure of.

**Expected (P2, P3):** at least five times as many separate faults in one run; at least half of the faults of one app are shared with another of the 90.

**Strongest other explanation:** two runs on macOS differ by themselves (threads, time, random numbers). Everything that differs between two macOS recordings of the same app is left out beforehand, and how much that is gets reported.

**Failure:** the forced run leaves macOS's way before it has shown more than twice as many faults as the unforced one; or most of the forced answers turn out not to matter (the app does the same with Darling's own answer).

## 4. The second review's own recommendation, for the first time on real systems (written before the run)

**What:** the 60 prepared sequences of its lab (`Extended.questions`): sixteen settings of an outline view, each flipped once in every sequence, in orders that are chosen so that a rule over up to three earlier settings can be read off. Asked on genuine macOS twice and in Darling twice, compared with the review's own program.

**Baseline:** the same number of writes spent on random histories of the same class (`ask.py fresh`), and the questions that the factory asked anyway (each setting alone).

**What I expect:** the sixteen settings are independent switches on both systems. If Darling differs, it differs with a single setting already, whatever came before; the orders then show nothing that asking each setting once doesn't show. I give it one chance in five that at least one of the sixteen depends on an earlier one in Darling and not on macOS.

**What would change my mind:** one difference that only an order shows. Then the design belongs in the factory for every class with many settings, and not only for this one.

**What the review itself says is missing:** no session of it has run on macOS or Darling before today.

## 5. The factory looks for its own mistakes (written before it is built)

**What:** the classes that the factory writes are our own source, so they can be built for genuine macOS too, under other names, next to the real ones in the same program. The same random history then goes to both. A history on which they differ is shortened until nothing can be taken away, added to the examples, and the rule is learned again. No Darling is needed for this loop, and no recording.

**Baseline:** the way it goes now: ask macOS a fixed list, write, build for Darling, ask Darling the same list.

**Expected:** at least ten times as many histories compared for each minute; after three rounds at least half of the mistakes that fresh histories show are gone; and what remains is a list of shortest histories, one for each mistake.

**Strongest other explanation for a gain:** the loop learns its own questions by heart. So the score that counts comes from histories with another seed that the loop never saw, and in the end from Darling.

**Failure:** the rules can't express most of what the short histories show. Then the loop is only a way to describe faults, not to repair them, and the language of the rules has to grow first.

## 6. The same thing under other names (written before anything of it is measured)

The owner's question: could seemingly unrelated frameworks secretly solve identical problems under different names, and could one discovery bring forth hundreds of others?

**What:** every rule that the factory has learned (194 frameworks) is stripped of its names: which property, which class, which selector. What is left is a shape: "keeps its argument in the property that is called like it", "adds the argument to the list whose name is the plural of its own". Then three measurements, on recordings that exist already:

1. How many shapes are there, against how many rules? **Expected:** at least twenty times fewer; the 50 most frequent ones cover more than 80 %.
2. Prediction without a single question. For each framework in turn, a predictor learns from the other 193 only what goes with which words and types, then says how the framework behaves, and macOS's recorded answers judge it. **Expected:** at least 60 % of the answers that say something right. **Baseline:** the plain reading of the declarations (a setter keeps what it is given, a new object is empty, everything else gives nothing).
3. The same function under another name. Every recorded pair of a question and its answer goes into one index, over all frameworks. For a method without a rule, the index names every function that gave the same answers to the same arguments. **Expected:** one in ten of the methods without a rule gets one this way, and four of five of those hold on cases that weren't used to find them.

**What it would be good for:** a method that macOS can't be asked about (1,592 of them, for want of an object to ask) gets the behaviour of its relatives, with a known chance of being right. A new framework needs questions only where the predictor is unsure. A mistake that is mended in one place is mended in all places of the same shape.

**Strongest other explanation for a good result in 2:** most answers are nothing (nil, no, zero) and any predictor is right about those. So those are counted apart, and the baseline gets the same treatment.

**Failure:** 2 no better than the baseline by more than ten points, or 3 finds only trivial functions. Then behaviour is really in the details, names tell little, and asking remains the way.
