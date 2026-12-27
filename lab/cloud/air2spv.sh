#!/bin/bash
# air2spv.sh FILE.metallib [OUT-FOLDER]: what Darling's translator makes of a precompiled Metal library, without starting Darling: OUT/shaders.spv, .txt (readable) and .json.
# The translator (indium's Iridium) is built for this computer from the source in the lab; only files that changed are built again. Needs clang++, spirv-dis and spirv-val.
# air2spv.sh --apps OUT-FOLDER ROOT...: the same for every Metal library inside some apps, with one line per kind of fault (mac-suite/suite/metal_check.py).
# To see the other side, take the library's functions apart with llvm-dis (LLVM 21).
set -euo pipefail
: "${LAB:?}"
indium=$LAB/src/darling-work/src/external/metal/deps/indium
work=$LAB/scratch/air2spv
llvm=("$LAB"/none /nix/store/*llvm-21.1.8-dev/include)
library=(/nix/store/*llvm-21.1.8-lib/lib)
here=$(cd "$(dirname "$0")" && pwd)
apps=()
if [[ $1 == --apps ]]; then
  for one in "${@:2}"; do apps+=("$(realpath -m "$one")"); done
else
  file=$(realpath "$1")
  out=${2:-$LAB/scratch/air}
  mkdir -p "$out"
fi
mkdir -p "$work"
cd "$work"
mkdir -p id
[[ -e id/iridium-id.hpp ]] || echo '#define INDIUM_TRANSLATOR_ID "air2spv"' > id/iridium-id.hpp
waiting=()
for name in iridium/air iridium/dynamic-llvm iridium/iridium iridium/spirv mtl2spv/mtl2spv; do
  object=${name##*/}.o
  if [[ ! -e $object || -n $(find "$indium/src/$name.cpp" "$indium/include/iridium" "$indium/private-include/iridium" -newer "$object" -print -quit) ]]; then
    clang++ -std=c++17 -O1 -w "-DHOST_LLVM_LIBNAME=\"libLLVM.so.21.1\"" -Iid "-I$indium/include" "-I$indium/private-include" -isystem "${llvm[-1]}" -c "$indium/src/$name.cpp" -o "$object" &
    waiting+=($!)
  fi
done
for one in "${waiting[@]}"; do wait "$one"; done
if [[ ! -e mtl2spv || -n $(find . -name '*.o' -newer mtl2spv -print -quit) ]]; then
  clang++ ./*.o -ldl "-Wl,-rpath,${library[-1]}" -Wl,--disable-new-dtags -o mtl2spv
fi
# That LLVM needs its own, newer C library: its loader starts the translator.
folders=$(readelf -d "${library[-1]}/libLLVM.so.21.1" | sed -n 's/.*RUNPATH.*\[\(.*\)\]/\1/p')
loader=$(tr ':' '\n' <<< "$folders" | grep glibc | head -1)/ld-linux-x86-64.so.2
printf '#!/bin/bash\nexec "%s" --library-path "%s" "%s" "$@"\n' "$loader" "${library[-1]}:$folders" "$work/mtl2spv" > translate
chmod +x translate
if (( ${#apps[@]} )); then
  MTL2SPV=$work/translate SPIRV_VAL=$(command -v spirv-val) exec python3 -B "$here/../mac-suite/suite/metal_check.py" "${apps[@]}"
fi
./translate "$file" "$out/shaders.spv"
spirv-dis "$out/shaders.spv" -o "$out/shaders.txt"
spirv-val --target-env vulkan1.2 "$out/shaders.spv" && echo "valid: $out/shaders.txt"
