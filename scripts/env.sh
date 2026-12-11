# shellcheck shell=bash disable=SC2034
# Shared settings for the build scripts. Sourced, not run.
# Override any of these in the environment before running a script.

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

export VITASDK="${VITASDK:-/usr/local/vitasdk}"
export PATH="$VITASDK/bin:$PATH"

# Everything downloaded or generated goes here, outside the repository.
WORK="${TBV_WORK:-$HOME/tbvita-work}"

# Upstream versions the port is based on.
RENPY_TAG="8.4.0.25071206"
PYGAME_SDL2_TAG="renpy-8.4.0.25071206"
SDL2_TAG="release-2.32.8"
PVR_PSP2_TAG="v3.9"
CYTHON_VERSION="3.0.12"
HOST_PYTHON_URL="https://github.com/astral-sh/python-build-standalone/releases/download/20261201/cpython-3.11.18%2B20261201-x86_64-unknown-linux-gnu-install_only_stripped.tar.gz"

# Paths read by engine/vpkbuild/CMakeLists.txt.
export RENPY_DIR="$WORK/renpy"
export PS2_DIR="$WORK/pygame_sdl2"
export SDL2_PVR_DIR="$WORK/sdl2-pvr"
export PVR_INC_DIR="$WORK/pvr-include"
export PVR_STUBS_DIR="$WORK/pvr-stubs"
# Static Python 3.11 for the Vita (see docs/BUILD.md, "Python for the Vita").
export PYTHON_LIB="${PYTHON_LIB:-$WORK/python-vita/libpython3.11.a}"
# Python 3.11 standard library for the Vita, as a zip of .py/.pyc files.
PYTHON_STDLIB_ZIP="${PYTHON_STDLIB_ZIP:-$VITASDK/arm-vita-eabi/lib/python311.zip}"

HOST_PY="$WORK/host-python/bin/python3.11"
CYTHON_SHIM="$WORK/cython-shim"
VPK_DIR="$WORK/vpk"
OUT="$REPO/out"

export PKG_CONFIG_PATH="$VITASDK/arm-vita-eabi/lib/pkgconfig"

step() { printf '\n=== %s\n' "$*"; }
die() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }
