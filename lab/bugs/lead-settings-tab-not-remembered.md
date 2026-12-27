---
title: A SwiftUI settings window forgets which tab was open
area: lead
status: new
certainty: hypothesis
apps: 36
functions: 36
counted: apps whose settings tabs were recorded on macOS; 15 of them were seen saving the choice
needs: windows
duplicates:
---

## Expected
macOS saves the chosen tab in the app's own settings as `com_apple_SwiftUI_Settings_selectedTabIndex`, a number from 0. By the name, and by what people see, the window opens at that tab the next time; the recordings show the saving, not the return.

## Actual
OpenSwiftUI neither saves nor reads it: the key isn't in the source, and `AppKitTabViewCoordinator` starts with the first tab when the app gives no selection.

## Evidence
- Recordings, 15 apps: alienator88-sentinel, bettercapture, curiosity, hotkeyclash, ipaverse, keyboard-cowboy, minmaxcal, neodisk, ollamac, orchard, playcover-community, taphouse, tartelet, trex, xcodepilot
- Source: `external/OpenSwiftUI/Sources/OpenSwiftUI/View/Tab/AppKitTabView.swift`, joined tree

## Reproduce
A `Settings` scene with a `TabView` of two tabs and no selection. Choose the second, close, open again; then end the app and open again. Look at `defaults read` of the app. macOS should be asked first: is the tab restored in both cases, and is the key written too when the app has a selection of its own?

## Affected
Every SwiftUI app with settings in tabs, a little.

## Suggested repair
Write the index in `didSelect`, only with a settings window; take it as the first `selectedID` in `setItems` when the app gives no selection and the index exists.

## Test result
