# finish.sh OUT: after the installation: the Linux programs find the libraries that they open by name; time zones are there.
set -euo pipefail; root=$1/libexec/darling
for elf in "$1"/bin/{darling,darlingserver} "$root"/bin/mldr "$root"/usr/libexec/darling/mldr "$root"/lib/*.so; do
  [[ -f $elf && ! -L $elf && $(head -c 4 "$elf" | tail -c 3) == ELF ]] || continue
  patchelf --set-rpath "$(patchelf --print-rpath "$elf"):$RUNTIME_LIBS:$root/lib" "$elf"
done

# ICU's data comes packed through Git LFS; without that, the same data out of the Linux library of the same version (a symbol of it, whole).
data=$root/usr/share/icu/icudt78l.dat
if [[ ! -s $data ]]; then
  lib=$(readlink -f "$ICU/lib/libicudata.so.78"); read -r at size < <(readelf -sW --dyn-syms "$lib" | awk '$8 == "icudt78_dat" { print $2, $3; exit }')
  mkdir -p "${data%/*}"; python3 -c 'import sys; lib, at, size, to = sys.argv[1:]; open(to, "wb").write(open(lib, "rb").read()[int(at, 16):][:int(size, 0)])' "$lib" "$at" "$size" "$data"
fi
echo "installed: $1"
