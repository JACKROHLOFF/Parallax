#!/bin/bash
# build.sh: parallel/bare's loader with the clock that jumps (clock.c), as WORK/bare-jump. After bare/build.sh.
set -euo pipefail; here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P); . "$here/../../../parallel/bare/env.sh"; pen=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)
wrap=(); for f in clock_gettime time gettimeofday pthread_cond_wait pthread_cond_timedwait pthread_cond_signal pthread_cond_broadcast nanosleep usleep sleep poll pthread_create sigaction; do wrap+=("-Wl,--wrap=$f"); done
gcc -O1 -g -Wall -c "$pen/clock.c" -o "$WORK/clock.o"
g++ -o "$WORK/bare-jump" "$WORK/bare.o" "$WORK/shim.o" "$WORK/clock.o" "${wrap[@]}" -ldl -lpthread -lm -rdynamic
