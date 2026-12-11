# Changelog

## 1.0 (December 2026)

First public version.

- Ren'Py 8.4 on the Vita: static CPython 3.11, OpenGL ES 2 through PVR_PSP2, native 960x544.
- Images in LZ4 packs, uploaded to the GPU without PNG decoding; gray images use 1–2 bytes per pixel.
- Start-up from about 4 minutes down to 50–60 s: bytecode cache, lazy ATL and screen analysis, file index, frozen GC.
- Snow drawn as one mesh: main menu from 10 to 40–45 fps.
- Image decoding on worker threads; memory guard and an 80 MB image cache, which fixed the crash on the save screen.
- Touch screen works as the mouse.
- Data converter for Windows: builds `ux0:tb` from the PC game (images, scripts, sound, video, fonts).
