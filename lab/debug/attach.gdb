set pagination off
set confirm off
set detach-on-fork on
set follow-fork-mode parent
set print thread-events off
handle all nostop noprint pass
handle SIGSEGV SIGILL SIGTRAP SIGABRT SIGBUS stop print nopass
