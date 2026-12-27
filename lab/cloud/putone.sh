#!/bin/bash
# putone.sh PARTS NAME BUILT: replace one library of a parts folder by a newly built one (a new file, as parts may share it)
set -e
lab=${LAB:?source env.sh first}
for old in $(find "$lab/$1/libexec" -name "$2" -type f -size +64k -path "*/$2.framework/*"); do
  cp "$lab/devbuild/$3" "$old.new"
  chown lab "$old.new"
  mv "$old.new" "$old"
  echo "$old"
done
