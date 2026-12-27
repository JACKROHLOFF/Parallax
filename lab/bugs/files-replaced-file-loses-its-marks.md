---
title: A document saved with replaceItemAtURL loses its tags, extended attributes and permissions
area: files
status: new
certainty: measured
apps: 96
functions:
counted: upper bound, by imports: apps that send replaceItemAtURL:withItemAtURL:backupItemName:options:resultingItemURL:error:
needs: nothing
duplicates:
---

## Expected
Without `NSFileManagerItemReplacementUsingNewMetadataOnly` the new file keeps the original's metadata (Apple's page on the method). Exactly which parts macOS keeps was not recorded; the test asks it for one extended attribute.

## Actual
The new file takes the old one's place by two renames, and nothing is carried over: an extended attribute of the original is gone, and mode 0600 became 0644. `options` is only read for the backup.

## Evidence
- `src/external/foundation/src/NSFileManager.m:2186` to about `:2308`: two `rename` calls, nothing reads or writes metadata
- Seen in a run of Darling's own code in a plain Linux process (`parallel/bare` of branch `claude/darling-parallel` at `39722789`, tree of `combined-tree.sh`: upstream `92d42acb50` with the 162 patches and `merged.tar.xz`; `factory/source` 01 to 18 not applied), 25 December. No Darling, no macOS: the logic is Darling's, the kernel and the services aren't: attribute there before (3 bytes), gone after (-1); mode 600 before, 644 after
- `compat/demand/needs-2026-12-24.tar.xz` (what 219 surveyed apps link and send)

## Reproduce
branch `claude/files-media-frameworks`, `lab/files-media-frameworks/tests/workflow-document.m` (needs `check.h` beside it). New; its syntax is checked against Darling's headers; it has run only in the Linux trial above, and must pass on macOS first to count. The check is "and keeps the mark".

## Affected
Finder tags and colours, comments, quarantine and "opened from" marks of documents after each safe save; a file made private becomes readable for others (measured for the mode, but whether macOS keeps the mode was not asked).

## Suggested repair
Before the second rename, copy from the original to the new item with `copyfile` (`COPYFILE_XATTR | COPYFILE_ACL | COPYFILE_STAT`, then the new modification date again) unless the option says new metadata only.

## Test result
