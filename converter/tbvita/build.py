"""Puts everything together into a .zip file or a folder."""

import concurrent.futures
import marshal
import multiprocessing
import os
import pickle
import re
import shutil
import tempfile
import threading
import time
import unicodedata
import zipfile

from . import images, media, scripts
from .source import Source, find_game

HERE = os.path.dirname(os.path.abspath(__file__))

# The game data is in ux0:tb on the Vita, and the engine in ux0:app/TINYBUNNY.
ROOT = "tb"
VITA_ROOT = "ux0:tb"
VITA_COMMON = "ux0:app/TINYBUNNY/renpy/common"

PACK_SIZE = 700 * 1000 * 1000

TESTED_VERSION = "5.1.5"
NEEDED_SPACE = 6 * 1000 * 1000 * 1000

IMAGES = (".png", ".jpg", ".jpeg")

# Images that are used by something other than the image cache.
KEEP_IMAGES = ("presplash.png",)
DROP = ("gui/window_icon.png",)


class Cancelled(Exception):
    pass


class ZipOutput(object):
    def __init__(self, path):
        self.path = path
        self.temp = path + ".part"
        # The files are already compressed.
        self.zip = zipfile.ZipFile(self.temp, "w", zipfile.ZIP_STORED, allowZip64=True)
        self.date = time.localtime()[:6]

    def info(self, name):
        info = zipfile.ZipInfo(ROOT + "/" + name, self.date)
        info.external_attr = 0o644 << 16
        return info

    def write(self, name, data):
        self.zip.writestr(self.info(name), data)

    def move(self, name, path):
        info = self.info(name)
        info.file_size = os.path.getsize(path)
        with open(path, "rb") as f, self.zip.open(info, "w") as g:
            shutil.copyfileobj(f, g, 4 * 1024 * 1024)
        os.unlink(path)

    def close(self):
        self.zip.close()
        os.replace(self.temp, self.path)

    def abort(self):
        try:
            self.zip.close()
            os.unlink(self.temp)
        except Exception:
            pass


class FolderOutput(object):
    def __init__(self, path):
        self.path = os.path.join(path, ROOT)
        if os.path.exists(self.path) and os.listdir(self.path):
            raise ValueError("%s already exists and isn't empty." % self.path)

    def target(self, name):
        rv = os.path.join(self.path, *name.split("/"))
        os.makedirs(os.path.dirname(rv), exist_ok=True)
        return rv

    def write(self, name, data):
        with open(self.target(name), "wb") as f:
            f.write(data)

    def move(self, name, path):
        shutil.move(path, self.target(name))

    def close(self):
        pass

    def abort(self):
        pass


def file_index(names):
    """
    The list of all files. Without it, the Vita would spend minutes looking for
    the files when the game is first started.
    """

    with open(os.path.join(HERE, "engine_files.txt"), encoding="utf-8") as f:
        common = [i.strip() for i in f if i.strip()]

    common_files = [(VITA_COMMON, i) for i in common]
    game_files = [(VITA_ROOT, i) for i in names]

    loadable = {}
    lower = {}

    for _dn, fn in common_files + game_files:
        key = unicodedata.normalize("NFC", fn.lower())
        loadable[key] = True
        lower[key] = fn

    return pickle.dumps({
        "version": 1,
        "arc_files": [],
        "common_files": common_files,
        "game_files": game_files,
        "loadable_cache": loadable,
        "lower_map": lower,
    }, 4)


