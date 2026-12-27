---
title: Mac apps stay light on a dark desktop, and do not follow when it changes
area: ui
status: new
certainty: measured
apps: 140
functions:
counted: upper bound, by selectors: surveyed apps that send effectiveAppearance or implement viewDidChangeEffectiveAppearance
needs: windows
duplicates:
---

## Expected
An app follows the system's appearance at the start and while it runs.

## Actual
The machinery inside is there and tested: `NSApplication.m` reads `AppleInterfaceStyle` from the global defaults (line 1438) and listens for `AppleInterfaceThemeChangedNotification` (631). Nothing on the Linux side ever writes the first or posts the second: neither Darling nor this repository contains any reader of the desktop's colour scheme (`org.freedesktop.appearance`, GNOME's `color-scheme`), while our Linux desktop sets that scheme itself (`nixos/desktop.nix` line 290, `generate.py` line 1263). Searched in the source of both; not seen on a screen.

## Evidence
`appkit-appearance-theme.m` posts the notification itself, so it passes. Source: the merged tree of `claude/clever-clarke-vs4j2n` at 66300ecc (`research/forecast/get_tree.sh` of `claude/compat-research` makes it), paths below `src/external/cocotron/AppKit/`. Counted in `compat/demand/needs-2026-12-24.tar.xz`. Nothing was run in Darling by this agent.

## Reproduce
Set the desktop to dark, start any native app. No windowless test here: the fault is a missing link between two systems. Once inside a prefix: `defaults write -g AppleInterfaceStyle Dark` before the start shows that the inside works.

## Affected
Every native app on a dark desktop: white windows among dark ones. Farm pictures are compared with a light macOS, so nothing is noticed.

## Suggested repair
Small, and in our Linux desktop alone if wanted: where `generate.py` applies the scheme, also write or delete `AppleInterfaceStyle` in the prefix and post the notification there. For everybody: the bridge that already speaks to the session bus reads `org.freedesktop.portal.Settings` and follows its `SettingChanged`.

## Test result
