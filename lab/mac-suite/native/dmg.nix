with import /nix/store/p7yx739q7ips4f9a1a26k509id1kd85i-source {}; mkShell { packages = [ cmake ninja pkg-config icu zlib bzip2 openssl libxml2 fuse xz ]; hardeningDisable = [ "all" ]; }
