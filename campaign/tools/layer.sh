#!/bin/bash
# layer.sh NAME 'COMMAND': runs COMMAND in the build container, on a private layer over source and build that is kept in /srv/camp/out/layers/NAME
n=$1; d=/srv/camp/out/layers/$n; mkdir -p $d/{su,sw,bu,bw}; q=/out/layers/$n
sudo podman exec camp-build unshare -m bash -c "mount -t overlay overlay -o lowerdir=/srv/fresh/src,upperdir=$q/su,workdir=$q/sw /srv/fresh/src && mount -t overlay overlay -o lowerdir=/srv/fresh/build,upperdir=$q/bu,workdir=$q/bw /srv/fresh/build && export CCACHE_DISABLE=1 && cd /srv/fresh/src/darling && $2"
