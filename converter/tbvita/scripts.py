"""
Adapts the game's scripts to the 960x544 screen and the memory of the Vita.

The scripts are decompiled, changed by a set of rules, and compiled again by
the copy of Ren'Py that comes with the game.
"""

import hashlib
import os
import re
import shutil
import subprocess
import sys

from . import scale_scripts

HERE = os.path.dirname(os.path.abspath(__file__))


class PatchError(Exception):
    pass


def replace_block(text, first, last, new, what):
    """
    Replaces the lines from the one matching `first` through the one matching
    `last` with `new`, which is indented like the first line.
    """

    lines = text.split("\n")
    start = [i for i, l in enumerate(lines) if re.match(first, l.strip())]

    if len(start) != 1:
        raise PatchError("Can't find the place to change in %s." % what)

    start = start[0]

    for end in range(start, len(lines)):
        if re.match(last, lines[end].strip()):
            break
    else:
        raise PatchError("Can't find the end of the place to change in %s." % what)

    indent = lines[start][: len(lines[start]) - len(lines[start].lstrip())]
    lines[start:end + 1] = [(indent + l) if l else "" for l in new.split("\n")]

    return "\n".join(lines)


def patch_sprites(text):
    """
    The game creates all of its 57000 sprites when it starts, which takes more
    memory than the Vita has. This creates each of them when it's first shown,
    with the tbsprite module that's part of the Vita engine.
    """

    what = "sys_scripts.rpy"

    text = replace_block(
        text,
        r"char = generate_char\(npc_dir\b",
        r"renpy\.image\(_temp_string, Composite\(",
        """\
tbsprite.register(
    temp_string,
    (npc_dir, emotion_dir, view_dir, body_type, view_dir2, eyes_type, mouth_type, drop_type, blur, size, eyes_size, blink_delay),
    dark_list if generate_dark_version else None)""",
        what,
    )

    # The sprites are now created during the game. renpy.random would record
    # each number so it can be rolled back.
    text, n = re.subn(r"(random_blink(?:_init)?_delay = )renpy\.random\.random\(\)", r"\1tbsprite.rng()", text)
    if n != 2:
        raise PatchError("Can't find the blinking code in %s." % what)

    m = re.search(r"^init -1 python:\n", text, re.M)
    if not m:
        raise PatchError("Can't find the start of the sprite code in %s." % what)
    text = text[: m.end()] + "    import tbsprite\n\n" + text[m.end():]

    return text.rstrip("\n") + """

init -1 python:
    def _tb_build_base(args):
        return generate_char(*args)

    def _tb_build_dark(args, char, disp):
        return Composite(args[9], (0, 0), char, (0, 0), AlphaMask(disp, char))

    tbsprite.setup(_tb_build_base, _tb_build_dark)
    config.start_interact_callbacks.append(tbsprite.tick)
"""


def patch_polina(text):
    """
    Removes a list of 107520 combinations that isn't used, and only keeps the
    values the loop variables have after it.
    """

    return replace_block(
        text,
        r"Polina_list = \[\]",
        r"Polina_list\.append\(",
        "name, pose, time, body, eyes, side, mout, drop, blur = (\n"
        "    list_name[-1], list_pose[-1], list_time[-1], list_body[-1], list_eyes[-1],\n"
        "    list_side[-1], list_mout[-1], list_drop[-1], list_blur[-1])",
        "sprites_polina.rpy",
    )


PATCHES = {
    "scripts/sys/sys_scripts.rpy": patch_sprites,
    "scripts/sprites/sprites_polina.rpy": patch_polina,
}

# If this runs, all scripts have been compiled, and the game doesn't need to start.
STOP = """\
init -999999 python:
    import os
    os._exit(0)
"""


def unrpyc_command():
    if getattr(sys, "frozen", False):
        # converter.py runs unrpyc if it gets this argument.
        return [sys.executable, "--unrpyc"]

    return [sys.executable, os.path.join(HERE, "..", "unrpyc", "unrpyc.py")]


def subprocess_flags():
    return 0x08000000 if os.name == "nt" else 0


