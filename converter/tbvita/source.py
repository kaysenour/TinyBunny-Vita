"""Reads the files of the original game, from .rpa archives and loose files."""

import io
import os
import pickle
import zlib


class NoClasses(pickle.Unpickler):
    def find_class(self, module, name):
        raise pickle.UnpicklingError("Unexpected data in the archive index: %s.%s" % (module, name))


def read_index(path):
    """Returns a map from file name to a list of (offset, length, prefix)."""

    with open(path, "rb") as f:
        header = f.readline().split()

        if not header or header[0] not in (b"RPA-3.0", b"RPA-3.2", b"RPA-2.0"):
            raise ValueError("%s is not a supported Ren'Py archive." % path)

        offset = int(header[1], 16)
        key = 0

        if header[0] != b"RPA-2.0":
            for i in header[3 if header[0] == b"RPA-3.2" else 2:]:
                key ^= int(i, 16)

        f.seek(offset)
        index = NoClasses(io.BytesIO(zlib.decompress(f.read())), encoding="bytes").load()

    rv = {}

    for name, parts in index.items():
        if isinstance(name, bytes):
            name = name.decode("utf-8")

        l = []
        for p in parts:
            start = p[2] if len(p) > 2 and p[2] else b""
            if isinstance(start, str):
                start = start.encode("latin-1")
            l.append((p[0] ^ key, p[1] ^ key, start))

        rv[name.replace("\\", "/")] = l

    return rv


class Source(object):
    """
    All files of the game. `names` is a sorted list. This can be pickled, so
    it can be sent to other processes.
    """

    def __init__(self, gamedir):
        self.gamedir = gamedir
        self.entries = {}
        self.files = {}

        loose = {}

        for dp, dns, fns in os.walk(gamedir):
            rel = os.path.relpath(dp, gamedir).replace("\\", "/")
            rel = "" if rel == "." else rel + "/"

            if not rel:
                dns[:] = [i for i in dns if i.lower() not in ("cache", "saves")]

            # The game comes with a second copy of this directory inside it.
            if rel.lower() == "music/guitarm/":
                dns[:] = [i for i in dns if i.lower() != "guitarm"]

            for fn in fns:
                loose[rel + fn] = os.path.join(dp, fn)

        for name in sorted(loose):
            if name.lower().endswith(".rpa") and "/" not in name:
                for k, v in read_index(loose[name]).items():
                    self.entries[k] = (loose[name], v)

        lower = {i.lower(): i for i in self.entries}

        for name, path in loose.items():
            if not name.lower().endswith((".rpa", ".rpyb", ".bak", ".tmp")):
                # Loose files win over the archive.
                self.entries.pop(lower.get(name.lower()), None)
                self.entries[name] = (path, None)

        self.names = sorted(self.entries)

    def __getstate__(self):
        rv = dict(self.__dict__)
        rv["files"] = {}
        return rv

    def size(self, name):
        path, parts = self.entries[name]
        if parts is None:
            return os.path.getsize(path)
        return sum(i[1] for i in parts)

    def read(self, name):
        path, parts = self.entries[name]

        if parts is None:
            with open(path, "rb") as f:
                return f.read()

        # A file object can't be shared between processes.
        key = (os.getpid(), path)
        f = self.files.get(key)
        if f is None:
            f = self.files[key] = open(path, "rb")

        rv = []
        for offset, length, start in parts:
            f.seek(offset)
            rv.append(start + f.read(length - len(start)))

        return b"".join(rv)


def find_game(path):
    """
    Takes whatever the user selected, and returns (base directory, game directory).
    """

    path = os.path.abspath(path)

    if os.path.isfile(path):
        path = os.path.dirname(path)

    for base in (path, os.path.dirname(path)):
        game = os.path.join(base, "game")
        if os.path.isdir(game) and any(i.lower().endswith(".rpa") for i in os.listdir(game)):
            return base, game

    raise ValueError(
        "This doesn't look like the game. Select the folder that contains TinyBunny.exe and the 'game' folder."
    )
