#!/bin/bash
# traceapp.sh WORD OUT SECONDS: waits for a guest program whose command line has WORD, has more than 4 threads and is mldr's, and traces what it does with descriptors
for i in $(seq 1 900); do
  for d in /proc/[0-9]*; do
    [[ $(readlink "$d/exe" 2>/dev/null) == *mldr* ]] || continue
    c=$(tr '\0' ' ' < "$d/cmdline" 2>/dev/null) || continue
    [[ $c == *$1* ]] || continue
    n=$(ls "$d/task" 2>/dev/null | wc -l)
    ((n > ${MIN:-4})) || continue
    echo "${d##*/} $n threads: ${c:0:120}"
    timeout "$3" strace -f -p "${d##*/}" -e trace="${CALLS:-close,close_range,socket,dup,dup2,dup3,accept4,openat,exit}" -o "$2" -s 60 2>&1 | tail -1
    exit
  done
  sleep 0.05
done
echo "nothing found"
