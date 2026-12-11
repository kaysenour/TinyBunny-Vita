#!/bin/bash
# Downloads and prepares everything the engine build needs, in $TBV_WORK
# (default ~/tbvita-work). Safe to run again: finished steps are skipped.
#
# Needs: Linux or WSL, VitaSDK, git, curl, unzip, cmake, make, and the
# Python 3.11 for the Vita described in docs/BUILD.md.
set -euo pipefail
source "$(dirname "$0")/env.sh"

[ -x "$VITASDK/bin/arm-vita-eabi-gcc" ] || die "VitaSDK not found in $VITASDK"
[ -f "$VITASDK/arm-vita-eabi/include/python3.11/Python.h" ] || die "Python 3.11 headers for the Vita are missing (see docs/BUILD.md)"
[ -f "$PYTHON_LIB" ] || echo "WARNING: $PYTHON_LIB not found yet; the eboot step will need it (see docs/BUILD.md)"
mkdir -p "$WORK"

step "Host Python 3.11 + Cython $CYTHON_VERSION"
if [ ! -x "$HOST_PY" ]; then
  curl -fsSL -o "$WORK/host-python.tar.gz" "$HOST_PYTHON_URL"
  mkdir -p "$WORK/host-python.tmp"
  tar xzf "$WORK/host-python.tar.gz" -C "$WORK/host-python.tmp"
  mv "$WORK/host-python.tmp/python" "$WORK/host-python"
  rm -rf "$WORK/host-python.tmp" "$WORK/host-python.tar.gz"
fi
"$HOST_PY" -m pip install -q "cython==$CYTHON_VERSION" setuptools
mkdir -p "$CYTHON_SHIM"
printf '#!/bin/sh\nexec "%s" -m cython "$@"\n' "$HOST_PY" > "$CYTHON_SHIM/cython"
chmod +x "$CYTHON_SHIM/cython"

step "Pure-Python packages for the Vita (ecdsa, six)"
if [ ! -d "$WORK/pypkgs/ecdsa" ]; then
  "$HOST_PY" -m pip install -q --no-deps --target "$WORK/pypkgs" ecdsa six
fi

step "Ren'Py $RENPY_TAG + port changes"
if [ ! -d "$RENPY_DIR" ]; then
  git -c advice.detachedHead=false clone -q --depth 1 --branch "$RENPY_TAG" https://github.com/renpy/renpy.git "$RENPY_DIR"
fi
# The files in engine/renpy replace their upstream versions.
cp -r "$REPO/engine/renpy/." "$RENPY_DIR/"

step "pygame_sdl2 $PYGAME_SDL2_TAG"
if [ ! -d "$PS2_DIR" ]; then
  git -c advice.detachedHead=false clone -q --depth 1 --branch "$PYGAME_SDL2_TAG" https://github.com/renpy/pygame_sdl2.git "$PS2_DIR"
fi
# Cython 3 needs this directive for the old pygame_sdl2 sources.
for f in "$PS2_DIR"/src/pygame_sdl2/*.pyx "$PS2_DIR"/src/pygame_sdl2/*.pxd; do
  grep -q 'cython: legacy_implicit_noexcept' "$f" || sed -i '1i # cython: legacy_implicit_noexcept=True' "$f"
done

step "PVR_PSP2 $PVR_PSP2_TAG (GLES2 driver for the Vita)"
if [ ! -d "$WORK/pvr-release" ]; then
  base="https://github.com/GrapheneCt/PVR_PSP2/releases/download/$PVR_PSP2_TAG"
  curl -fsSL -o "$WORK/pvr_rel.zip" "$base/PSVita_Release.zip"
  curl -fsSL -o "$WORK/pvr_stubs.zip" "$base/vitasdk_stubs.zip"
  mkdir -p "$WORK/pvr-release" "$WORK/pvr-stubs.tmp"
  unzip -q -o "$WORK/pvr_rel.zip" -d "$WORK/pvr-release"
  unzip -q -o "$WORK/pvr_stubs.zip" -d "$WORK/pvr-stubs.tmp"
  mkdir -p "$PVR_STUBS_DIR"
  find "$WORK/pvr-stubs.tmp" -type f -name '*.a' -exec cp {} "$PVR_STUBS_DIR/" \;
  rm -rf "$WORK/pvr-stubs.tmp" "$WORK/pvr_rel.zip" "$WORK/pvr_stubs.zip"
fi
if [ ! -d "$PVR_INC_DIR" ]; then
  git -c advice.detachedHead=false clone -q --depth 1 --branch "$PVR_PSP2_TAG" https://github.com/GrapheneCt/PVR_PSP2.git "$WORK/pvr-src"
  cp -r "$WORK/pvr-src/include" "$PVR_INC_DIR"
  rm -rf "$WORK/pvr-src"
fi

step "SDL2 $SDL2_TAG with the PVR video backend"
if [ ! -f "$SDL2_PVR_DIR/lib/libSDL2.a" ]; then
  [ -d "$WORK/SDL2" ] || git -c advice.detachedHead=false clone -q --depth 1 --branch "$SDL2_TAG" https://github.com/libsdl-org/SDL.git "$WORK/SDL2"
  cmake -S "$WORK/SDL2" -B "$WORK/sdl2-build" \
    -DCMAKE_TOOLCHAIN_FILE="$VITASDK/share/vita.toolchain.cmake" \
    -DVIDEO_VITA_PVR=ON -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_C_FLAGS="-I$PVR_INC_DIR" \
    -DCMAKE_INSTALL_PREFIX="$SDL2_PVR_DIR"
  cmake --build "$WORK/sdl2-build" -j"$(nproc)"
  cmake --install "$WORK/sdl2-build"
fi

step "Done. Next: scripts/build.sh"
