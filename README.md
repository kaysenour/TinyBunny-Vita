# Tiny Bunny for PS Vita

An unofficial port of the visual novel **[Tiny Bunny](https://store.steampowered.com/app/1421250/Tiny_Bunny/)** (Ren'Py 8.4) to the PlayStation Vita.

[Русская версия](README.ru.md)

> **No game files are included or distributed here.** You need your own copy of the PC game (tested with version 5.1.5). The converter in this repository builds the Vita data from it on your computer.

## Status

The whole game is playable from start to finish on a real console.

| | |
|---|---|
| Resolution | 960x544, native |
| Start-up | about 50–60 s (first start is longer) |
| Main menu | 40–45 fps |
| In game | aims for 60 fps; short drops while new scenes load |
| Controls | buttons and touch screen |
| Languages | those of the PC version (Japanese not fully tested yet) |

## How to play

You need:

- a PS Vita that can run homebrew (HENkaku / Ensō) with VitaShell (PS TV hasn't been tested);
- about **3.5 GB** free on `ux0:`;
- your copy of the PC version of Tiny Bunny (tested with **5.1.5**);
- a Windows PC with Python 3.9 or newer.

Then:

1. Download `TinyBunny.vpk` and `TinyBunny-Vita-Converter.zip` from [Releases](../../releases).
2. Unpack the converter, run `Convert.bat`, select the game folder and click **Convert** (10–30 minutes).
3. Unpack the archive it makes **on the PC**, and copy the `tb` folder to the root of the memory card, so `ux0:tb` exists (VitaShell USB mode).
4. Install `TinyBunny.vpk` with VitaShell and start the game.

More detail and problems: [converter/README.md](converter/README.md).
Saves are in `ux0:tb/saves`. To update, keep that folder and replace the rest.

## What's in this repository

| Folder | Contents |
|---|---|
| [`engine/renpy`](engine/renpy) | The Ren'Py files changed for the Vita. Each file replaces the same file of Ren'Py `8.4.0.25071206`. |
| [`engine/vpkbuild`](engine/vpkbuild) | `main.c` (start-up, memory, LZ4 pack reader, clocks) and the CMake recipe for `eboot.bin`. |
| [`engine/python`](engine/python) | Extra Python modules that go into `python311.zip` (`tbsprite` lazy sprites, `tbprof` profiler). |
| [`patches`](patches) | The same Ren'Py changes as one unified diff, to read or `git apply`. |
| [`converter`](converter) | The PC tool that turns the game into Vita data. |
| [`scripts`](scripts) | `setup.sh` and `build.sh`: build the VPK on Linux / WSL. |
| [`livearea`](livearea) | LiveArea layout. The pictures are not included. |
| [`docs`](docs) | [Building](docs/BUILD.md), [how the port works](docs/TECHNICAL.md), [changelog](CHANGELOG.md). |

## Building

See [docs/BUILD.md](docs/BUILD.md). In short, on Linux or WSL with VitaSDK:

```bash
bash scripts/setup.sh    # download and prepare Ren'Py, pygame_sdl2, SDL2 (PVR), PVR_PSP2, Cython
bash scripts/build.sh    # -> out/TinyBunny.vpk
```

## Debugging

Please attach these files to bug reports:

- `ux0:app/TINYBUNNY/TBdebug.txt`: start-up trace and Python errors;
- `ux0:tb/log.txt`: the Ren'Py log. Create an empty file `ux0:tb/debug.txt` to add timings and the profiler to it;
- `ux0:data/*.psp2dmp`: crash dumps, if the game closed by itself.

## Credits

- **Tiny Bunny** by Saikono. All game content belongs to its authors. This project isn't made or supported by them.
- [Ren'Py](https://www.renpy.org) and [pygame_sdl2](https://github.com/renpy/pygame_sdl2) by Tom Rothamel and contributors.
- [SonicMastr/renpy-vita](https://github.com/SonicMastr/renpy-vita): the original approach to running Ren'Py on the Vita.
- [PVR_PSP2](https://github.com/GrapheneCt/PVR_PSP2) by GrapheneCt: the OpenGL ES 2 driver.
- [VitaSDK](https://vitasdk.org), [SDL2](https://libsdl.org), [unrpyc](https://github.com/CensoredUsername/unrpyc).

Third-party licenses: [THIRD_PARTY.md](THIRD_PARTY.md). The port's own code is under the [MIT license](LICENSE).
