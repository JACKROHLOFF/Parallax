set pagination off
set confirm off
set detach-on-fork off
set schedule-multiple on
set follow-fork-mode parent
set print thread-events off
handle all nostop noprint pass
handle SIGSEGV stop print nopass
