# Unfinished helpers, saved as they were (Dec 25)

They worked on one computer and hold its paths (`/srv/work/...`): change those first. Nothing here installs anything.

- `get_tree.sh DIR`: the merged Darling source, for reading. A copy of `research/forecast/get_tree.sh` (branch `claude/compat-research`) with the folder corrected. Patch 19 was applied by hand on top. The Swift part of CoreFoundation in the tree that was read had been overwritten with upstream's, so nothing was judged there.
- `check.sh FILE.m`: compiles a guest test for Intel against Darling's headers, links and runs nothing.
- `witness-stubs/`: a few made-up headers, enough to compile `mac-suite/suite/witness.m` with the explorer patch: `EXTRA="-I witness-stubs -I mac-suite/suite" check.sh witness.m`. For checking only, never for a build.
- `mkbugs.py`: writes a bug file in the shared format.
