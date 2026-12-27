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

## Not checked

The test was not run on macOS. In a Darling that was built and started, 213 related tests ended the same way with and without this change (together with four others): 197 pass and 16 fail in both.

## Where it comes from

NSMenu's documentation: the notification's object is the menu with the chosen item. Found with an application that builds its menus in `menuNeedsUpdate:`. The change, the test and this page were written with AI; no person has reviewed them line by line. No Apple program was disassembled.
