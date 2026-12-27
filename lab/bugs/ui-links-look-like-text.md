---
title: Links in text views are neither blue nor underlined, and the pointer does not turn into a hand
area: ui
status: new
certainty: measured
apps: 32
functions:
counted: by imports: surveyed apps that link NSLinkAttributeName; 18 read or set linkTextAttributes
needs: nothing
duplicates:
---

## Expected
`linkTextAttributes` is blue, underlined and the pointing hand by default, and is used to draw every link (NSTextView documentation).

## Actual
`NSTextView.m` stores `linkTextAttributes` and nothing reads it: not the view, not the layout manager, and no default is ever made. `NSLinkAttributeName` is read only for the click (line 3980) and by the search for addresses. `resetCursorRects` (668) puts the text cursor over everything. `NSCursorAttributeName` and `NSToolTipAttributeName` (12 and 4 apps) are read by nobody. The click itself works. Read in source.

## Evidence
Links that come from HTML may carry a colour of their own and look right. Source: the merged tree of `claude/clever-clarke-vs4j2n` at 66300ecc (`research/forecast/get_tree.sh` of `claude/compat-research` makes it), paths below `src/external/cocotron/AppKit/`. Counted in `compat/demand/needs-2026-12-24.tar.xz`. Nothing was run in Darling by this agent.

## Reproduce
Open an About window or a readme with a link. Test: branch `claude/ui-research-vs4j2n`, `lab/ui-research/tests/appkit-text-links-look-like-links.m`, no windows needed.

## Affected
About boxes (credits), licences, release notes, chats and notes: people can't see that there is something to click.

## Suggested repair
Make the default in the initializer. Draw it as macOS does, as temporary attributes over the text's own: in the layout manager, where a run has NSLinkAttributeName and the first text view has linkTextAttributes, let these win. Cursor rectangles over the links in `resetCursorRects`, from the glyph rectangles of each link in the visible range; the same loop can take NSCursorAttributeName.

## Test result
