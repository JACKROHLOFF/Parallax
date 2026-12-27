---
title: A folder document can fail before the app reads it
area: discovery
status: new
certainty: measured
apps: 1
functions:
counted: GitUp 1.6.0 and a synthetic AppKit bundle on x86-64 Darling
needs: apps
duplicates:
---

## Expected

GitUp's Open command accepts the folder of a valid local repository and shows its branch and history. The application's bundle declares a document class for `public.directory`.

## Actual

GitUp's picker accepts the synthetic Alpha folder, then shows “The file ‘last-mile-alpha’ couldn’t be opened” before any history appears. Both the baseline and pop-up-patched AppKit show the alert on the joined x86-64 build. The same profile can read the copied fixture. It is on branch `fixture-alpha`, and Git reads the expected `Review alpha marker` commit. The Welcome window also covers part of the picker during this task.

## Component evidence

In an independent synthetic bundle, `NSURLTypeIdentifierKey` for an existing folder was `public.folder`. `typeForContentsOfURL:error:` returned `public.folder`. The document controller found the bundle's declared class for `public.directory` and no class for `public.folder`. The source matches declared identifiers by equality. The trace in the follow-up below confirms that GitUp reached this class lookup and failed there.

The native comparison needs a macOS session where Launch Services answers URL type queries. The restricted Mac process returned `kLSDataUnavailableErr` even for existing system directories. Treat that result as unknown for native type resolution.

## Reproduce

Copy `tests/folder-document-type.Info.plist` to the `Contents/Info.plist` of a scratch app bundle. Compile `tests/folder-document-type.m` as `Contents/MacOS/folder-document-type` with AppKit. Run the executable inside the bundle with a plain existing directory. The declared type and class come from the bundle. On a Linux lab, the same source can be built by `suite/guest_build.sh` and launched through the usual sandbox.

For the real app, use GitUp 1.6.0 from `farm/pins.json` and the workflow in `last-mile/README.md`. The joined runtime was `473592e1` on upstream `92d42acb50`, with Sway, Wayland, and software rendering. The fixture was created locally and had no remote.

## Suggested investigation

On native macOS, ask which declared type the controller chooses for a plain folder when the only declaration is `public.directory`. Check packages, exact matches and multiple superclass declarations before changing the selection order. Trace the GitUp controller's type and class with the same fixture to confirm that this is where the app fails. This is in Duet 2's document scope.

## 25 December follow-up on the live Open action

A diagnostic-only library traced the framework calls in the sandboxed GitUp process after selecting the known-good Alpha folder. The same run displayed the existing error alert. This is the first failure in the traced path, before GitUp can read the repository.

```text
folder-trace type receiver=DocumentController folder=last-mile-alpha type=public.folder
folder-trace class receiver=DocumentController type=public.folder class=(nil)
folder-trace make receiver=DocumentController folder=last-mile-alpha type=public.folder document=(nil) error=NSCocoaErrorDomain/256
```

The run was `last-mile-gitup-folder-trace-1798240477` on the same pinned x86-64 lab build. The trace library delegates to the existing implementation. It filters URL logs to the synthetic fixtures. See `../last-mile/tests/folder-open-trace.m` and `../last-mile/README.md`.

The Mac probe confirmed that AppKit's public class lookup is exact with this declaration. The same process returned no class for `public.folder`, `public.volume`, or `com.apple.package`, and returned the declared class for `public.directory`. A process-local diagnostic returned each type through the real URL resource API to check the lookup path without Launch Services. AppKit passed those identifiers through unchanged. The unresolved question is what a native **Open** action passes after a real selection. Trace the returned NSOpenPanel URL and the full open path in the Mac lab. Keep the existing type and class APIs until that comparison identifies the difference.