def prepare(source, work, log):
    """
    Extracts and changes the scripts in work/game. Returns the names of the
    changed .rpy files, and the text of all scripts.
    """

    game = os.path.join(work, "game")
    names = [i for i in source.names if i.endswith((".rpyc", ".rpymc"))]

    if not names:
        raise PatchError("The game doesn't contain any compiled scripts.")

    for name in names:
        path = os.path.join(game, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(source.read(name))

    log("Decompiling %d scripts..." % len(names))

    p = subprocess.run(
        unrpyc_command() + ["-c", game],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        env=dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1"),
        creationflags=subprocess_flags(),
    )

    changed = []
    text = []
    missing = []

    log("Scaling the user interface to 960x544...")

    for name in names:
        rpy = name[:-1]
        path = os.path.join(game, rpy)

        if not os.path.exists(path):
            missing.append(rpy)
            continue

        if rpy.endswith(".rpym"):
            os.unlink(path)
            continue

        lines = scale_scripts.scale_file(game, path)

        with open(path, encoding="utf-8", newline="") as f:
            s = f.read()

        patch = PATCHES.get(rpy)
        if patch is not None:
            s = patch(s)
            with open(path, "w", encoding="utf-8", newline="") as f:
                f.write(s)

        text.append(s)

        if lines or patch is not None:
            changed.append(rpy)
        else:
            os.unlink(path)

    if missing:
        raise PatchError(
            "Can't decompile %s\n\n%s" % (", ".join(missing[:5]), p.stdout.decode("utf-8", "replace")[-2000:])
        )

    for i in PATCHES:
        if i not in changed:
            raise PatchError("%s is missing. This version of the game isn't supported." % i)

    return changed, "\n".join(text)


def find_python(base):
    """Finds the Python and the launcher script that come with the game."""

    launchers = [i for i in os.listdir(base) if i.lower().endswith(".py")]
    launchers.sort(key=lambda i: (not os.path.exists(os.path.join(base, i[:-3] + ".exe")), i))

    if os.name == "nt":
        candidates = [("py3-windows-x86_64", "python.exe"), ("py3-windows-x86_64", "pythonw.exe")]
    elif sys.platform == "darwin":
        candidates = [("py3-mac-universal", "python")]
    else:
        candidates = [("py3-linux-x86_64", "python"), ("py3-linux-aarch64", "python")]

    for d, exe in candidates:
        path = os.path.join(base, "lib", d, exe)
        if launchers and os.path.exists(path):
            return path, os.path.join(base, launchers[0])

    return None, None


def compile_scripts(base, work, changed, log):
    """
    Compiles the changed scripts. Returns None if it worked, or a string with
    the reason if it did not.
    """

    game = os.path.join(work, "game")
    python, launcher = find_python(base)

    if python is None:
        return "The copy of Ren'Py that comes with the game can't be run on this computer."

    log("Compiling %d scripts with the game's own Ren'Py. This takes a minute or two..." % len(changed))

    with open(os.path.join(game, "tbvita_stop.rpy"), "w", encoding="utf-8") as f:
        f.write(STOP)

    saves = os.path.join(work, "saves")
    os.makedirs(saves, exist_ok=True)

    env = dict(os.environ, RENPY_LOG_BASE=work, RENPY_PATH_TO_SAVES=saves, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
    for i in list(env):
        if i.startswith("PYTHON"):
            del env[i]

    try:
        p = subprocess.run(
            [python, launcher, work, "compile", "--keep-orphan-rpyc", "--savedir", saves],
            cwd=work,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=1800,
            creationflags=subprocess_flags(),
        )
        output = p.stdout.decode("utf-8", "replace")
    except subprocess.TimeoutExpired:
        return "Compiling the scripts took too long."
    except OSError as e:
        return "Can't run the game's Ren'Py: %s" % e

    # Each compiled file ends with a checksum of the script it was made from.
    magic = b"_2025-07-06"

    try:
        with open(os.path.join(base, "renpy", "script.py"), encoding="utf-8") as f:
            m = re.search(r'^RPYC_MAGIC = b"([^"]*)"', f.read(), re.M)
            if m:
                magic = m.group(1).encode("ascii")
    except OSError:
        pass

    bad = []

    for name in changed:
        path = os.path.join(game, name)
        with open(path, "rb") as f:
            digest = hashlib.md5(f.read() + magic).digest()
        with open(path + "c", "rb") as f:
            if f.read()[-16:] != digest:
                bad.append(name)

    if bad:
        for fn in ("errors.txt", "traceback.txt"):
            for d in (work, game):
                try:
                    with open(os.path.join(d, fn), encoding="utf-8", errors="replace") as f:
                        output += "\n" + f.read()
                except OSError:
                    pass

        return "%d scripts were not compiled (%s...).\n%s" % (len(bad), bad[0], output.strip()[-3000:])

    return None
