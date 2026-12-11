# How the port works

Tiny Bunny is a Ren'Py 8.4 game made for 1920x1080 PCs with several GB of RAM. The Vita has 960x544, a 444 MHz ARM CPU, a PowerVR SGX543MP4+ GPU and about 365 MB of memory for an application. This page describes what had to change, and why.

## Overview

```
ux0:app/TINYBUNNY/            from the VPK (this repository)
  eboot.bin                   Ren'Py + pygame_sdl2 + CPython 3.11 + SDL2, linked statically
  renpy.py                    start script
  lib/python311.zip           Python standard library, Ren'Py and helpers as .pyc
  renpy/common/               Ren'Py's own scripts
  module/*.suprx              PVR_PSP2 GLES2 driver

ux0:tb/                       from the converter (the player's copy of the game)
  pack/pack00.bin ...         all images, LZ4-compressed
  pack/index.bin              image index
  scripts/, audio/, video/, font/, tl/ ...
  cache/                      created by the game: bytecode, shaders, file index
  saves/
```

Rendering uses Ren'Py's `gl2` renderer on OpenGL ES 2 through [PVR_PSP2](https://github.com/GrapheneCt/PVR_PSP2) and SDL2's PVR video backend.

## Start-up (`engine/vpkbuild/source/main.c`)

- Registers about 70 built-in C modules with `PyImport_ExtendInittab` **before** `Py_InitializeEx`.
- Python home is the application folder; `lib/python311.zip` is on the path.
- newlib heap: **200 MB**. The rest stays free for the GPU driver, which allocates from the same user memory. With 240 MB the game crashed (C2-12828-1) when opening the save screen.
- `ATTRIBUTE2=12` in `param.sfo` for the extended memory mode.
- Clocks: CPU 444, bus 222, GPU 222, GPU crossbar 166 MHz.
- Touch: `SDL_HINT_VITA_TOUCH_MOUSE_DEVICE = "0"`, so the front touch screen acts as the mouse.
- Linker wraps:
  - `malloc` family: a failed allocation is written to `ux0:tb/oom.txt` with the heap state;
  - `pthread_condattr_setclock`, as newlib on the Vita doesn't support the clock Ren'Py asks for;
  - `av_ts_make_time_string2` (FFmpeg), which was missing;
  - `SDL_CreateThread`: decoder threads get priority `0xa1`. The Vita kernel doesn't share time between threads of the same priority, so without this the audio and video decoders could stall the game.
- `tbmem` module, written in C:
  - `pack_read(path, offset, size, raw_size)` reads one image from a pack file with `sceIoPread` and decompresses it with a built-in LZ4 decoder;
  - `png_rows(...)` turns packed pixels back into PNG rows, for the rare cases where Ren'Py needs a real image file (`im.Crop` and similar).
- Every start writes a trace to `ux0:app/TINYBUNNY/TBdebug.txt`.

## Images

The PC game has about 10 000 PNG/JPG images at 1920x1080. Decoding PNGs was the biggest cause of slow loading and stutters.

The converter stores every image like this:

1. Scaled to half size.
2. Premultiplied alpha.
3. Transparent borders cropped (8 px kept); the offset is stored, so positions don't change.
4. Pixel format chosen per image: `L` (1 byte per pixel) for gray images, `LA` (2 bytes) for gray with transparency, otherwise `RGBA`. "Gray" allows a difference of 6 between channels.
5. Compressed with LZ4 HC (level 10) and appended to `pack/packNN.bin` (up to 700 MB each).

`pack/index.bin` is a `marshal` (version 2) dump of
`(1, {name: (pack, offset, size, W, H, x, y, w, h, bpp, raw_size)})`.

On the Vita (`renpy/display/im.py`, `renpy/gl2/gl2texture.pyx`) a packed image goes straight from `pack_read` to `glTexImage2D` as `GL_LUMINANCE`, `GL_LUMINANCE_ALPHA` or `GL_RGBA`, without PNG decoding. Images wider than the largest texture are split into tiles. In tests, loading went from 1248 to 159 ms, 482 to 158 ms and 101 to 4 ms for typical images.

Images are decoded on 2 worker threads, and predicted images are loaded a little every frame.

The image cache is limited to 80 MB, counted in real bytes (`L` images count a quarter of `RGBA`). If less than 24 MB of user memory is free, the cache is emptied early.

## Scripts and loading time

Start-up went from about 4 minutes to about 50 seconds:

| Change | Where |
|---|---|
| Python bytecode of each script cached in `cache/bc/*.bin` | `script.py`, `python.py` |
| ATL and screens analysed when first used, not at start | `atl.py`, `display/screen.py`, `sl2/slast.py` |
| Garbage collector frozen after init | `main.py` |
| No `pyanalysis` cache; `.rpyc` used when newer than `.rpy` | `script.py` |
| File list of `ux0:tb` cached in `cache/fileindex.rpyi`; `vita_path` index instead of directory listings | `loader.py` |
| Shaders that were used are remembered in `cache/shaders.txt` and compiled at start | `gl2/gl2shadercache.py` |

The converter also changes the scripts:

- positions and sizes in the interface are halved;
- character sprites are created when first shown (`engine/python/tbsprite.py`), not all at start. All of them don't fit into memory.

## Snow

The menu showed 400 `SnowBlossom` particles as separate displayables: 10 fps. `VitaSnow` (`display/particle.py`, `gl2/gl2mesh2.pyx`) draws them as one mesh in Cython: 40–45 fps.

## Audio and video

- Music and sounds over 500 KB are re-encoded to Vorbis 128 kbit/s by the converter.
- Videos are re-encoded from VP8 1080p to H.264 960x540. The `.webm` names are kept, because the scripts refer to them; FFmpeg recognises the format by content.
- `renpysound_core.c`: the channel list grows under the audio lock, which fixed a crash.

## Other fixes

- `libhydrogen` (used for save signatures) read `/dev/urandom`, which the Vita doesn't have, and aborted. On the Vita it is now seeded from the clock (`src/libhydrogen/impl/random`). This is weak randomness, but it's only used for save signatures, not for anything secret.
- `renpy.py` sets `RENPY_RENDERER=gles2` and `RENPY_LESS_MEMORY=1` on the Vita, and uses `ux0:tb` as the game folder.
- The window size check no longer subtracts space for window decorations (`gl2/gl2draw.pyx`).

## Not used

Sony's own shader compiler and the GXM API are not used: the renderer is OpenGL ES 2 through PVR_PSP2, and this project doesn't use any files from Sony's official SDK. Shader compilation at start takes under half a second (8 shaders).
