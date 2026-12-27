# A menu can be freed while its item acts

The action of a menu item can remove the item's menu, for example when an application fills its menus anew. If nobody else held the menu, `-performActionForItemAtIndex:` went on with a freed one and posted `NSMenuDidSendActionNotification` with it.

## What it changes

The menu keeps itself alive until the autorelease pool of the event is emptied.

In `src/external/cocotron` of Darling's source: `patch -p1 < change.patch`. It is made for the version below; newer ones may need it adapted.

## Evidence

Darling `ade0a52cb` (27 December 2026) without other changes, x86-64.

| Test | without the change | with it |
|---|---|---|
| `appkit-menu-freed-by-its-action.m` | crashes | passes |

Measured in the [fast lab](../../../docs/fast.md). To see it yourself:

```sh
python3 -m parallax fast prove research/patches/menu-during-action/change.patch
```

### Again, in a whole Darling

Darling `375a89756` with darling-cocotron `ba30c3cdb`, built and started, x86_64: without the change the test fails 5 of 5 times, with it alone it passes 5 of 5, and with all eight patches of that run, too. [Eight patches in a Darling that was built and started](../../whole-darling/README.md) has the recordings and the scripts.

### On macOS

macOS 27.3: the test passes 5 of 5 times, on arm64 and as x86-64 under Rosetta.

## Not checked

In a Darling that was built and started, 213 related tests ended the same way with and without this change (together with four others): 197 pass and 16 fail in both.

## Where it comes from

NSMenu's documentation: the notification's object is the menu with the chosen item. Found with an application that builds its menus in `menuNeedsUpdate:`. The change, the test and this page were written with AI; no person has reviewed them line by line. No Apple program was disassembled.
