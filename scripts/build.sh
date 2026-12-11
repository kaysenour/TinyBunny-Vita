#!/bin/bash
# Builds the engine VPK from the sources prepared by setup.sh.
#
#   bash scripts/build.sh            all steps
#   bash scripts/build.sh STEP...    only these steps, in this order:
#     generate  Cython: .pyx -> .c for Ren'Py and pygame_sdl2
#     eboot     compile and link eboot.bin
#     zip       lib/python311.zip (stdlib + Ren'Py + pygame_sdl2 + helpers)
#     vpk       out/TinyBunny.vpk
#
# The LiveArea pictures are not in the repository (see livearea/README.md).
# Without them the VPK gets a plain generated icon.
set -euo pipefail
source "$(dirname "$0")/env.sh"

STEPS=("$@"); [ ${#STEPS[@]} -gt 0 ] || STEPS=(generate eboot zip vpk)
mkdir -p "$VPK_DIR" "$OUT"

do_generate() {
  step "Cython: pygame_sdl2"
  ( cd "$PS2_DIR"
    PATH="$SDL2_PVR_DIR/bin:$CYTHON_SHIM:$PATH" PYGAME_SDL2_STATIC=1 "$HOST_PY" setup.py generate
    mkdir -p gen3-static/pygame_sdl2
    cp gen3-static/pygame_sdl2.*_api.h gen3-static/pygame_sdl2/ )
  step "Cython: Ren'Py"
  ( cd "$RENPY_DIR"
    PATH="$SDL2_PVR_DIR/bin:$CYTHON_SHIM:$PATH" RENPY_STATIC=1 RENPY_CYTHON="$CYTHON_SHIM/cython" "$HOST_PY" setup.py generate )
}

do_eboot() {
  step "eboot.bin"
  [ -f "$PYTHON_LIB" ] || die "$PYTHON_LIB not found (see docs/BUILD.md)"
  cmake -S "$REPO/engine/vpkbuild" -B "$WORK/build-eboot"
  cmake --build "$WORK/build-eboot" -j"$(nproc)"
  cp "$WORK/build-eboot/eboot.bin" "$VPK_DIR/eboot.bin"
  md5sum "$VPK_DIR/eboot.bin"
}

do_zip() {
  step "python311.zip"
  [ -f "$PYTHON_STDLIB_ZIP" ] || die "$PYTHON_STDLIB_ZIP not found (see docs/BUILD.md)"
  local stage="$WORK/zip-stage"
  rm -rf "$stage"; mkdir -p "$stage"
  unzip -q "$PYTHON_STDLIB_ZIP" -d "$stage"
  find "$stage" -name __pycache__ -type d -prune -exec rm -rf {} +
  # Ren'Py, pygame_sdl2 and the helper modules as -OO .pyc next to where
  # the .py would be. renpy/common stays loose in the VPK.
  "$HOST_PY" -I - "$stage" "$RENPY_DIR" "$PS2_DIR" "$WORK/pypkgs" "$REPO/engine/python" \
      "$VITASDK/arm-vita-eabi/lib/python3.11/subprocess.py" <<'PY'
import os, sys, py_compile
stage, renpy_dir, ps2_dir, pypkgs, helpers, subprocess_py = sys.argv[1:]
def add(src, name):
    out = os.path.join(stage, name + "c")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    py_compile.compile(src, cfile=out, dfile=name, doraise=True, optimize=2)
def tree(root, prefix, skip=()):
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x != "__pycache__"]
        rel = os.path.relpath(d, root)
        if any(rel == s or rel.startswith(s + os.sep) for s in skip):
            continue
        for f in files:
            if f.endswith(".py") and not f.startswith("test_"):
                add(os.path.join(d, f), os.path.normpath(os.path.join(prefix, rel, f)))
tree(os.path.join(renpy_dir, "renpy"), "renpy", skip=("common",))
tree(os.path.join(ps2_dir, "src", "pygame_sdl2"), "pygame_sdl2")
tree(os.path.join(pypkgs, "ecdsa"), "ecdsa")
add(os.path.join(pypkgs, "six.py"), "six.py")
# subprocess.py with the Vita exception (no fork/exec), see docs/BUILD.md.
if os.path.exists(subprocess_py):
    add(subprocess_py, "subprocess.py")
for f in os.listdir(helpers):
    if f.endswith(".py"):
        add(os.path.join(helpers, f), f)
PY
  mkdir -p "$VPK_DIR/lib"
  rm -f "$VPK_DIR/lib/python311.zip"
  ( cd "$stage" && zip -qrX "$VPK_DIR/lib/python311.zip" . )
  for need in renpy/script.pyc pygame_sdl2/__init__.pyc ecdsa/__init__.pyc six.pyc tbsprite.pyc subprocess.pyc; do
    unzip -l "$VPK_DIR/lib/python311.zip" "$need" >/dev/null || die "python311.zip has no $need"
  done
  ls -la "$VPK_DIR/lib/python311.zip"
}

do_vpk() {
  step "TinyBunny.vpk"
  [ -f "$VPK_DIR/eboot.bin" ] && [ -f "$VPK_DIR/lib/python311.zip" ] || die "run the eboot and zip steps first"
  cp "$RENPY_DIR/renpy.py" "$VPK_DIR/renpy.py"
  rm -rf "$VPK_DIR/renpy"; mkdir -p "$VPK_DIR/renpy"
  cp -r "$RENPY_DIR/renpy/common" "$VPK_DIR/renpy/common"
  find "$VPK_DIR/renpy" -name '*.rpyc' -delete -o -name '*.rpymc' -delete
  # Optional: precompiled .rpyc/.rpymc for renpy/common (saves time on the
  # first launch). Without them the Vita compiles the files itself.
  if [ -n "${COMMON_RPYC_DIR:-}" ]; then cp -r "$COMMON_RPYC_DIR/." "$VPK_DIR/renpy/common/"; fi
  mkdir -p "$VPK_DIR/module"
  cp "$WORK"/pvr-release/{libgpu_es4_ext,libIMGEGL,libpvrPSP2_WSEGL,libGLESv1_CM,libGLESv2}.suprx "$VPK_DIR/module/"

  vita-mksfoex -s TITLE_ID=TINYBUNNY -d ATTRIBUTE2=12 "Tiny Bunny" "$VPK_DIR/param.sfo"
  local sce="$REPO/livearea/sce_sys" args=()
  if [ -f "$sce/icon0.png" ]; then
    args+=(-a "$sce/icon0.png=sce_sys/icon0.png")
    for f in "$sce"/livearea/contents/*; do args+=(-a "$f=sce_sys/livearea/contents/$(basename "$f")"); done
  else
    echo "No LiveArea pictures in livearea/sce_sys: using a plain icon."
    # 128x128 8-bit palette PNG (the Vita refuses 24-bit icons).
    "$HOST_PY" -I - "$VPK_DIR/icon0.png" <<'PY'
import struct, sys, zlib
def chunk(t, d): return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
raw = b"".join(b"\0" + bytes(128) for _ in range(128))
png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 128, 128, 8, 3, 0, 0, 0))
       + chunk(b"PLTE", bytes((26, 26, 26))) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))
open(sys.argv[1], "wb").write(png)
PY
    args+=(-a "$VPK_DIR/icon0.png=sce_sys/icon0.png")
  fi
  rm -f "$OUT/TinyBunny.vpk"
  ( cd "$VPK_DIR" && vita-pack-vpk -s param.sfo -b eboot.bin "${args[@]}" \
      -a renpy.py=renpy.py -a renpy=renpy -a lib/python311.zip=lib/python311.zip -a module=module \
      "$OUT/TinyBunny.vpk" )
  ls -la "$OUT/TinyBunny.vpk"
}

for s in "${STEPS[@]}"; do
  case "$s" in
    generate|eboot|zip|vpk) "do_$s" ;;
    *) die "unknown step: $s" ;;
  esac
done
