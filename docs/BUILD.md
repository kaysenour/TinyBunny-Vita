# Building the VPK

The engine is built on Linux or WSL (Ubuntu 24.04 was used) with VitaSDK. The game data is not built here: that's the job of the [converter](../converter), which runs on the player's PC.

> `scripts/setup.sh` and `scripts/build.sh` collect the steps of the working build into two scripts. A build from a clean machine with them has not been done yet; if a step fails, please open an issue.

## What you need

- **VitaSDK** with GCC 15 (`$VITASDK`, default `/usr/local/vitasdk`), including the SDL2_mixer, SDL2_ttf, SDL2_image, FFmpeg, assimp, freetype, harfbuzz, fribidi and the other libraries listed in [`engine/vpkbuild/CMakeLists.txt`](../engine/vpkbuild/CMakeLists.txt).
- `git`, `curl`, `unzip`, `zip`, `cmake`, `make`.
- **Python 3.11 for the Vita** (see below).

Everything else is downloaded by `scripts/setup.sh` into `~/tbvita-work` (set `TBV_WORK` to use another folder):

| Component | Version |
|---|---|
| Ren'Py | tag `8.4.0.25071206`, plus the files from `engine/renpy` |
| pygame_sdl2 | tag `renpy-8.4.0.25071206` (only a Cython directive is added) |
| SDL2 | `release-2.32.8`, built with `VIDEO_VITA_PVR=ON` |
| PVR_PSP2 | `v3.9`: GLES2 driver modules, stubs and headers |
| Cython | 3.0.12, run by a standalone host Python 3.11 |
| ecdsa, six | latest, pure Python |

## Python for the Vita

The engine links a static CPython 3.11 built for the Vita. The build expects:

| What | Where |
|---|---|
| Headers | `$VITASDK/arm-vita-eabi/include/python3.11/` |
| Static library | `libpython3.11.a`, path in `PYTHON_LIB` (default `~/tbvita-work/python-vita/libpython3.11.a`) |
| Standard library | `$VITASDK/arm-vita-eabi/lib/python311.zip` (or `PYTHON_STDLIB_ZIP`), including `vitapath` |
| `subprocess.py` | `$VITASDK/arm-vita-eabi/lib/python3.11/subprocess.py` with `"vita"` added to the platforms where `_can_fork_exec` is false |

`_decimal` is not built; [`engine/vpkbuild/shim/decimal_stub.c`](../engine/vpkbuild/shim/decimal_stub.c) replaces it, and Python falls back to `_pydecimal`.

*The recipe for this Python build is not in the repository yet.*

## Build

```bash
bash scripts/setup.sh            # once; safe to run again
bash scripts/build.sh            # generate + eboot + zip + vpk  ->  out/TinyBunny.vpk
```

Single steps, for example after changing a file:

| You changed | Run |
|---|---|
| a `.py` file in `engine/renpy` or `engine/python` | `bash scripts/setup.sh`, then `bash scripts/build.sh zip vpk` |
| a `.pyx` file, or a C file in `engine/renpy/src` | `bash scripts/setup.sh`, then `bash scripts/build.sh generate eboot vpk` |
| `main.c` or `CMakeLists.txt` | `bash scripts/build.sh eboot vpk` |

`setup.sh` copies `engine/renpy` over the Ren'Py checkout each time it runs. CMake doesn't know about `.pyx` files, so after changing one, always run `generate`.

### Optional parts of the VPK

- **LiveArea pictures**: put `icon0.png` (128x128, 8-bit palette) and `livearea/contents/{ql-bg0.png, ql-frame1.png}` into `livearea/sce_sys`. See [livearea/README.md](../livearea/README.md).
- **Precompiled `renpy/common`**: set `COMMON_RPYC_DIR` to a folder with the `.rpyc` / `.rpymc` files of `renpy/common` (for example taken from a release VPK). Without them, the Vita compiles these files on the first start, which takes longer.

## Changing Ren'Py

1. Edit the file in `~/tbvita-work/renpy`, or add it to `engine/renpy` with the same path as in Ren'Py.
2. Copy the changed file to `engine/renpy`.
3. Update the diff:

   ```bash
   bash scripts/make-diff.sh
   ```

## Installing a test build

Copy `out/TinyBunny.vpk` to the Vita and install it with VitaShell. For quicker tests, only the changed files can be replaced in `ux0:app/TINYBUNNY`: `eboot.bin`, `renpy.py`, `lib/python311.zip`.
