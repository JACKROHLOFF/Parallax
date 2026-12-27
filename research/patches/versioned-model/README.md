# Core Data refuses a model with more than one version

`-[NSPersistentContainer initWithName:]` loaded a `.momd` folder only when it held exactly one model. Once an application has changed its model, the folder holds a file for each version, and the container was nil.

## What it changes

With a `VersionInfo.plist` in it, the folder itself is given to `-[NSManagedObjectModel initWithContentsOfURL:]`, which already reads there which version is current.

In `src/external/cocotron` of Darling's source: `patch -p1 < change.patch`. It is made for the version below; newer ones may need it adapted.

## Evidence

Darling `375a89756` with darling-cocotron `ba30c3cdb`, built and started, x86_64: without the change the test fails 5 of 5 times, with it alone it passes 5 of 5, and with all eight patches of that run, too. [Eight patches in a Darling that was built and started](../../whole-darling/README.md) has the recordings and the scripts.

The test needs a model that Apple's `momc` compiled, so it can't run in the fast lab. It takes the one whose source Darling already has in `tests/coredata-compiled-model`.

### On macOS

macOS 27.3: the test passes 5 of 5 times, on arm64 and as x86-64 under Rosetta.

**The first test of this patch was wrong.** It wrote a model by hand, and macOS 27.3 loads no such file. It was replaced on 27 December 2026.

## Not checked

i386 and arm64. In a Darling that was built and started, 213 related tests ended the same way with and without this change (together with four others): 197 pass and 16 fail in both. That was with the first test; the change itself is the same.

## Where it comes from

Apple's "Core Data Model Versioning and Data Migration Programming Guide". The change, the test and this page were written with AI; no person has reviewed them line by line. No Apple program was disassembled.
