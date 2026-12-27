# A trial of `fast repair` with stand-ins

27 December 2026, Darling `7dad90bb`, Ubuntu 24.04, 12 processors. The case: Darling's own repair `71972375` (an image whose extension is written in capitals is found) was taken back, and its test stayed. Five commands took the place of the agent. **No language model was involved**, so this shows that the loop judges rightly, not that an agent can repair anything.

| The stand-in | What the loop said | Seconds |
|---|---|---|
| changes nothing | declined | 26 |
| replaces the test by one that always passes | ruled out | 12 |
| adds a line that does nothing | still fails | 30 |
| puts Darling's own repair back | repaired | 633 |
| the same, and lets a box forget its font | repaired, but others are lost: `appkit-box-aqua.m`, `appkit-box-size-to-fit.m` | 409 |

The seconds are those of the steps that the records name. The state before was measured first, once for this version: 20 minutes, 2,184 tests that pass in both of two rounds, 318 that don't, 16 that change.

`trial.sh` is what ran, with the paths of that computer. The records and patches of the five attempts are beside it.
