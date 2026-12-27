# Last-mile lab work

Run app workflows in the lab's network-isolated sandbox. Pick the ordinary user task, input methods and expected outcome before starting. Use the same application version and synthetic starting files in both builds. Save the visible result and the first interaction that behaved differently. For a persistence task, quit and relaunch inside the same sandbox and profile. Use a fresh run directory per build. In `drive.py`, use `key cmd+q`, `end 10`, then `relaunch`. Subsequent steps follow the new process and the same profile. The second launch omits files supplied as `+FILE` on the first launch. It leaves a separate `APP-launch-2.log` in the run directory.

For a narrow AppKit change, take a private copy of the already built source, CMake build and runtime parts. On the lab, mount the copies at the original paths inside a private mount namespace so absolute paths in CMake and Ninja still work. Read the source path from `CMAKE_HOME_DIRECTORY` and the build path from `CMAKE_CACHEFILE_DIR` in `CMakeCache.txt`. Confirm that the AppKit in the source build and its overlay have the same bytes before changing either. Leave the original copies outside the namespace available as the baseline.

A conventional Ninja plan can regenerate the build or rebuild thousands of targets after a source tree has been copied. For this kind of source-only change, generate a separate manifest for the changed object and the AppKit link outputs. The other inputs must already be present in the private build. The helper keeps the original rule bindings and explicit link inputs so Ninja can create the normal response files. Dry-run it first and inspect the planned actions. Changed headers, generated files, dependencies, or build settings call for an ordinary dependency-aware build.

```bash
# Inside the private namespace, from the copied build directory at its original path.
appkit=src/external/cocotron/AppKit
python3 /path/to/last-mile/tools/frozen-ninja.py lab-build.ninja last-mile.ninja \
  "$appkit/CMakeFiles/AppKit_obj.dir/NSPopUpButton.m.o" \
  "$appkit/AppKit_x86_64" \
  "$appkit/AppKit"
ninja -n -f last-mile.ninja "$appkit/AppKit"
ninja -j2 -f last-mile.ninja "$appkit/AppKit"
```

For a different architecture or target, use the concrete output paths printed by `ninja -t query`. Put the rebuilt framework into a private copy of the baseline runtime overlay at `libexec/darling/System/Library/Frameworks/AppKit.framework/Versions/C/AppKit`. Compare hashes and run the same probe and app workflow with each overlay. `cloud/as-lab.sh` with `MACLAB_PARTS` and `suite/mactest.sh` runs the component probe. `suite/debug_keep.sh drive.sh` permits mouse and keyboard observation without editing the shared runner or touching the desktop outside the sandbox.

For GitUp 1.6.0, use two local repositories, each with a distinct branch, recent commit and one known changed line. Inspect a real commit and its change, close the project, then verify the **Recently Opened…** entry opens the intended repository. Repeat after Cmd-Q and relaunch. In the picker, navigate to the *parent* of the fixture repository, single-select the folder, and activate Open. Navigating into the repository leaves the path chooser inside it without selecting the repository. The pinned application and public archive digest are in `farm/pins.json`.


To trace the document path, build `tests/folder-open-trace.m` with `DYLIB=1` and the lab's `suite/guest_build.sh`, and set `WATCH` to that probe's basename when running `suite/debug_keep.sh drive.sh`. Make the probe visible under `$LAB/probes` and pass `WATCH` through the sandbox. It logs type lookup, class lookup, and document construction. Put the disposable repositories under `/private/var/tmp/last-mile-repos` to enable the URL-specific output. The trace forwards each call to the unmodified implementation.
