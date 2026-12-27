# Searching a calendar can end the program

Searching for a date raised an exception without a way to match or with nothing to match, as on macOS 10.14.

## What it changes

As on today's macOS: without a way to match it is the next time, nothing to match gives nil, and so does a time of day that no day has.

From the top of Darling's source: `patch -p1 < change.patch`. It is made for the version below; newer ones may need it adapted.

## Evidence

Darling `ade0a52cb` (27 December 2026) without other changes, x86-64.

| Test | without the change | with it |
|---|---|---|
| `nscalendar-matching.m` | passes | passes |
| `nscalendar-nothing-to-match.m` | crashes | passes |

Measured in the [fast lab](../../../docs/fast.md). To see it yourself:

```sh
python3 -m parallax fast prove research/patches/calendar-search/change.patch
```

### On macOS

macOS 27.3: the test passes (one run, arm64).

## Not checked

The change was not tried in a Darling that was built and started. Only its own test was run here, not the rest of Darling's.

## Where it comes from

Values and behaviour come from calls that were recorded on macOS 27.3, from outside. It changes an existing test of Darling's, which held the older behaviour: look at that part closely. The change, the test and this page were written with AI; no person has reviewed them line by line. No Apple program was disassembled.
