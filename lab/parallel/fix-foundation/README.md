# fix-foundation: Foundation and CoreFoundation repairs

**State: stopped on the owner's word, 25 Dec 2026. Unfinished, saved as it stood.**
Nothing here ran in a real Darling. "Checked" below means: compiled and run in the light `bare` setting of `../bare`.

## Numbers
| What | Before | Now | Command (in `../bare`) |
|---|---|---|---|
| Recorded calls answered as macOS 27.3.1 does | 11,142 of 12,975 (85.9 %) | 11,523 (88.8 %) with patches 01-06 and wip/07 | `./calls.sh foundation` |
| Methods with a wrong answer | 505 of 2,589 | 441 | the same |
| Darling's own test programs | 2,147 of 2,505 that ran | **whole run not repeated** | `python3 tests.py` |

After 01-03 alone the first number was 11,318. The new count names one call as worse, `-[NSCalendarDate minuteOfHour]` (20, now 30):
no patch touches it; it looks like the time of the run (inferred, not looked into).

## Patches (apply in this order with `git apply` to the packed tree; checked that they do)
| Patch | Cause | Tests run |
|---|---|---|
| `patches/01` | NSString refuses ranges beyond the end (programs of SDK 27), compare clips | its own, also as a program of SDK 15; all `nsstring` |
| `patches/02` | resolving symlinks, tilde, `/private` | its own; `nsstring` |
| `patches/03` | lossy ASCII, encoding 0, EUC-JP, sizes; a missing file gives nil | its own; `corefoundation` (122 pass; `system-version-platform.c` failed before too) |
| `patches/04` | arrays and ordered sets: intersections, range checks | its own; `orderedset`, `collections` |
| `patches/05` | a progress is cancellable from the start | `progress` calls |
| `patches/06` | undo names, proxy, event group | its own; `undo` 9 of 9; `document`, `textview`, `coredata` nothing lost |
| `wip/07` | invalid characters in URLs are encoded (SDK 14 and later), resource values, old NSURL loading methods, NSFileWrapper from `init`, regular expression error domain | its own, `nsurlhandle`, `filewrapper` pass or are as before; `url` and `filemanager` ran before its last small edit and lost nothing. **In wip because the whole `tests.py` has not run on it** |

Each patch carries its test in `src/external/foundation/tests/` and marks observed behaviour with `QUIRK ... Evidence`.

## Exact next step
1. Apply 01-06 and wip/07, run the whole `python3 tests.py`; "no longer pass" must be empty (known to come and go:
   `nsconnection-protocol-checker-root`, `nsconnection-struct-arguments`, `coregraphics-gstate-lifetime`,
   `quartzcore-display-link-will-fire-handler`, which passed 3 of 3 when repeated). Then move 07 to `patches/`.
2. Numbers, the causes with the most apps behind them:
   - `CFNumber.c` `CVT_COMPAT`: a float to an integer: NaN gives 0, out of range saturates through int64 (1e300: intValue -1, integerValue max, unsigned 2^64-1).
   - `NSDecimalCompare`: NaN against -2.5 gives 1.
   - NSNumberFormatter: `setPositivePrefix:`/`Suffix:` must leave the negative format alone; negative prefix and suffix belong in `format`; the spell-out style loses its setters; default behavior 1040.
3. Dates: NSCalendar symbols of a calendar without a locale ("M01" for "January"); `nextDateAfterDate`, `dateBySetting...` raise where macOS gives nil or a date; `isDate:equalToDate:` with unit 0; NSDateComponents keeps `week` and `weekOfMonth` apart.
4. Small ones: NSAppleEventManager's `methodSignatureForSelector:` hides real signatures (about 18 calls); NSNull `valueForUndefinedKey:`; NSOperation ignores an invalid QoS; NSXML with things that are no nodes ends the program where macOS raises; NSUserDefaults `persistentDomainForName:` of an unknown name; NSHashTable/NSMapTable option checks; formatter units nobody knows; `appStoreReceiptURL`.

## Decisions, and what stays different on purpose
- Limits that came with an SDK are asked with `dyld_get_program_sdk_version()`: ranges at 27, URL characters at 14.
- NSNumber's 1e300 and NaN calls are real behaviour; answers to nonsense arguments (`ODD`) are not copied.
- Left: standard character sets are of a mutable class (harmless); `+defaultCStringEncoding` is MacRoman on macOS and UTF-8 here; bookmark data has another format; XZ and brotli bytes differ; ICU 74 here against 78 there explains date texts with "at".
- Only the environment, not Darling: bundle paths, today's dates, Apple's own ICU calls (`uameasfmt_*`), missing Apple event functions, Etc/UTC against GMT.

## Tools (`tools/`; paths of this machine inside)
`q.sh CLASS[,CLASS] [regex]` one line per wrong call; `ask.py CLASS REGEX` every recorded call with both answers;
`t.sh WORD...` compile and test; `full.sh` all calls; `split.py` commits the hunks that match, one cause per commit.
