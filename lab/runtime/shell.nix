# The compilers and libraries that build Darling from source, as nixos/darling/parts.nix lists them, for a machine that can
# reach neither Darling's nightly server nor swift.org (only github.com and cache.nixos.org): no Swift, FUSE 2 from an older nixpkgs.
{ nixpkgs, nixpkgsOld }:
let
  pkgs = import (/. + nixpkgs) { config = { }; overlays = [ ]; };
  old = import (/. + nixpkgsOld) { config = { }; overlays = [ ]; };
  llvmPackages = pkgs.llvmPackages_21;
in
llvmPackages.stdenv.mkDerivation {
  name = "darling-runtime-lab";
  nativeBuildInputs = with pkgs; [ bison cmake flex gperf ninja perl pkg-config (python3.withPackages (p: [ p.pyyaml p.fonttools ])) ruby unifdef wayland-scanner llvm xz ccache patchelf ];
  buildInputs = (with pkgs; [
    cairo curl dbus elfutils expat ffmpeg_8 fontconfig freetype giflib glib libGL libGLU libbsd libcap libedit libgbm
    libjpeg8 libpng libpulseaudio librsvg libtiff libx11 libxcb libxcursor libxext libxi libxkbcommon libxkbfile libxml2
    libxrandr openssl udev vulkan-headers vulkan-loader wayland wayland-protocols linuxHeaders
  ]) ++ [ old.fuse ];
  hardeningDisable = [ "all" ];
  NIX_CFLAGS_COMPILE = "-Wno-unused-command-line-argument";
  OBJC_INCLUDE_PATH = pkgs.lib.makeSearchPathOutput "dev" "include" (with pkgs; [ fontconfig libGL libx11 libxcursor libxext libxfixes libxi libxkbfile libxrandr libxrender xorgproto ]);
  CLANG = llvmPackages.clang; CLANG_UNWRAPPED = llvmPackages.clang-unwrapped; LLD = llvmPackages.lld; COREUTILS = pkgs.coreutils; RBASH = pkgs.bash;
  RUNTIME_LIBS = pkgs.lib.makeLibraryPath ((with pkgs; [ stdenv.cc.cc.lib cairo curl dbus ffmpeg_8 fontconfig freetype giflib libGL libGLU libgbm libglvnd libjpeg libjpeg8 libpng libpulseaudio librsvg libtiff libx11 libxcursor libxext libxi libxkbcommon libxkbfile libxrandr vulkan-loader wayland llvmPackages_21.libllvm ]) ++ [ old.fuse ]);
  TZDATA = pkgs.tzdata;
  ICU = pkgs.lib.getLib pkgs.icu78;  # the same version as Darling's: its data stands in for the packed file, which is only a pointer here
}
