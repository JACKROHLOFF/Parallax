#!/usr/bin/env bash
# swiftbuild.sh TARGET...: devbuild.sh's build, held to 10 GB of memory: Swift's compiler can take several at a time.
cd -P "$(dirname "$0")" && exec systemd-run --user --scope --quiet -p MemoryMax=10G -p MemorySwapMax=512M ./devbuild.sh build "$@"
