# Repairs that Claude wrote

Claude (Opus 5.6) found the causes and wrote these three. No free model's text is in them. Three drafts of the storyboard repair by Nemotron 3 Ultra came before. None of them compiled.

| Repair | File | In the measured build | What was wrong |
|---|---|---|---|
| Storyboard segues | `storyboard-segues.py` | yes | Darling knew only the embed segue. A menu item that opens a window, sheet or popover from a storyboard decoded to nil, and the program ended at launch. |
| Bindings write back | `control-binding.py` | yes | When a program set the text of a bound control itself, Darling wrote the value back into the model. macOS does that only for what a person enters. A model without a setter ended the program. |
| The main thread's stack | `main-stack.py` | **no** | The reported top of the stack wasn't aligned to a page, and only its first 64 KB were mapped. Java's runtime refused to start. Left out of this measurement on the owner's request, like all work on Java. |

Each file is a small program that makes the change in a checkout of Darling at `4ca758cba7`. Run it from the top of the source.

Two more repairs came from cases that Claude diagnosed and a free model (Nemotron 3 Ultra) then wrote: `free-models/b01.a3.md` (cells of tables in storyboards, third attempt) and `free-models/b03.a1n.md` (`NSSlider.sliderType`, first attempt).

Nobody who works on Darling has reviewed any of this.
