# Detectors that were wrong too often

The loop doesn't run them. To try one again, change it, move it back to `detectors/` and judge a fresh sample (`loop.py sample`); it comes back when at least one lead in three is real.

| Detector | Right | Why it fails |
|---|---|---|
| `says-so-itself` | 1 of 9 | comments that sound like an admission mostly explain a decision |
| `looked-up-and-dropped` | 1 of 9 | unused variables are leftovers; the one real find was the bug that taught it |
| `law-not-kept` | 1 of 15 | the callbacks come once the situation is there; `parallel/laws/world.m` has too few situations |

`super-not-there` (1 of 6) and `always-raises` (1 of 9) were changed instead: the first now asks the running classes, the second leaves out what is private, documented to raise, or never sent by a surveyed app.
