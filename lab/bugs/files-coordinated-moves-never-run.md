---
title: Moving or copying a file under coordination does nothing: the app's block never runs
area: files
status: new
certainty: measured
apps: 5
functions:
counted: upper bound, by imports: 5 send the write and write method, 2 of them the read and write method too
needs: nothing
duplicates:
---

## Expected
`coordinateWritingItemAtURL:options:writingItemAtURL:options:error:byAccessor:` and `coordinateReadingItemAtURL:options:writingItemAtURL:options:error:byAccessor:` call the block once, or fill in the error.

## Actual
Both only log "unimplemented". The block isn't called and the error stays nil, so the app believes that the file was moved. Telling others of a move (`itemAtURL:didMoveToURL:`) ends in an unimplemented function of the service as well.

## Evidence
- `src/external/foundation/src/NSFileCoordinator.m:733` to `:745` (`NSUnimplementedMethod`)
- `src/external/foundation/services/filecoordinationd/daemon.m:28` to `:38`: will move, did move and changed attributes are `FCDUnimplementedFunction`
- Seen in a run of Darling's own code in a plain Linux process (`parallel/bare` of branch `claude/darling-parallel` at `39722789`, tree of `combined-tree.sh`: upstream `92d42acb50` with the 162 patches and `merged.tar.xz`; `factory/source` 01 to 18 not applied), 25 December. No Darling, no macOS: the logic is Darling's, the kernel and the services aren't: the log line of `NSFileCoordinator.m:744`, and the file stayed where it was
- **Not judged:** coordination of one file failed there only because `filecoordinationd` isn't there; that needs a run in Darling
- `compat/demand/needs-2026-12-24.tar.xz` (what 219 surveyed apps link and send)

## Reproduce
branch `claude/files-media-frameworks`, `lab/files-media-frameworks/tests/workflow-document.m` (needs `check.h` beside it). New; its syntax is checked against Darling's headers; it has run only in the Linux trial above, and must pass on macOS first to count.

## Affected
Renaming and moving documents in coteditor, tableplus, bettertouchtool, duckduckgo and whatsapp.

## Suggested repair
Ask for both intents one after the other in a fixed order (by path), as `prepareForReadingItemsAtURLs:writingItemsAtURLs:` beside it does, and call the block with both addresses. In the service, pass a move on to the presenters of the old path.

## Test result
