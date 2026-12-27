# Shader compiler (mslc): 2,357 more published shaders compile

Measured on what Dawn, Skia, naga and SPIRV-Cross publish as their own test output. These are the four writers behind Chrome, Electron, Flutter, wgpu apps and everything on MoltenVK. "Your compiler" is your saved patches and in-work files on mslc 37d93724.

| Writer | Shaders | Your compiler | With these patches |
|---|---|---|---|
| Dawn (Chrome's WebGPU and Skia Graphite) | 21,741 | 88.1 % | 98.5 % |
| Skia (without its 12 files that hold an error) | 350 | 80.6 %, but 260 of the 282 were invalid SPIR-V | 90.6 % |
| naga (wgpu) | 141 | 66.7 % | 75.2 % |
| SPIRV-Cross (MoltenVK) | 536 | 53.7 % | 64.2 % |

- Nothing that compiled before stops compiling. In 3,245 shaders that did, the output is the same byte for byte, except Skia's 260, which were wrong (below).
- mslc's own 7,359 probes: all that held still hold. Nine that said "refused" are now programs that compile.
- **One old fault found and fixed:** a `[[stage_in]]` struct without members (every Skia fragment shader without inputs) gave an `OpCompositeConstruct` without parts, which is not valid SPIR-V.
- What stays: mesh shaders, tessellation and ray tracing (darling-metal has none of them), strings for printf, subgroup matrices, arrays of buffer pointers.

## Take it

`cd` to your mslc source, then `git apply --3way .../patches/0*.patch` (eleven, in order; the last two are tests and the safety net). They touch `src/normalize.cpp` most. The two passes that rewrite pointers to parts of variables run only when the ordinary attempt is refused, so a source that compiled gives the module it always gave.

## Tools

- `judge.py MSLC OUT.tsv NAME=FOLDER...`: compiles all of them and lists causes by count (40 s). `CHECK=1` also checks the output.
- `spvcheck.py FILE.spv`: a small SPIR-V checker in Python for places without spirv-val. It passed 5,504 modules of your compiler without a false alarm and found the fault above. It is no replacement for spirv-val.
- `probes.py MSLC SOURCE [BASELINE]`: mslc's 7,359 probes in 15 s without spirv-val.

## Not proven here

- spirv-val, a Vulkan driver and a real app. Run your usual mslc tests and one app of each kind (Electron with WebGPU, Flutter, a MoltenVK game).
- Three of your own four pairs in `tests/equivalence` (`address_of_a_variable`, `element_accessors`, `resources_in_a_struct`) give two different modules with your compiler as I put it together. That may come from my merge, so check it on your tree.
