# LiveArea

`sce_sys/livearea/contents/template.xml` is the LiveArea layout: style `ad0`, a background and one frame; tapping the frame starts the game.

The pictures are not in the repository, because the ones used in the releases are made from the game's art. To build a VPK with them, put these files here (ignored by git):

| File | Size | Format |
|---|---|---|
| `sce_sys/icon0.png` | 128x128 | PNG, 8-bit palette (24-bit icons fail to install with 0x8010113D) |
| `sce_sys/livearea/contents/ql-bg0.png` | 840x500 | PNG, 8-bit palette |
| `sce_sys/livearea/contents/ql-frame1.png` | 426x210 | PNG, 8-bit palette |

Without them, `scripts/build.sh` makes a VPK with a plain dark icon.
