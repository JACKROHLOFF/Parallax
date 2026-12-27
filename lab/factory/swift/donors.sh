#!/bin/bash
# donors.sh: fetches open-source versions of Apple's Swift frameworks. Where macOS's interface has the same declaration, the factory takes their body (make.py, "Bodies that open source has").
#   LAB/factory/donors/NAME/MODULE/*.swift and LAB/factory/donors/NAME/CREDIT; MODULE/Headers: its public headers, where Darling's own SDK only has a stand-in for them
# Fixed versions, so that every lab gets the same sources.
set -euo pipefail
TO=${LAB:-/srv/lab}/factory/donors
mkdir -p "$TO"

fetch() {  # NAME URL COMMIT-OR-TAG CREDIT PATTERN...: only the files that fit, into TO/NAME/.clone
  local name=$1 url=$2 at=$3 credit=$4
  shift 4
  local clone=$TO/$name.clone
  [[ "$(cat "$TO/$name/COMMIT" 2>/dev/null)" != "$at" ]] || return 1
  rm -rf "${clone:?}" "${TO:?}/$name"
  mkdir -p "$clone" "$TO/$name"
  git init -q "$clone"
  git -C "$clone" remote add origin "$url"
  git -C "$clone" sparse-checkout set --no-cone "$@"
  git -C "$clone" fetch -q --depth 1 --filter=blob:none origin "$at"
  git -C "$clone" -c advice.detachedHead=false checkout -q FETCH_HEAD
  echo "$credit" > "$TO/$name.credit"
  echo "$at" > "$TO/$name.commit"
}
finish() { mv "$TO/$1.credit" "$TO/$1/CREDIT"; mv "$TO/$1.commit" "$TO/$1/COMMIT"; rm -rf "${TO:?}/$1.clone"; }
into() {  # NAME MODULE FILE...
  local to=$TO/$1/$2
  shift 2
  mkdir -p "$to"
  cp -L "$@" "$to/"
}

if fetch swift-5.2.5 https://github.com/swiftlang/swift.git refs/tags/swift-5.2.5-RELEASE \
  "the overlays published with Swift 5.2.5 (github.com/swiftlang/swift, stdlib/public/Darwin; copyright Apple Inc. and the Swift project authors, Apache License 2.0 with Runtime Library Exception)" \
  '/stdlib/public/Darwin/' '/utils/*.py'; then
  C=$TO/swift-5.2.5.clone
  for m in "$C"/stdlib/public/Darwin/*/; do
    n=$(basename "$m")
    mkdir -p "$TO/swift-5.2.5/$n"
    find "$m" -name '*.swift' -exec cp {} "$TO/swift-5.2.5/$n/" \;
    find "$m" -name '*.swift.gyb' | while read -r g; do
      PYTHONPATH=$C/utils python3 "$C/utils/gyb.py" --line-directive '' -DCMAKE_SIZEOF_VOID_P=8 -o "$TO/swift-5.2.5/$n/$(basename "$g" .gyb)" "$g" 2>/dev/null || echo "not expanded: $n/$(basename "$g")"
    done
  done
  finish swift-5.2.5
fi

# The WebKit that Darling ships, with the public headers as its Xcode build would install them (darling/scripts/snapshot-webkit-headers.py)
if fetch webkit https://github.com/darlinghq/darling-webkit.git 79bbb2c3faadabff48f56340b804a162698c2ac4 \
  "WebKit's own Swift part (github.com/darlinghq/darling-webkit, Source/WebKit/UIProcess/API and Source/JavaScriptCore; copyright Apple Inc., BSD 2-clause license)" \
  '/Source/WebKit/UIProcess/API/Cocoa/*.swift' '/Source/WebKit/UIProcess/API/Swift/' '/Source/WebKit/_WebKit_SwiftUI/' '/Source/JavaScriptCore/JavaScriptCore.swift' '/Source/JavaScriptCore/API/*.h' '/darling/include/'; then
  C=$TO/webkit.clone/Source
  into webkit WebKit "$C"/WebKit/UIProcess/API/Cocoa/*.swift
  [[ ! -d $C/WebKit/UIProcess/API/Swift ]] || find "$C/WebKit/UIProcess/API/Swift" -name '*.swift' -exec cp {} "$TO/webkit/WebKit/" \;
  if [[ -d $C/WebKit/_WebKit_SwiftUI ]]; then
    mkdir -p "$TO/webkit/_WebKit_SwiftUI"
    find "$C/WebKit/_WebKit_SwiftUI" -name '*.swift' -exec cp {} "$TO/webkit/_WebKit_SwiftUI/" \;
  fi
  [[ ! -e $C/JavaScriptCore/JavaScriptCore.swift ]] || into webkit JavaScriptCore "$C"/JavaScriptCore/JavaScriptCore.swift
  for m in WebKit JavaScriptCore; do into webkit $m/Headers "$TO/webkit.clone/darling/include/$m"/*; done
  finish webkit
fi

for d in "$TO"/*/; do echo "$(basename "$d"): $(find "$d" -name '*.swift' | wc -l) files of $(find "$d" -mindepth 1 -maxdepth 1 -type d | wc -l) frameworks"; done
