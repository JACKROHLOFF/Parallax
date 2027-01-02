#!/bin/bash
# lay.sh NAME BASE 'COMMAND': as layer.sh, on top of the finished layer BASE, which stays as it is
n=$1; b=/out/layers/$2; d=/srv/camp/out/layers/$n; mkdir -p $d/{su,sw,bu,bw}; q=/out/layers/$n
sudo podman exec camp-build unshare -m bash -c "mount -t overlay overlay -o lowerdir=$b/su:/srv/fresh/src,upperdir=$q/su,workdir=$q/sw /srv/fresh/src && mount -t overlay overlay -o lowerdir=$b/bu:/srv/fresh/build,upperdir=$q/bu,workdir=$q/bw /srv/fresh/build && export CCACHE_DIR=/srv/fresh/ccache CCACHE_MAXSIZE=8G LAYER=$q && cd /srv/fresh/src/darling && $3"
