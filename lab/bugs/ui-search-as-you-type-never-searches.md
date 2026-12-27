---
title: Typing in a search field finds nothing until Return is pressed
area: ui
status: new
certainty: measured
apps: 45
functions:
counted: by imports: of 219 surveyed apps, those that link NSSearchField; apps that filter from controlTextDidChange: instead are not hurt, and are not told apart here
needs: nothing
duplicates:
---

## Expected
A search field sends its action after a short pause in typing, at each key if `sendsSearchStringImmediately` is set, and only on Return if `sendsWholeSearchString` is (NSSearchFieldCell documentation).

## Actual
`NSSearchField.m`, `textDidChange:` (line 175) tells the delegate that searching started or ended and sends no action; neither does `-[NSControl textDidChange:]`. The action goes out when editing ends (`NSTextField.m` line 613) and from the cancel button (`NSSearchFieldCell.m` line 303). The two settings are stored in the cell and read by nobody. `searchMenuTemplate` is stored as well and never shown, so the menu with recent searches and search options behind the magnifier is missing (9 apps set it). Read in source.

## Evidence
**A false green light:** `appkit-search-field-delegate`, `...-cancel` and `...-recent-searches` pass, for they ask the delegate calls, the button and the stored list. The farm types into fields and doesn't look whether a list got shorter. Found with `ui-research/settings_nobody_reads.py`. Source: the merged tree of `claude/clever-clarke-vs4j2n` at 66300ecc (`research/forecast/get_tree.sh` of `claude/compat-research` makes it), paths below `src/external/cocotron/AppKit/`. Counted in `compat/demand/needs-2026-12-24.tar.xz`. Nothing was run in Darling by this agent.

**Seen in a run** (2026-12-25, Darling's own code on plain Linux): `workflows/tests/find-in-text-and-lists.m` of `claude/workflows-and-review` types "an" over a list and the list stays whole until Return.

## Reproduce
Type into the search field of a list, don't press Return. Test: branch `claude/ui-research-vs4j2n`, `lab/ui-research/tests/appkit-search-as-you-type.m`, no windows needed.

## Affected
Lists, sidebars, settings, libraries and clipboard histories with a field to filter them: the filter seems dead.

## Suggested repair
In `textDidChange:`, unless the whole string is wanted: cancel the earlier request and send the action with `performSelector:afterDelay:` (at once when that is asked for or the field is empty; else about half a second for one letter and less for more, a guess at what macOS does). Cancel it when Return sends the action, and in dealloc. For the menu: a press on the search button's rectangle pops up a copy of the template, with the items of the tags NSSearchFieldRecentsTitleMenuItemTag and its kin filled in.

## Test result
