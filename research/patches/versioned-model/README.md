# Core Data refuses a model with more than one version

`-[NSPersistentContainer initWithName:]` loaded a `.momd` folder only when it held exactly one model. Once an application has changed its model, the folder holds a file for each version, and the container was nil.

## What it changes

With a `VersionInfo.plist` in it, the folder itself is given to `-[NSManagedObjectModel initWithContentsOfURL:]`, which already reads there which version is current.

In `src/external/cocotron` of Darling's source: `patch -p1 < change.patch`. It is made for the version below; newer ones may need it adapted.

## Evidence

Darling `ade0a52cb` (27 December 2026) without other changes, x86-64.

The test fails without the change and passes with it. It copies itself into a bundle, which the fast lab can't do, so it needs a whole Darling. Measured by hand in a Darling that was built and started.

## Not checked

The test was not run on macOS. In a Darling that was built and started, 213 related tests ended the same way with and without this change (together with four others): 197 pass and 16 fail in both.

## Where it comes from

Apple's "Core Data Model Versioning and Data Migration Programming Guide". The change, the test and this page were written with AI; no person has reviewed them line by line. No Apple program was disassembled.
