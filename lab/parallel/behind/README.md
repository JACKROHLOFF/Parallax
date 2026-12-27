# behind: one run also shows what is wrong behind the first fault

**Why.** In the run un-2 of 25 December, 193 of 521 functions of 28 apps (37 %) stood "behind another": a menu item was off or a button missing, so nobody saw whether the ten things behind it work. They come to light only after the first fault is repaired, built and run again, one layer for each round of the lab.

**What.** macOS's recording names the action of every step. At the very end of an app's run, when nothing can be spoiled any more, the explorer sends that action by hand: to the menu item's own target although the item is off, or to whoever takes it (responder chain, the window's controller and delegate). From there it goes on as always.

**Honest counting.** Nothing of it counts as working. It lies apart (`explored["behind"]`), `explored.jsonl`, `functions.py` and every number stay as they are. It is off unless you ask for it.

**Use**, from the repository's top:

    git apply lab/parallel/behind/behind.patch    # explore.h, witness.m, farm_use.py: 68 lines, new ones only
    BEHIND=1 farm/farm.py ...                                               # up to 20 s more for each app that has a recording (BEHIND_SECONDS)
    parallel/behind/behind.py TAG [APP...]                                  # the causes behind, by apps and functions; "same" there means: only the step itself is wrong

**Tried** (`check.sh`, 12 s, no Darling): a small app with two menu items and a button is explored whole; then all three ways in are broken. `explore` finds 1 of 6 functions, `behind` the other 5, each with exactly what it did in the whole app. The app runs on Darling's own AppKit in `bare/`.

**Not tried**: a real app in a real Darling, and `farm_use.py`'s new method (it compiles; the same steps are run by `try.py`). An action whose target is an object that only the nib knows is taken only when the menu item is there; otherwise it says "nobody takes its action".
