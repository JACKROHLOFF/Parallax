#!/bin/bash
# links.sh PARTS: the links of frameworks that the nightly doesn't have. Called by try.sh and whole.sh.
export LAB=${LAB:-/srv/lab}; parts=${1:?a parts folder}
# A framework that the nightly doesn't have brings no links with it (the build installs only files here): without them nothing finds its library by its usual path.
# ONLY=links leaves Swift's runtime (below) alone.
package=$(readlink -f "$LAB/builds/all95-lab/darling") nightly=
for at in "$package/opt/libexec/darling" "$package/libexec/darling"; do [[ -d $at/System/Library/Frameworks ]] && { nightly=$at/System/Library; break; }; done
[[ -n $nightly ]] || { echo "links.sh: no frameworks in $package: nothing can be said about what is missing" >&2; exit 1; }
for f in "$parts"/libexec/darling/System/Library/{Frameworks,PrivateFrameworks}/*.framework; do
  name=$(basename "$f" .framework); kind=$(basename "$(dirname "$f")")
  [[ -d $f/Versions && ! -e $nightly/$kind/$name.framework && ! -e $f/$name ]] || continue
  version=$(find "$f/Versions" -mindepth 1 -maxdepth 1 -type d -printf '%f\n' | head -1)
  [[ -n $version && -e $f/Versions/$version/$name ]] || continue
  [[ -e $f/Versions/Current ]] || ln -s "$version" "$f/Versions/Current"
  ln -s "Versions/Current/$name" "$f/$name"; [[ -e $f/Resources || ! -d $f/Versions/$version/Resources ]] || ln -s Versions/Current/Resources "$f/Resources"
  echo "links for $kind/$name"
done
[[ ${ONLY:-} != links ]] || exit 0
# Swift's own runtime (libswiftCore and what belongs to it) lies in the source tree and no build step installs it: a package that was built without it, as in the lab from source, gets it here.
runtime=$LAB/src/darling-work/src/external/swift
for f in "$runtime"/libswift*.dylib; do [[ $(stat -Lc %s "$f" 2> /dev/null) -gt 10000 ]] || continue  # smaller: what Git LFS leaves in place of a file
  mkdir -p "$1/libexec/darling/usr/lib/swift"; to=$1/libexec/darling/usr/lib/swift/$(basename "$f"); [[ -e $to && $f == *Observation* ]] || cmp -s "$f" "$to" || { rm -f "$to"; cp -P "$f" "$to"; }; done
