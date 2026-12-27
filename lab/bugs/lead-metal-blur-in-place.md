---
title: MPSImageGaussianBlur can't draw in place, so two emulators may show no picture
area: lead
status: new
certainty: measured
apps: 2
functions: 168
counted: counted in macOS's border recordings; the gap itself is counted in the source, its effect is a guess
needs: windows, Metal, apps
duplicates:
---

## Expected
`encodeToCommandBuffer:inPlaceTexture:fallbackCopyAllocator:` blurs the texture and answers YES, or NO where it can't.

## Actual
The method is missing in the source of 25 December, 17:33 UTC. vamiga and virtualc64 call it for their picture. That the picture is missing is a guess.

## Evidence
- `farm/reference/seam-macos-27.3.1/virtualc64.txt.xz`, `seam-unseen-1/vamiga.txt.xz`
- branch `claude/compat-research`, `lab/research/`manifest.json`, `metal-blur`

## Reproduce
`farm/farm.py run TAG PARTS vamiga virtualc64`; look for "unrecognized selector" and at the picture. Needs windows and Metal.

## Affected
vamiga, virtualc64.

## Suggested repair
On `MPSUnaryImageKernel`: encode into a new texture and copy back; with no fallback allocator and no way in place, answer NO.

## Test result
