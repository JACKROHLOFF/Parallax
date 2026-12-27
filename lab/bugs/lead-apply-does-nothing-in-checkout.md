---
title: cloud/apply.py says that all patches fit and changes nothing when the tree is a git checkout
area: lead
status: confirmed
certainty: measured
apps: 
functions: 
counted: nobody counted; it falsifies whole runs
needs: nothing
duplicates:
---

## Expected
Every patch is in the tree afterwards, or the tool ends with 1.

## Actual
It prints "1 patches, 0 don't fit", ends with 0, and the file is unchanged, if the Darling tree itself has a `.git`. `git apply` run in a folder of a repository skips paths that it doesn't find there. A tree without `.git`, also one inside another repository, is patched rightly.

## Evidence
- `cloud/apply.py`, the call of `git apply` with `cwd=tree / module`
- seen here again on 25 December with a one-line patch

## Reproduce
```sh
mkdir -p t/src/m p/patches; echo a > t/src/m/f; git -C t init -q
echo '{"one.patch":"src/m"}' > p/patches/modules.json
printf 'diff --git a/f b/f\n--- a/f\n+++ b/f\n@@ -1 +1 @@\n-a\n+b\n' > p/patches/one.patch
python3 cloud/apply.py p t; cat t/src/m/f    # a, should be b
```
Needs no Darling.

## Affected
Whoever builds from a fresh clone: patches of the submodules' folders may be missing without a word.

## Suggested repair
Give `GIT_CEILING_DIRECTORIES` the parent of `tree / module` instead of the tree's: with that, the patch above changes the file (tried).

## Test result
2026-12-25, **confirmed**. Build: none needed: `cloud/apply.py` of this branch at 3e1151a9.

Command: the lines under "Reproduce", three times, and three times without `git init`. With `.git` the tool printed `1 patches, 0 don't fit`, ended with 0 and the file still held `a` (3 of 3). Without `.git` it held `b` (3 of 3). The proposed repair wasn't tried here.
