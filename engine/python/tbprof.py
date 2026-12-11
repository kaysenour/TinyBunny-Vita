"""
A small sampling profiler for the Vita port. It writes to ux0:tb/prof.txt where
the time goes while the game loads, and what the main thread was doing when no
frame was drawn for a while.
"""

import sys
import threading
import time

FILE = "ux0:tb/prof.txt"
INTERVAL = 0.05
STALL = 0.6
MAX_STALLS = 200

main_id = None
last_frame = None
samples = []
stalls = 0

# Samples taken in slow frames, and (frames, seconds, reports).
slow = []
slow_info = [0, 0.0, 0]

lock = threading.Lock()


def write(s):
    try:
        with open(FILE, "a", encoding="utf-8") as f:
            f.write(s)
    except Exception:
        pass


def name(code):
    fn = code.co_filename.replace("\\", "/").rpartition("/")[2]
    return fn + ":" + code.co_name


def take():
    f = sys._current_frames().get(main_id)
    rv = []
    while f is not None:
        rv.append((f.f_code, f.f_lineno))
        f = f.f_back
    return rv


def waiting(stack):
    for code, _line in stack[:4]:
        if code.co_name in ("event_wait", "event_poll", "event_peek"):
            return True
    return False


def report(title, stacks, top=12):
    total = len(stacks)
    if not total:
        return

    own = {}
    incl = {}

    for s in stacks:
        key = "%s:%s" % (name(s[0][0]), s[0][1])
        own[key] = own.get(key, 0) + 1
        for n in {name(code) for code, _line in s}:
            incl[n] = incl.get(n, 0) + 1

    def fmt(d, n):
        l = sorted(d.items(), key=lambda i: -i[1])[:n]
        return "".join("    %3d%% %s\n" % (100 * v // total, k) for k, v in l if v * 50 >= total)

    s = "\n== %s, %d samples\n  own:\n%s  inclusive:\n%s" % (title, total, fmt(own, top), fmt(incl, top * 3))

    stack = stacks[total // 2]
    s += "  stack: " + " < ".join("%s:%s" % (name(c), l) for c, l in stack[:16]) + "\n"
    write(s)


def phase(title):
    """Called at the end of a loading phase."""

    global samples

    if main_id is None:
        return

    with lock:
        s = samples
        samples = []

    if len(s) >= 20 and last_frame is None:
        report(title, s)


def frame():
    """Called each time a frame is drawn."""

    global last_frame, samples, stalls

    if main_id is None:
        return

    now = time.time()

    with lock:
        s = samples
        samples = []

    if last_frame is not None and now - last_frame > STALL and stalls < MAX_STALLS:
        busy = [i for i in s if not waiting(i)]
        if len(busy) * INTERVAL > STALL * 0.5:
            stalls += 1
            report("no frame for %.2fs" % (now - last_frame), busy, 8)

    elif last_frame is not None and 0.04 < now - last_frame <= STALL:
        # Frames that are slow, but not a stall, are reported together.
        slow.extend(i for i in s if not waiting(i))
        slow_info[0] += 1
        slow_info[1] += now - last_frame

        if len(slow) >= 150 and slow_info[2] < 40:
            slow_info[2] += 1
            report("slow frames, %.1f fps" % (slow_info[0] / slow_info[1]), slow)
            slow.clear()
            slow_info[0] = slow_info[1] = 0

    last_frame = now


def run():
    count = 0

    while True:
        time.sleep(INTERVAL)
        count += 1

        if count % 20 == 0:
            try:
                import renpy
                renpy.log.vita_flush()
            except Exception:
                pass

        try:
            s = take()
            with lock:
                if s and len(samples) < 4000:
                    samples.append(s)
        except Exception:
            pass


def start():
    global main_id

    if main_id is not None:
        return

    try:
        with open(FILE, "w") as f:
            f.write("tbprof\n")
    except Exception:
        return

    main_id = threading.get_ident()
    old = threading.stack_size(256 * 1024)
    t = threading.Thread(target=run, name="tbprof")
    t.daemon = True
    t.start()
    threading.stack_size(old)
