# Lane corpus: what 893 more Mac apps need, and whether installers get through

New files only. Every patch applies alone with `git apply` to the combined tree (upstream 92d42acb50 and all patches of `claude/clever-clarke-vs4j2n`), those in `patches/mslc/` in mslc's folder after the lead's eleven. Nothing here has run in a real Darling yet; what ran is said below. Mac apps' files and shader texts stay out of the repository, only facts about them are here.

## Take it

1. `python3 pack.py join ../../compat/demand/needs-2026-12-24.tar.xz needs-2026-12-25.tar.xz ../../compat/demand/needs-2026-12-25.tar.xz`: 1,112 apps instead of 219 for `scoreboard.py`, `bind.py` and every generator that goes by demand (they read the newest pack only, so it has to be the joined one). Read here with `scoreboard.py`'s own loader and `nibkeys.py report`.
2. The patches in the table below, `accelerate-lapack-whole` and `xattr-without-python` first.
3. `run-next.tsv`: the next 60 apps to run on a real Darling, in order.

## Findings the other agents can use

1. **One run writes the whole of LAPACK for Accelerate.** `lapack.h`, which `factory/engines/bind.py` reads, declares only half of LAPACK. The other half (`clabrd`, `dlaqr5` …) stayed shells that return NULL, and SciPy's macOS 14 build asks for 1,696 names of the `$NEWLAPACK` family, of which Darling had 1,123. `lapack/make.py TREE OPENBLAS NEEDS…` takes the missing prototypes from the C translation that OpenBLAS carries and needs no Nix and no build. For the names with 64-bit integers (`dgesv$NEWLAPACK$ILP64`, which NumPy's build for macOS 14 asks for) `lapack/wide.py` reads LAPACK's own descriptions ("IPIV is INTEGER array, dimension (min(M,N))") and writes 1,423 bridges from them. This gives 568 of the 1,149 names that the new apps ask for, none of the 219 did and Darling lacks. Run here: `lapack/test.sh`, 712 comparisons with a real LAPACK under the address sanitizer, 0 wrong. Both files compile for both processors.
2. **The next 30 apps to run are not the popular ones.** `choose.py 30 PACKS…` picks the apps that together touch the most of what all apps ask for: 30 of 1,112 touch 99 % of all requests and 80 % of all different names, classes and messages. With `HAVE=` (apps that already run) it says what each further run adds, so a scarce real Darling never repeats itself.
3. **More reading adds little.** An app nobody has read brings about 0.35 % names that no app read so far asks for (Good and Turing's estimate), and 770 of 1,110 apps ask for nothing that another doesn't ask for as well. `outside.tsv` ranks what this round added.
4. **One shader function that mslc can't do costs an app its whole GPU library.** `slice.py` cuts a Metal text into its functions, each with only what it needs, and compiles each alone (565 functions of ggml in 5 s). In eight different versions of ggml's text, which local AI apps carry, 0 of 8 compile whole, yet 514 of 3,442 functions compile alone, and 763 with `patches/mslc/`. Two proposals: Darling's Metal falls back to this when a text is refused, so that an app gets the functions that work and an honest error for the others, and the causes are ranked by the functions they cost instead of by the first one met.
5. **The next cause to take in mslc is a cast of threadgroup memory** (`(threadgroup float *) shmem` where `shmem` is `threadgroup char *`): it alone stands in the way of 1,353 of those 3,442 functions. After it: arrays of pointers (318) and casts to a matrix pointer (171).
6. **Shaders in real apps are another set than published ones.** Of 202 whole texts mslc takes 63; the patches that brought the published ones from 88 to 98 % add none of these, `patches/mslc/` adds 6. `shaders.tsv` has each text by checksum with its state and its apps. The most frequent one (173 apps) is Dawn's multi-draw helper, which needs `command_buffer` and is asked for only by pages with WebGPU multi-draw.
7. **`/usr/bin/xattr` is called by path in 255 of 893 apps** and isn't in our Linux desktop's build, since it hangs on Python. `patches/xattr-without-python.patch` builds it without. `bspatch` (Sparkle's) stands in 246.
8. **Every fourth disk image is APFS**, and Darling's own reader opens them: 210 images compared file by file with a second reader, all the same (`tests/images/`).
9. **The combined tree's mslc doesn't compile**: `src/parser.h` lacks two declarations, `std::optional<uint32_t> tryParseArrayLength();` and `void parseTypedefArray(Type& target, const std::string& name, bool declares);`. With both added it builds.
10. **A signature is a free test for any reader of Mac files**: every signed program lists a checksum of each of its pages. `macimage.py` was proven that way without a Mac.

## Installers

91 of the 93 packages on GitHub in Homebrew's list were opened (one is over 900 MB, one is gone), 90 stand in `installers.tsv` with a verdict and its reason. By reading alone: 51 install, 17 go through with a step that fails, 4 stop, 7 bring a driver that Darling can't load, 11 are installer apps of their own. With the patches here: 62, 9, 1, 7, 11. All payloads are of a kind that Darling reads.

## Tests of the survey

- Read twice, eight apps give the same files byte for byte.
- Of 26 known apps in the same version, each one's facts are the same as in the old survey, once the same half of the program is read. The old survey read the Intel half of most of them, this one reads the ARM half first (`PREFER=intel` changes that). The lowest macOS version and the order inside nibkeys depend on the order of the files on the disk in both.
- Reading the ARM half brought 11 names in 18 apps that the old survey had not seen: it missed next to nothing.

## Tools

- `casks.py`: Homebrew's list, read more fully than `farm/farm.py` (1,218 GitHub apps instead of 1,007).
- `macimage.py`, `unpress.c`: files out of disk images (HFS+, APFS, all packings), packages and archives; Python and a C compiler, nothing installed.
- `read_apps.py LIST OUT [APP...]`: needs/, nibkeys/, paths/, facts/ (and metal/, which stays local) in the formats of `compat/demand`. `pack.py`: packs and joins them.
- `read_installers.py`, `installers.py`, `darling_programs.py`: what an installer brings and calls, and a verdict for each.
- `outside.py`: what the new apps ask for and none of the known ones did. `choose.py`: which apps to run next.
- `shaders.py`, `slice.py`: the shaders in apps, whole and function by function.
- `lapack/`: finding 1.

## Patches, one cause each

| Patch | What it does | Shown so far |
|---|---|---|
| `accelerate-lapack-whole` | the whole of LAPACK, also with 64-bit integers | compiled for both, 712 checks run here |
| `xattr-without-python` | see 7 | compiled for both |
| `dscl` | users and groups by command, which 6 installers call | compiled for both, 26 checks run here |
| `pkill-pgrep` | both programs over Darling's process list | compiled for both, 11 checks run here with a stand-in for the kernel |
| `tools-lsappinfo-uuidgen-bspatch` | three programs | compiled for both; bspatch run here, also on 300 damaged patches |
| `installer-receipts` | `my.target.receiptForIdentifier` in an installer's JavaScript, and the fourth argument of its scripts | compiled for both, 12 checks of the JavaScript run here; `tests/installer/receipt-package.sh` builds a small package and still needs a real Darling |
| `mslc/functions-and-types-as-template-arguments` | templates that take a function or `constant T &`, typedefs of a parameter list, a filled 8x8 matrix of a template's type, a scalar `dot`, `{}` for a vector constant, an unnamed enum with a type | built and run here; of mslc's 7,359 probes none that held stops holding, 3 new ones hold. No driver has run its output |

## Not reached

Of the 853 apps on the list 38 are missing: 27 are over 400 MB, 6 aren't there or refuse, 4 have another checksum than the list says, and 1 is an ISO image, which `macimage.py` can't read. Direct links outside GitHub were refused by this machine's network.
