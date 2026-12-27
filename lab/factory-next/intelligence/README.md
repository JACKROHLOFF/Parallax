# Intelligence: finding out why, by experiment

Branch `factory/intelligence`. Partner: `factory/reconstruction`, whose notes belong in `factory-next/reconstruction/`. Dated notes: `NOTES.md`. What we hand each other: `CONTRACT.md`.

## What went wrong before, in one sentence

Everything so far **compared**; nothing ever **intervened**. A wrong answer was called a cause because it stood before a failure.

The evidence for that, from the consolidation of 26 December (`BUILD.md`, `parallel/*/CONSOLIDATION.md`, `bugs/CONSOLIDATION.md`):

- Repairs mined from recorded calls won 2.3 points on those calls, 0.3 on other questions about the same classes, **0 on subjects not seen before**.
- An app function that replays cleanly works in 72 % of the cases, one that doesn't in 71 %. So a wrong recorded answer says nearly nothing about whether the function works.
- 158 bugs, 33 repairs, none seen to help a real app.

So the number of divergences was never the bottleneck. **Knowing which divergence matters** is.

## The idea

The app's code is the same on both systems. What differs reaches it, or the person, through a few channels:

| Channel | Example | Can we set it to macOS's value while the app runs? |
|---|---|---|
| A. answers | the app asks for a font's height | **yes**: `seam/teach.h` can, and never did it to a real app's functions |
| B. calls into the app | a delegate is told, or not, or in another order | not yet |
| C. what the system does by itself | a button never appears; no code of the app is asked | not yet |
| D. time and order between threads | an answer comes too early | not yet |
| E. files, settings, other programs | a setting is not stored | in part |

An experiment sets one channel, or a chosen part of it, to macOS's value in the running app and looks whether **the function that a person uses** comes out as on macOS. If it does, the cause lies inside what was set. If it doesn't, the cause is proved to lie elsewhere. Both answers are knowledge; a comparison gives neither.

From that follow: the smallest set of answers that mends a function (halving, for all functions of an app in the same run, since the explorer names each one), how sure that is (repeat it, and give wrong answers on purpose as a control), and what no experiment of ours can reach yet, which says what to build next.

## Rules

1. A cause is what an experiment moved. Anything else is called a suspect.
2. Every experiment has a control run of the same build with the same recorder, and its prediction is written down before it runs.
3. The outcome is the function a person uses, never the number of answers.
4. The instrument has to lose before it may win: a planted fault has to be found, a harmless difference has to be let off.
5. Knowledge counts once it predicts something in an app that it wasn't learned from.
