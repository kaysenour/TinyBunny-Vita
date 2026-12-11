# Third-party software

| Project | Used for | License |
|---|---|---|
| [Ren'Py](https://www.renpy.org) 8.4 | the engine; files in `engine/renpy` are modified copies | MIT, with LGPL parts ([details](https://www.renpy.org/doc/html/license.html)) |
| [pygame_sdl2](https://github.com/renpy/pygame_sdl2) | SDL2 bindings | zlib, with LGPL 2.1 parts |
| [CPython](https://www.python.org) 3.11 | Python | PSF License |
| [SDL2](https://libsdl.org) 2.32.8 | window, input, threads | zlib |
| [PVR_PSP2](https://github.com/GrapheneCt/PVR_PSP2) | OpenGL ES 2 driver modules (`module/*.suprx` in the VPK) | see the project |
| [libhydrogen](https://github.com/jedisct1/libhydrogen) | part of Ren'Py; one file changed for the Vita | ISC |
| [FFmpeg](https://ffmpeg.org), [FriBidi](https://github.com/fribidi/fribidi) | media, bidirectional text (from VitaSDK) | LGPL 2.1+ |
| Other VitaSDK libraries (freetype, harfbuzz, libpng, libjpeg, libwebp, zlib, Vorbis, Opus, assimp, …) | linked into `eboot.bin` | their own permissive licenses |
| [ecdsa](https://github.com/tlsfuzzer/python-ecdsa), [six](https://github.com/benjaminp/six) | Ren'Py dependencies, in `python311.zip` | MIT |
| [unrpyc](https://github.com/CensoredUsername/unrpyc) | in `converter/unrpyc`: decompiles the game scripts | MIT (`converter/unrpyc/LICENSE`) |
| [Pillow](https://python-pillow.org), [NumPy](https://numpy.org), [python-lz4](https://github.com/python-lz4/python-lz4), [imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg) | downloaded by the converter | HPND, BSD, BSD, BSD (FFmpeg binary: GPL/LGPL) |

`eboot.bin` links LGPL code statically. The complete source of the port and the scripts to rebuild it are in this repository, so it can be rebuilt with changed libraries.

## Not included

- **Tiny Bunny** (scripts, images, sounds, music, videos, fonts, LiveArea art) belongs to Saikono and its publishers. None of it is in this repository or in the releases of the engine; the converter reads it from the player's own copy.
- No files from Sony's official PlayStation Vita SDK are used.
