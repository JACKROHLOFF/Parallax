#!/bin/bash
# seeds.sh: puts files into Nix's store that some cloud machines can't fetch from the address that the recipes name, but can get from the same authors in another way.
# Anthropic's containers (December 2026) refuse https://github.com/OWNER/REPO/raw/... of repositories that the session was not given (release files do come), but serve every public repository to git.
# Nix knows a file by its name and sum, so a wrong one is never used: each is held against the sum in the recipe first. What is there already isn't fetched. Seconds.
set -euo pipefail
work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
sum() { openssl dgst -sha256 -binary "$1" | base64; }
there() { [[ -e $(nix-store --print-fixed-path sha256 "$(printf %s "$2" | base64 -d | od -An -tx1 | tr -d ' \n')" "$1") ]]; }
add() {  # FILE SUM
  [[ $(sum "$1") == "$2" ]] || { echo "not the file that the recipe wants: ${1##*/}" >&2; return 1; }
  nix-store --add-fixed sha256 "$1"
}
# the languages of the text reader (nixos/darling/package.nix, textReader): tessdata 4.1.0
declare -A words=([fra]=6sAcHXJUDWCQ+st7L0LdCi7o/FfFvhsgVIrmaOJ2GRM= [spa]=Cw/LtGZRieAauAGeWR8BTdcmBGDeByVD7dSyy07efJY= [ita]=T3R2xhExK+uPjhgoiNoI6mQtmCSuRALMYjX2GrFAZAY= [por]=AWxqNxux5MSP5SGQjPO6PXUfreCrhGrV1AhrVj9cUow=)
need=(); for l in "${!words[@]}"; do there "$l.traineddata" "${words[$l]}" || need+=("$l"); done
if ((${#need[@]})); then
  git -C "$work" init -q tess; git -C "$work/tess" remote add origin https://github.com/tesseract-ocr/tessdata; git -C "$work/tess" config core.sparseCheckout true
  printf '/%s.traineddata\n' "${need[@]}" > "$work/tess/.git/info/sparse-checkout"
  git -C "$work/tess" fetch -q --depth 1 --filter=blob:none origin tag 4.1.0; git -C "$work/tess" checkout -q 4.1.0
  for l in "${need[@]}"; do add "$work/tess/$l.traineddata" "${words[$l]}"; done
fi
# FUSE 2, for the disk images: Ubuntu serves the authors' own archive
fuse=0OadXWCMwi/0hDeRrQl/VU3TJUDdyb7XY4zG/qfBtLU=
there fuse-2.9.9.tar.gz "$fuse" || { curl -fsS -m 120 -o "$work/fuse-2.9.9.tar.gz" https://archive.ubuntu.com/ubuntu/pool/main/f/fuse/fuse_2.9.9.orig.tar.gz; add "$work/fuse-2.9.9.tar.gz" "$fuse"; }
echo "seeds: all there"
