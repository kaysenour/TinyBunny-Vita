"""
Converts images to the packed format the Vita engine reads: half the size, the
alpha premultiplied, transparent edges removed, 1 or 2 bytes per pixel if the
image is gray, and compressed with LZ4.
"""

import io

import lz4.block
import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None

# Images that differ less than this from gray are stored as gray.
GRAY_TOLERANCE = 6

# The transparent border that's kept around an image.
BORDER = 8


def convert(data):
    """
    Returns ((width, height, x, y, w, h, bytes per pixel, raw size), compressed data).
    """

    im = Image.open(io.BytesIO(data))
    w, h = im.size
    W, H = max(1, w // 2), max(1, h // 2)

    if im.mode in ("RGBA", "LA", "PA") or "transparency" in im.info:
        a = np.asarray(im.convert("RGBA").convert("RGBa").resize((W, H), Image.LANCZOS))
        alpha = a[:, :, 3:]
        a = np.concatenate([np.minimum(a[:, :, :3], alpha), alpha], 2)
    else:
        if im.mode not in ("L", "RGB"):
            im = im.convert("RGB")
        a = np.asarray(im.resize((W, H), Image.LANCZOS))
        if a.ndim == 2:
            a = np.stack([a] * 3, 2)
        a = np.concatenate([a, np.full((H, W, 1), 255, np.uint8)], 2)

    alpha = a[:, :, 3]
    opaque = bool((alpha == 255).all())
    x0, y0, x1, y1 = 0, 0, W, H

    if not opaque:
        ys = np.flatnonzero(alpha.any(1))
        xs = np.flatnonzero(alpha.any(0))

        if len(ys) == 0:
            x0, y0, x1, y1 = 0, 0, 1, 1
        else:
            x0 = max(0, int(xs[0]) - BORDER)
            x1 = min(W, int(xs[-1]) + BORDER + 1)
            y0 = max(0, int(ys[0]) - BORDER)
            y1 = min(H, int(ys[-1]) + BORDER + 1)

        a = a[y0:y1, x0:x1]
        alpha = a[:, :, 3]

    c = a[:, :, :3].astype(np.int16)
    difference = int((c.max(2) - c.min(2)).max())

    if difference <= GRAY_TOLERANCE:
        if difference:
            gray = ((c[:, :, 0] * 77 + c[:, :, 1] * 150 + c[:, :, 2] * 29 + 128) >> 8).astype(np.uint8)
        else:
            gray = a[:, :, 0]

        if opaque:
            bpp, pixels = 1, gray
        else:
            bpp, pixels = 2, np.stack([np.minimum(gray, alpha), alpha], 2)
    else:
        bpp, pixels = 4, a

    raw = np.ascontiguousarray(pixels).tobytes()
    packed = lz4.block.compress(raw, mode="high_compression", compression=10, store_size=False)

    return (W, H, x0, y0, x1 - x0, y1 - y0, bpp, len(raw)), packed


# --- in the worker processes

source = None


def start_worker(s):
    global source
    source = s


def worker(name):
    try:
        info, packed = convert(source.read(name))
        return name, info, packed, None
    except Exception as e:
        return name, None, None, "%s: %s" % (type(e).__name__, e)
