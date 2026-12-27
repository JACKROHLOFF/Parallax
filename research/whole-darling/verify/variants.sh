# What is built and tested, for the other scripts here.
#
# variant: patches (by number) : build folders that they change
KERNEL=src/external/xnu/darling/src/libsystem_kernel APPKIT=src/external/cocotron/AppKit COREDATA=src/external/cocotron/CoreData FOUNDATION=src/external/foundation
VARIANTS=(
    "without::"
    "with-1:1:$KERNEL"
    "with-2:2:$KERNEL"
    "with-3:3:$KERNEL"
    "with-4:4:$APPKIT"
    "with-5:5:$APPKIT"
    "with-7:7:$COREDATA"
    "with-9:9:$FOUNDATION"
    "with-all:1 2 3 4 5 6 7 9:$KERNEL $APPKIT $COREDATA $FOUNDATION"
)

# the patch with a number
change() {
    local names=([1]=signal-thread-port [2]=thread-exit [3]=sysv-shared-memory [4]=document-init [5]=menu-during-action [6]=script-first-line [7]=versioned-model [9]=unreadable-pattern)
    echo "$here/../../patches/${names[$1]}/change.patch"
}

# the repository under src/external that a patch belongs to
repository() {
    case $1 in 1|2|3|6) echo xnu;; 4|5|7) echo cocotron;; 9) echo foundation;; esac
}
