---
title: Open in Terminal, TextEdit and other Apple apps lead nowhere
area: discovery
status: new
certainty: measured
apps: 18
functions: 
counted: apps that asked macOS for it while they were recorded; that they suffer from its absence is a hypothesis
needs: AppKit without a visible window
duplicates:
---

## Expected
`URLForApplicationWithBundleIdentifier:` gives the app's place for Terminal, TextEdit, Preview, Activity Monitor, Music, Photos, Dictionary, Disk Utility, FaceTime, System Events, ColorSync Utility and Keyboard Setup Assistant.

## Actual
No bundle in the source has one of these twelve identifiers. Apple apps that are there: Finder, System Settings (com.apple.systempreferences), Archive Utility, DiskImageMounter; Darling's text editor calls itself org.cocotron.TextEditor. Darling's newest saved source (get_tree.sh of `claude/compat-research`, laid from base commit 7515f45f), read and not run.

## Evidence
Branch `claude/discovery-audit`: the recordings' answers to that one method (`farm/reference/seam-*`, 446 recordings, no blind lists), held against the CFBundleIdentifier of every Info.plist in the source.

## Reproduce
In Darling, for each identifier: `[[NSWorkspace sharedWorkspace] URLForApplicationWithBundleIdentifier: @"com.apple.Terminal"]`. nil confirms it.

## Affected
Terminal: floe, gitx, openinterminal-lite, orchard, repobar, vibetunnel. TextEdit: macpacker, notational-velocity. One or two apps each: bibdesk, cpuinfo, gitahead, ishare, macusb, minmaxcal, prismlauncher, sol, spotmenu, yap-app. The command does nothing or says the app is missing (hypothesis).

## Suggested repair
Small bundles with these identifiers that hand over to the Linux desktop: Terminal to its terminal with the folder, TextEdit, Preview, Photos and Music to the default app of the file. Terminal first, it is half of the list. The text editor that is there could answer for TextEdit.

## Test result
