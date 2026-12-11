# Tiny Bunny for PS Vita: Data Converter

This creates the game data for the PS Vita port of **Tiny Bunny** from your own copy of the PC game.

**This tool contains no files from the game.** You need a legally purchased copy of the PC version. Please don't share the archive this creates: it contains the game, and belongs to its authors.

## What you need

- The PC version of Tiny Bunny. Tested with version **5.1.5**.
- Windows 10 or 11 (64-bit).
- [Python 3.9 or newer](https://www.python.org/downloads/). Select **"Add python.exe to PATH"** when installing it.
- 6 GB of free space on the computer, and 3.5 GB on the memory card of the Vita.
- A PS Vita that can run homebrew, and `TinyBunny.vpk` (the engine, which is a separate download).

## How to use it

1. Run **Convert.bat**. The first time, it downloads the libraries it needs.
2. Select the folder that contains `TinyBunny.exe`, and where to save the archive.
3. Click **Convert**, and wait. It takes about 10 to 30 minutes, depending on the computer.
4. Extract the archive **on your computer**, and copy the `tb` folder to the root of the memory card, so there is a `ux0:tb` folder. Use VitaShell's USB mode for this, as FTP is slow.
5. Install `TinyBunny.vpk` with VitaShell.

The first start of the game takes longer than the next ones.

### Updating an existing installation

Your saves are in `ux0:tb/saves`. Keep that folder, delete everything else in `ux0:tb`, and copy the new files.

## Command line

```
Convert.bat "C:\Games\Tiny Bunny" "D:\TinyBunny-Vita-Data.zip"
Convert.bat "C:\Games\Tiny Bunny" D:\Output --folder
```

`--folder` creates a `tb` folder instead of an archive. `--debug` shows more about errors. On Linux and macOS, install `requirements.txt` with pip and run `converter.py` the same way. There, the scripts may have to be compiled by the Vita when the game is first started. That is slow, and has not been tested.

## What it does

| Files | Changes |
| --- | --- |
| Images | Half the size (1920x1080 to 960x540), transparent borders removed, gray images stored with 1 or 2 bytes per pixel instead of 4, compressed with LZ4 into a few `pack` files. The Vita loads these several times faster than PNG. |
| Scripts | The positions and sizes of the user interface are halved. Sprites are created when they are first shown, as all of them don't fit into the memory of the Vita. |
| Sounds | Files larger than 500 KB are compressed to 128 kbit/s. The others are copied. |
| Videos | Converted to 960x540 H.264. |
| Fonts | Fonts the game doesn't use are left out. |

Your copy of the game is only read, and never changed.

## Problems

- **"This doesn't look like the game"**: select the folder that contains both `TinyBunny.exe` and the `game` folder.
- **"This version of the game isn't supported"**: the scripts are different from those of version 5.1.5.
- **Images are missing on the Vita**: check that `ux0:tb/pack` contains all files, and that they have the same size as in the archive.

## Credits

- [unrpyc](https://github.com/CensoredUsername/unrpyc), the script decompiler, is included. See `unrpyc/LICENSE` (MIT).
- [Pillow](https://python-pillow.org), [NumPy](https://numpy.org), [LZ4](https://github.com/python-lz4/python-lz4) and [FFmpeg](https://ffmpeg.org) (through [imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg)) are downloaded when the tool is first run.

This is an unofficial fan project. It isn't made or supported by the authors of Tiny Bunny.
