#!/bin/bash
# configure.sh TREE WORK: asks Darling's own build description for every file and its real flags (WORK/cfg/compile_commands.json), in about 10 seconds. Builds nothing and needs none of Darling's build tools: what it would look for on the host
# (COMPONENTS: the parts to describe; as given they leave out Python, Ruby, Perl and WebKit, which nothing here needs)
# is answered with a stand-in, because only the lists are wanted. Needs cmake and clang.
set -euo pipefail
tree=$(cd "$1" && pwd -P); mkdir -p "$2"; work=$(cd "$2" && pwd -P); here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P); inc=$here/headers; mkdir -p "$work/cfg"
cat > "$work/pkgyes" <<'P'
#!/bin/bash
for a; do case $a in --version) echo 1.8.1; exit;; --modversion) echo 99.0; exit;; --variable=*) echo /usr; exit;; --cflags*|--libs*) echo; exit;; esac; done; exit 0
P
chmod +x "$work/pkgyes"; so=/usr/lib/x.so; flags=()
for l in LIBXML2 TIFF JPEG PNG_PNG ZLIB FREETYPE Vulkan; do flags+=(-D${l}_LIBRARY=$so -D${l}_INCLUDE_DIR=/usr/include -D${l}_LIBRARY_RELEASE=$so); done
for x in Xrandr Xext Xcursor Xi Xinerama Xrender Xfixes Xcomposite Xdamage Xtst Xss Xft X11; do flags+=(-DX11_${x}_INCLUDE_PATH=/usr/include -DX11_${x}_LIB=$so); done
flags+=(-DX11_xkbfile_INCLUDE_PATH="$inc" -DX11_xkbfile_LIB=$so -DX11_Xkbfile_FOUND=TRUE -DX11_Xkbfile_INCLUDE_PATH="$inc" -DX11_Xkbfile_LIB=$so -DX11_Xkblib_INCLUDE_PATH=/usr/include -DGIF_INCLUDE_DIR="$inc" -DGIF_LIBRARY=$so -DLIBXML2_XMLLINT_EXECUTABLE=/bin/true -DFLEX_EXECUTABLE=/bin/true
  -DBISON_EXECUTABLE=/bin/true -DFFMPEG_LIBRARIES=$so -DFFMPEG_INCLUDE_DIR=/usr/include -DPULSEAUDIO_INCLUDE_DIRS=/usr/include -DPULSEAUDIO_LIBRARIES=$so -DFREETYPE_INCLUDE_DIR_ft2build=/usr/include -DFREETYPE_INCLUDE_DIR_freetype2=/usr/include)
for g in opengl glx gl egl; do flags+=(-DOPENGL_${g}_LIBRARY=$so); done; for g in INCLUDE_DIR EGL_INCLUDE_DIR GLX_INCLUDE_DIR; do flags+=(-DOPENGL_$g=/usr/include); done
cmake -G "Unix Makefiles" -S "$tree" -B "$work/cfg" -DCMAKE_EXPORT_COMPILE_COMMANDS=ON -DTARGET_i386=OFF -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++ -DSWIFT_TOOLCHAIN=OFF -DPKG_CONFIG_EXECUTABLE="$work/pkgyes" -DCMAKE_PROJECT_INCLUDE="$here/hook.cmake" "${flags[@]}" -DCOMPONENTS="${COMPONENTS:-cli,dev_gui_common,dev_gui_frameworks_common,dev_gui_stubs_common,gui_frameworks,gui_stubs}" > "$work/configure.log" 2>&1 || true
[[ -s $work/cfg/compile_commands.json ]] || { grep -A6 "CMake Error" "$work/configure.log" | head -30; exit 1; }
echo "$(grep -c '"file"' "$work/cfg/compile_commands.json") files with their flags"
