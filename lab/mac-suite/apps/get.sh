one() { mkdir -p "$1"; f=${2##*/}; [ "$f" = latest ] && f=iterm2.zip; [ -s "$1/$f" ] || curl -sL --retry 2 -m 900 -o "$1/$f" "$2"; echo "$1 $(stat -c %s "$1/$f") $(sha256sum < "$1/$f" | cut -c1-16) $(file -b "$1/$f" | cut -c1-50)"; }; export -f one
xargs -P4 -L1 bash -c 'one "$0" "$1"' < get.txt
