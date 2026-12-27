#!/usr/bin/env bash
# build_guard.sh OUT-FOLDER: watch a running build.sh for that folder. Ends the build when free memory falls below 5 GB, more than
# 2 GB of swap is in use or less than 12 GB of disk is free, and keeps the extremes it saw in OUT-FOLDER/guard.
set -u
out=$(realpath "$1"); mem_floor=${MEM_FLOOR_MB:-5120}; swap_roof=${SWAP_ROOF_MB:-2048}; disk_floor=${DISK_FLOOR_MB:-12288}
least_mem=999999 most_swap=0 least_disk=999999 verdict="ended by itself"
build() { pgrep -f "nix build .*--out-link $out/" ; }
while pids=$(build); do
  while read -r key value _; do case $key in MemAvailable:) mem=$((value / 1024));; SwapTotal:) total=$((value / 1024));; SwapFree:) swap=$((total - value / 1024));; esac; done < /proc/meminfo
  disk=$(df -m --output=avail "$out" | tail -n 1); disk=$((disk))
  (( mem < least_mem )) && least_mem=$mem; (( swap > most_swap )) && most_swap=$swap; (( disk < least_disk )) && least_disk=$disk
  echo "least free memory $least_mem MB, most swap $most_swap MB, least free disk $least_disk MB" > "$out/guard"
  if (( mem < mem_floor || swap > swap_roof || disk < disk_floor )); then
    verdict="CANCELLED: memory $mem MB free, swap $swap MB used, disk $disk MB free"; kill $pids; break
  fi
  sleep 2
done
echo "$verdict" | tee -a "$out/guard"
