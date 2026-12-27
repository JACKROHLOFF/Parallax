---
title: The Services menu and services offered by apps do nothing
area: lead
status: new
certainty: measured
apps: 22
functions: 
counted: apps that offer services when they start, counted in the border recordings
needs: nothing
duplicates:
---

## Expected
An app offers its services to others (`setServicesProvider:`), and the Services menu lists what fits the selection.

## Actual
`setServicesProvider:` and `registerServicesMenuSendTypes:returnTypes:` are empty, `NSPerformService` only says that it isn't there.

## Evidence
- `src/external/cocotron/AppKit/NSApplication.m`, lines 3403 and 3875
- `compat/shape/honest.tsv` knows it as silent

## Reproduce
Read the source; or `NSPerformService` with a pasteboard, which has to answer YES for a service that a running app offers. No window needed.

## Affected
airsync, bibdesk, sequel-ace, skim, hammerspoon, trex, macpacker and 15 more offer services. The apps work without them.

## Suggested repair
Low in order.

## Test result
