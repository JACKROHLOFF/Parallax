#!/bin/bash
# engines.sh [PARTS]: lets the Darling in PARTS (parts-dev) find the open-source engines that its frameworks open by name on the
# Linux side: Tesseract reads text (Vision), ZXing reads and draws codes (Core Image, Vision), OpenBLAS calculates (Accelerate). Once for each folder of parts:
# lay_built.py keeps it. nixos/darling/package.nix does the same for the package.
set -euo pipefail
: "${LAB:?}" "${MACLAB_NIXPKGS:?source cloud-env.sh first}"
parts=${1:-$LAB/parts-dev}; out=$LAB/builds/engines
nix build --impure --expr "with import $MACLAB_NIXPKGS { config = { }; overlays = [ ]; }; symlinkJoin { name = \"maclab-engines\"; paths = [ zxing-cpp openblasCompat (tesseract5.override { enableLanguages = [ \"eng\" \"deu\" ]; }) ]; }" --out-link "$out"
engines=$(readlink -f "$out")/lib
patchelf=$(nix build --impure --print-out-paths --no-link --expr "(import $MACLAB_NIXPKGS { }).patchelf")/bin/patchelf
for loader in "$parts"/libexec/darling/{bin,usr/libexec/darling}/mldr; do
  [[ -f $loader ]] || continue
  found=$("$patchelf" --print-rpath "$loader")
  [[ :$found: == *":$engines:"* ]] && continue
  # A copy: folders of parts share their files by hard links.
  cp -p "$loader" "$loader.new"; "$patchelf" --set-rpath "$found:$engines" "$loader.new"; chown --reference="$loader" "$loader.new"; mv "$loader.new" "$loader"
done
data=$parts/libexec/darling/System/Library/Frameworks/Vision.framework/Versions/A/Resources/tessdata
mkdir -p "$data"
# Upstream's Vision has no resources and so no link to them; a program finds a framework's resources through it.
link=$parts/libexec/darling/System/Library/Frameworks/Vision.framework/Resources
[[ -e $link || -L $link ]] || ln -s Versions/A/Resources "$link"
cp -L --no-preserve=mode,ownership "$out"/share/tessdata/*.traineddata "$data/"; chmod -R a+rX "$data"
echo "engines: $(ls "$data" | tr '\n' ' ')and $(ls "$engines" | grep -cE '\.so\.[0-9]+$') libraries for $parts"
