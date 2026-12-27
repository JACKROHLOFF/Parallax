#!/bin/bash
# web-engine.sh PARTS...: lays the web engine (WebKit, WebCore, JavaScriptCore) of Darling's own nightly into each PARTS. A build from source here has only a stand-in for it, and apps with a web view die on that, which says nothing about Darling.
# The nightly comes with "nix build ... --out-link LAB/builds/nightly-darling" (FROM-SOURCE.md); it has to be a Darling of the same days as ours. Our own source changes to the engine aren't in it.
set -euo pipefail
export LAB=${LAB:-/srv/lab}; from=$LAB/builds/nightly-darling/opt/libexec/darling/System/Library/Frameworks
[[ -f $from/WebKit.framework/Versions/A/Frameworks/WebCore.framework/Versions/A/WebCore ]] || { echo "no nightly with a web engine under $from" >&2; exit 1; }
for parts; do
  to=$parts/libexec/darling/System/Library/Frameworks; mkdir -p "$to"
  for name in WebKit JavaScriptCore; do
    rm -rf "${to:?}/$name.framework"; cp -a "$from/$name.framework" "$to/"; chmod -R u+w "$to/$name.framework"
  done
  # programs look for WebKit's Swift part (usr/lib/swift/libswiftWebKit.dylib) in WebKit itself
  python3 "$(dirname "$(readlink -f "$0")")/../mac-suite/tools/ready_made.py" "$parts" | grep "hands on" || true
  chown -R --reference="$parts" "$to/WebKit.framework" "$to/JavaScriptCore.framework"
  echo "$parts: $(du -sh "$to/WebKit.framework" | cut -f1) of web engine"
done
