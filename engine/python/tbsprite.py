# tbsprite: Tiny Bunny sprites are created when first shown, not at start.
#
# A plain Python module, placed at the root of python311.zip (tbsprite.pyc).
# Deliberately NOT inside a .rpy: there object/dict/list are replaced by revertable
# versions, which are heavier and take part in rollback and saves.
#
# renpy.display.image.images holds a light LazySprite instead of a ready Composite.
# The engine gets the image with images.get(name) and calls target._duplicate(args);
# that is when the real sprite is created.

import random
import time
from collections import OrderedDict
from sys import intern

import renpy

# How many recently created sprites to keep. A sprite dropped from the cache while
# still on screen is fine: ImageReference.target still refers to it.
LIMIT = 300

# Randomness for blinking. Not renpy.random: it records every number in the rollback
# log, and the sprite is now created during the game.
rng = random.random

_build_base = None
_build_dark = None
_cache = OrderedDict()

registered = 0
created = 0
evicted = 0


class LazySprite(object):
    __slots__ = ("args", "dark")

    def __init__(self, args, dark):
        self.args = args    # generate_char arguments, shared by the base and the dark versions
        self.dark = dark    # None, or the darkening displayable from dark_list

    def _duplicate(self, args):
        return resolve(self)._duplicate(args)


def setup(build_base, build_dark):
    global _build_base, _build_dark
    _build_base = build_base
    _build_dark = build_dark


def _get(key, build):
    global created, evicted

    rv = _cache.get(key)
    if rv is not None:
        _cache.move_to_end(key)
        return rv

    rv = build()
    created += 1
    _cache[key] = rv

    while len(_cache) > LIMIT:
        _cache.popitem(last=False)
        evicted += 1

    return rv


def resolve(lazy):
    args = lazy.args
    base_key = (args, None)

    if lazy.dark is None:
        return _get(base_key, lambda: _build_base(args))

    def build():
        # The dark version is built on the same base sprite, as in the original.
        base = _get(base_key, lambda: _build_base(args))
        return _build_dark(args, base, lazy.dark)

    return _get((args, id(lazy.dark)), build)


def _register(name, lazy):
    global registered
    renpy.display.image.register_image(name, lazy)
    registered += 1


def register(name, args, dark_list=None):
    """name: the image name as a string; args: tuple of generate_char arguments."""
    base = tuple(intern(i) for i in name.split())
    args = tuple(args)

    _register(base, LazySprite(args, None))

    if dark_list:
        for value, disp in dark_list:
            _register(base + ("dark", intern(value)), LazySprite(args, disp))


# --- memory measurement during the game ----------------------------------

_last_tick = 0.0


def stats():
    s = "sprites: registered=%d cached=%d created=%d evicted=%d" % (
        registered, len(_cache), created, evicted)
    try:
        import tbmem
        arena, used, user, cdram, _phy = tbmem.info()
        s += " | heap=%.1f/%.1fMB user=%.1fMB cdram=%.1fMB" % (
            used / 1048576.0, arena / 1048576.0, user / 1048576.0, cdram / 1048576.0)
    except Exception:
        pass
    try:
        s += " | imgcache=%.1fMB" % (renpy.display.im.cache.get_total_size() * 4 / 1048576.0)
    except Exception:
        pass
    return s


def tick():
    """At most every 10 seconds, writes memory use and the current script line to log.txt."""
    global _last_tick
    now = time.time()
    if now - _last_tick < 10.0:
        return
    _last_tick = now
    try:
        fn, line = renpy.exports.get_filename_line()
        renpy.display.log.write("TICK %s:%s | %s", fn, line, stats())
    except Exception:
        pass
