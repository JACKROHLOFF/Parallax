#!/bin/bash
# rev.sh TIMES NAME...: the review's tests in the Darling of RT, RT_LAY, PREFIX
n=$1; shift; cd /srv/lab/verd/rev; for t in ${@:-main_thread_leaves exit_event_without_descriptors waits_beside_cache_sync thread_ends_on_a_fibre thread_ended_calls foundation_lifetimes nsthread-perform-on-ended-thread kqueue_fork_locks}; do c=""; for i in $(seq $n); do timeout 60 bash /srv/work//srv/parallax/lab/runtime/guest.sh run $PWD/$t > /tmp/rev.$t.$$ 2>&1; c+="$? "; done; echo "$t: exits $c| $(grep -E 'FAIL|fail' /tmp/rev.$t.$$ | head -4 | cut -c1-130 | tr '\n' ';')"; done