class Builder(object):
    """
    `log` is called with a line of text, and `progress` with a fraction from 0
    to 1 and a description. Set `cancel` to stop.
    """

    def __init__(self, game, output, folder=False, log=print, progress=lambda f, s: None, limit=None):
        self.base, self.gamedir = find_game(game)
        self.output = os.path.abspath(output)
        self.folder = folder
        self.log = log
        self.progress = progress
        self.cancel = threading.Event()
        self.limit = limit
        self.names = []
        self.workers = max(1, min(multiprocessing.cpu_count(), 61))

    def check(self):
        if self.cancel.is_set():
            raise Cancelled()

    def add(self, name, data):
        self.names.append(name)
        self.out.write(name, data)

    def add_file(self, name, path):
        self.names.append(name)
        self.out.move(name, path)

    def run(self):
        outdir = self.output if self.folder else os.path.dirname(self.output)
        os.makedirs(outdir, exist_ok=True)

        free = shutil.disk_usage(outdir).free
        if free < NEEDED_SPACE and not self.limit:
            raise ValueError(
                "Not enough free space in %s: %.1f GB is needed, %.1f GB is free."
                % (outdir, NEEDED_SPACE / 1e9, free / 1e9)
            )

        start = time.time()
        self.log("Game: " + self.gamedir)
        self.progress(0, "Reading the game files")
        self.source = Source(self.gamedir)
        self.log("%d files found." % len(self.source.names))

        self.work = tempfile.mkdtemp(prefix="tbvita-", dir=outdir)
        self.out = None

        try:
            # The scripts come first, as that's what fails if this is a different game.
            self.do_scripts()
            self.out = FolderOutput(self.output) if self.folder else ZipOutput(self.output)
            self.add_scripts()
            self.do_media()
            self.do_images()
            self.do_rest()

            # The engine checks that the first and the last file in the index exist.
            # That can't be images, as those are only in the packs.
            real = set(self.source.names) & {i for i in self.names if not i.lower().endswith(IMAGES)}
            first, last = min(real), max(real)
            order = [first] + sorted(i for i in self.names if i not in (first, last)) + [last]

            self.out.write("cache/fileindex.rpyi", file_index(order))
            self.progress(0.99, "Finishing")
            self.out.close()
            self.out = None
        finally:
            if self.out is not None:
                self.out.abort()
            shutil.rmtree(self.work, ignore_errors=True)

        self.progress(1, "Done")
        self.log("Done in %d minutes: %s" % ((time.time() - start + 59) // 60, self.output))

        if self.script_problem:
            self.log("")
            self.log("NOTE: the scripts could not be compiled on this computer, so the Vita will do it when the")
            self.log("game is first started. That can take several minutes. The reason was:")
            self.log(self.script_problem)

    # --- scripts

    def do_scripts(self):
        self.progress(0.01, "Converting the scripts")
        self.changed, self.script_text = scripts.prepare(self.source, self.work, self.log)
        self.check()

        m = re.search(r'^\s*define config\.version = "([^"]*)"', self.script_text, re.M)
        version = m.group(1) if m else "unknown"
        self.log("Version of the game: " + version)

        if version != TESTED_VERSION:
            self.log("WARNING: this tool was only tested with version %s." % TESTED_VERSION)

        self.progress(0.03, "Compiling the scripts")
        self.script_problem = scripts.compile_scripts(self.base, self.work, self.changed, self.log)
        self.check()

    def add_scripts(self):
        game = os.path.join(self.work, "game")
        changed = set(self.changed)

        for name in self.source.names:
            if not name.endswith((".rpyc", ".rpymc")):
                continue

            if name[:-1] in changed and self.script_problem:
                name = name[:-1]

            with open(os.path.join(game, name), "rb") as f:
                self.add(name, f.read())

    # --- sound and video

    def do_media(self):
        todo = []

        for name in self.source.names:
            ext = os.path.splitext(name)[1].lower()
            if ext == ".ogg" and self.source.size(name) > media.LARGE_SOUND:
                todo.append((name, media.sound))
            elif ext == ".webm":
                todo.append((name, media.video))

        if self.limit:
            todo = todo[: self.limit] + [i for i in todo if i[1] is media.video][:2]

        self.converted = {i[0] for i in todo}
        self.log("Converting %d large sounds and videos..." % len(todo))

        def convert(i):
            name, function = todo[i]
            self.check()
            src = os.path.join(self.work, "in%d" % i)
            dst = os.path.join(self.work, "out%d" % i)
            with lock:
                data = self.source.read(name)
            with open(src, "wb") as f:
                f.write(data)
            function(src, dst)
            os.unlink(src)
            return name, dst

        lock = threading.Lock()

        with concurrent.futures.ThreadPoolExecutor(self.workers) as pool:
            futures = [pool.submit(convert, i) for i in range(len(todo))]
            try:
                for n, i in enumerate(concurrent.futures.as_completed(futures)):
                    self.add_file(*i.result())
                    self.progress(0.05 + 0.2 * (n + 1) / len(todo), "Sounds and videos: %d of %d" % (n + 1, len(todo)))
                    self.check()
            except BaseException:
                for i in futures:
                    i.cancel()
                raise

    # --- images

    def do_images(self):
        todo = [
            i for i in self.source.names
            if i.lower().endswith(IMAGES) and i not in KEEP_IMAGES and i not in DROP and i.isascii()
        ]

        skipped = [i for i in self.source.names if i.lower().endswith(IMAGES) and not i.isascii()]
        if skipped:
            self.log("%d images with non-English names aren't used by the game, and are left out." % len(skipped))

        if self.limit:
            todo = todo[:: max(1, len(todo) // self.limit)]

        self.log("Converting %d images with %d processes..." % (len(todo), self.workers))

        index = {}
        seen = {}
        packs = []
        f = None

        def finish():
            if f is not None:
                f.close()
                self.out.move("pack/pack%02d.bin" % (len(packs) - 1), packs[-1])

        context = multiprocessing.get_context("spawn")
        pool = context.Pool(self.workers, images.start_worker, (self.source,))

        try:
            for n, (name, info, packed, error) in enumerate(pool.imap(images.worker, todo, 4)):
                self.check()

                if error is not None:
                    raise RuntimeError("Can't convert %s: %s" % (name, error))

                where = seen.get((info, packed_hash(packed)))

                if where is None:
                    if f is None or f.tell() + len(packed) > PACK_SIZE:
                        finish()
                        packs.append(os.path.join(self.work, "pack%02d.bin" % len(packs)))
                        f = open(packs[-1], "wb")

                    where = (len(packs) - 1, f.tell(), len(packed))
                    f.write(packed)
                    seen[info, packed_hash(packed)] = where

                index[name] = where + info
                self.names.append(name)

                if n % 20 == 0:
                    self.progress(0.25 + 0.7 * n / len(todo), "Images: %d of %d" % (n, len(todo)))

            finish()
            f = None
            pool.close()
        except BaseException:
            pool.terminate()
            raise
        finally:
            if f is not None:
                f.close()
            pool.join()

        self.out.write("pack/index.bin", marshal.dumps((1, index), 2))

    # --- everything else

    def do_rest(self):
        self.log("Copying the other files...")
        done = set(self.names)
        fonts = set()

        todo = []

        for name in self.source.names:
            l = name.lower()

            if name in done or name in self.converted or name in DROP or l.endswith((".rpyc", ".rpymc", ".rpy", ".rpym")):
                continue

            if l.endswith(IMAGES) and name not in KEEP_IMAGES:
                continue

            # Only some of the fonts are used.
            if l.endswith((".ttf", ".otf")) and os.path.basename(name) not in self.script_text:
                fonts.add(name)
                continue

            todo.append(name)

        if fonts:
            self.log("Fonts that aren't used: " + ", ".join(sorted(os.path.basename(i) for i in fonts)))

        if self.limit:
            todo = todo[:: max(1, len(todo) // self.limit)] + [i for i in todo if i.startswith("font/") or "/" not in i]
            todo = sorted(set(todo))

        for n, name in enumerate(todo):
            self.add(name, self.source.read(name))
            if n % 50 == 0:
                self.check()
                self.progress(0.95 + 0.04 * n / len(todo), "Other files: %d of %d" % (n, len(todo)))


def packed_hash(data):
    import hashlib

    return hashlib.sha1(data).digest()
