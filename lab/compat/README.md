# Comparing Darling with macOS

This is an initial instrument. No reference results have been collected yet. The stock test selection covers seven tests that failed in at least one of the saved runs. The new public API probes cover time zones, calendar components, range arithmetic, mutable data, rounded paths and gray bitmap drawing. A batch contains many inputs so we can measure 3,328 cases per architecture with five compilations per architecture. The source for one input can be generated separately.

## Start with the evidence already saved

From this directory in Bash, run

```sh
python3 -m unittest discover -v
python3 triage.py ../unfinished/swiftui-with-authors/evidence/all-ld1{a,x}.tsv > /tmp/ld1-summary-$$.json
```

The saved runs have 1,767 joint passes, 218 joint failures, and eight failures unique to each side. The union of failures is 234. A missing row, no result, a timeout and a failed assertion mean different things. The hints overlap. A usage error suggests we check arguments and assets. It doesn't make the test pass. The counts exclude tests that never reached these TSVs.

Investigate these observations first.

* Both runs print usage instructions in 57 failures. Recover the expected invocation and fixture from the individual tests. Don't execute arbitrary tests on a Mac. Some require Linux backends, private APIs or a separate driver.
* Both fail the Berlin time zone lookup and New York calendar checks. Compare the zones group by name. If UTC works while named zones are missing, check the packaged time zone database and how it is exposed inside the sandbox before changing date arithmetic.
* Seven collection layout tests fail per side. Missing classes can mean a missing binary, a load problem or unfinished code. Check what the built package actually contains first.
* The string deallocator test asks for ARC. The earlier build script used manual memory management. Rebuild it and retain the results even if it still fails.
* A run loop test reports delayed cross-thread work. Treat load, scheduler timing and launch overhead separately. A single elapsed duration cannot establish a performance regression.

## Collect evidence

Use the same commit on both sides. Use a new output file for each collection. The only downloaded inputs are seven standalone public Darling tests. See [Foundation](https://github.com/darlinghq/darling-foundation/tree/a3a4c390fb1176530f99451ecc749112d3408860/tests) and [Cocotron](https://github.com/darlinghq/darling-cocotron/tree/1600562f1da84218069342f010fcd710177ee540/tests). The filenames, revisions and SHA-256 digests in collect.py identify the reviewed sources. If the local lab differs, that test stays unavailable until the difference is reviewed. The generated programs are original and use public interfaces. Keep the JSON, commit ID and exact package/parts revision with every finding.

**On genuine macOS** with Xcode command line tools and Python 3.9+ run

```sh
python3 collect.py macos macos.json
```

For offline use add `--external /path/to/src/external` with the reviewed tests in each module's tests directory. An Intel executable may need a translation runtime on Apple Silicon. Record unavailable results if it doesn't run. Never infer native Intel speed from translated execution. The optional private-branch workflow needs both a push changing `compat/RUN_MACOS` and a head commit starting with `[compat-macos] `. Confirm included minutes, artifact allowance and no paid overage before triggering it. The timeout is ten minutes and the artifact expires after one day. Ordinary source pushes should do nothing.

**On our Linux desktop**, from a clean shell with no other builds active, use the existing lab. The tree under suite must contain the current guest_build.sh. Check the selected package and parts, and replace the label below with their actual identity.

```sh
cd ~/maclab-darling-lab
. src/work/lab/mac-suite/tools/env.sh
C="$LAB/src/work/lab/compat"
cmp suite/guest_build.sh "$C/../mac-suite/suite/guest_build.sh"
# Continue only if the two scripts match. Choose a verified set of built parts.
MACLAB_PARTS="$LAB/devparts-ld" tools/bin/python3 "$C/collect.py" darling "$S/darling.json" --build-id 'replace-with-package-and-parts-identity'
```

Builds are sequential, under a 3 GB systemd user scope. Runs use the existing debug.sh, slot.sh and sandbox.sh, one sandbox at a time. They use the lab's guest SDK and target macOS 11. The macOS reference uses the installed SDK with the same deployment target. SDK-dependent differences require investigation. The program reports failure for any missing or failed observation and keeps the JSON for analysis. It saves progress after each architecture.

## Compare and reproduce

Bring both JSON files to this directory or supply their absolute paths. Use a new directory for examples.

```sh
python3 compare.py macos.json darling.json --examples examples > report.json
python3 probes.py zones 7 > zones-7.m
```

A zero exit requires all expected observations on both architectures to be stable, present and matching. Each case gets compared only against the same architecture and source. A failed test on macOS merits investigation of the test, SDK and environment. Two failures don't establish equivalence. The timings are diagnostic only. Seven upstream tests compare exit outcomes. For generated cases the report saves exact differing values, both repetitions, inputs, architecture, source group and evidence digests. The pixels probe records all 16 bytes. The path probe prints bounds to three decimal places.

Generated examples isolate one input. Rerun them on both systems to check reproducibility. This does not yet minimize arbitrary programs, establish shared root causes, rank by real app impact, or cover full-window pictures, callback sequences or launch workflows. Keep a reduced regression test and evidence for each confirmed fix, then repeat the full suite and real app checks against the integrated package.

## Checking the time zone change

Darling [installs a link to the host's /usr/share/zoneinfo](https://github.com/darlinghq/darling/blob/a187a99405/CMakeLists.txt) and [creates a second guest path](https://github.com/darlinghq/darling/blob/a187a99405/src/startup/darling.c). [NixOS exposes /etc/zoneinfo](https://github.com/NixOS/nixpkgs/blob/master/nixos/modules/config/locale.nix). The package now substitutes a copy of the Nix tzdata tree for the first link. The latest built lab parts by themselves **do not** exercise this packaging change.

The offline test loads sample TZif files from a disposable install tree. For a real test, use the handoff's guarded package build and preserve the previous build. Set BUILD to the new build folder containing the darling link. Leave MACLAB_PARTS empty for the integrated run. In a fresh sandbox, run the pinned [zoneinfo_link.c](https://github.com/darlinghq/darling/blob/a187a99405/tests/src/zoneinfo_link.c) test to check both guest paths and the winter and summer offsets. From the lab root with env.sh sourced, use

```sh
MACLAB_PARTS= ARCHS="arm64 x86_64" LIMIT=90 TEST_LINES=40 timeout 130 ./suite/mactest.sh src/darling-work/tests/src/zoneinfo_link.c
```

Then repeat collect.py with the chosen BUILD and MACLAB_PARTS empty, and compare the old and new package with the same reference. Check calendar-add-unit, nscalendar-date-with-era, nscalendardate-description and nstimezone-coding individually. A missing file, a calendar calculation error and a coding failure need separate evidence. No guest pass is inferred from the installed layout.

## Protect previous passes and test coverage

Run `python3 regressions.py arm64 previous.tsv current.tsv` and repeat with `x86_64` for the other pair. Use the same test selection and environment each time. This command returns nonzero when a test disappears, has no result, loses a pass or produces a new failure. It reports new tests separately from recovered failures. It cannot see tests missing from both inputs or changes in the reason a test fails. Inspect build logs, diagnostics and real app behavior too.

The historical Apple Silicon comparison of `all-ca1all.tsv` and `all-ld1a.tsv` holds 1,773 passes with 226 still failing. Two additional tests pass, quartzcore-layer-3d-render and quartzcore-opengl-layer-neighbours. The two extra passes came from additional coverage. This comparison predates the new Swift source and packaging changes.
