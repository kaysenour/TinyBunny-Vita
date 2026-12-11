#!/usr/bin/env python3
"""
Tiny Bunny for PS Vita: data converter.

Creates the game data for the Vita port from your own copy of the PC game.
"""

import argparse
import multiprocessing
import os
import queue
import sys
import threading
import traceback

if sys.version_info < (3, 9):
    sys.exit("Python 3.9 or newer is needed.")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tbvita import VERSION  # noqa

TITLE = "Tiny Bunny for PS Vita - Data Converter " + VERSION
DEFAULT = "TinyBunny-Vita-Data.zip"


def console(args):
    from tbvita.build import Builder

    last = [None]

    def progress(fraction, text):
        line = "%3d%%  %s" % (fraction * 100, text)
        if line != last[0]:
            last[0] = line
            if sys.stdout.isatty():
                print("\r" + line.ljust(70), end="", flush=True)

    def log(s):
        print(("\r" + " " * 70 + "\r" if sys.stdout.isatty() else "") + s, flush=True)

    try:
        Builder(args.game, args.output, args.folder, log, progress, args.limit).run()
        return 0
    except KeyboardInterrupt:
        log("Cancelled.")
    except Exception as e:
        if args.debug:
            traceback.print_exc()
        log("ERROR: %s" % e)

    return 1


def window():
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    from tbvita.build import Builder, Cancelled

    root = tk.Tk()
    root.title(TITLE)
    root.minsize(640, 460)

    frame = ttk.Frame(root, padding=14)
    frame.pack(fill="both", expand=True)
    frame.columnconfigure(1, weight=1)

    game = tk.StringVar()
    output = tk.StringVar(value=os.path.join(os.path.expanduser("~"), DEFAULT))
    status = tk.StringVar(value="Select the folder of your PC copy of Tiny Bunny.")

    def select_game():
        path = filedialog.askdirectory(title="Select the folder that contains TinyBunny.exe")
        if path:
            game.set(os.path.normpath(path))

    def select_output():
        path = filedialog.asksaveasfilename(
            title="Save as", defaultextension=".zip", initialfile=DEFAULT, filetypes=[("ZIP archive", "*.zip")]
        )
        if path:
            output.set(os.path.normpath(path))

    ttk.Label(frame, text="Game folder:").grid(row=0, column=0, sticky="w")
    ttk.Entry(frame, textvariable=game).grid(row=0, column=1, sticky="ew", padx=8, pady=4)
    browse1 = ttk.Button(frame, text="Browse...", command=select_game)
    browse1.grid(row=0, column=2)

    ttk.Label(frame, text="Save as:").grid(row=1, column=0, sticky="w")
    ttk.Entry(frame, textvariable=output).grid(row=1, column=1, sticky="ew", padx=8, pady=4)
    browse2 = ttk.Button(frame, text="Browse...", command=select_output)
    browse2.grid(row=1, column=2)

    text = tk.Text(frame, height=14, state="disabled", wrap="word")
    text.grid(row=2, column=0, columnspan=3, sticky="nsew", pady=10)
    frame.rowconfigure(2, weight=1)

    bar = ttk.Progressbar(frame, maximum=1000)
    bar.grid(row=3, column=0, columnspan=3, sticky="ew")
    ttk.Label(frame, textvariable=status).grid(row=4, column=0, columnspan=2, sticky="w", pady=8)

    button = ttk.Button(frame, text="Convert")
    button.grid(row=4, column=2, sticky="e")

    messages = queue.Queue()
    state = {"builder": None}

    def log(s):
        text.configure(state="normal")
        text.insert("end", s + "\n")
        text.see("end")
        text.configure(state="disabled")

    def work(builder):
        try:
            builder.run()
            messages.put(("done", None))
        except Cancelled:
            messages.put(("cancelled", None))
        except Exception as e:
            messages.put(("log", traceback.format_exc()))
            messages.put(("error", str(e)))

    def finish():
        state["builder"] = None
        button.configure(text="Convert", state="normal")
        browse1.configure(state="normal")
        browse2.configure(state="normal")

    def poll():
        try:
            while True:
                kind, value = messages.get_nowait()
                if kind == "log":
                    log(value)
                elif kind == "progress":
                    bar["value"] = value[0] * 1000
                    status.set("%d%%  %s" % (value[0] * 100, value[1]))
                elif kind == "done":
                    finish()
                    messagebox.showinfo(
                        TITLE,
                        "Finished.\n\nExtract the archive on your computer, and copy the 'tb' folder to the root of "
                        "the Vita's memory card (ux0:).",
                    )
                elif kind == "cancelled":
                    finish()
                    status.set("Cancelled.")
                    bar["value"] = 0
                elif kind == "error":
                    finish()
                    status.set("Failed.")
                    messagebox.showerror(TITLE, value[:1500])
        except queue.Empty:
            pass
        root.after(100, poll)

    def start():
        if state["builder"] is not None:
            state["builder"].cancel.set()
            button.configure(state="disabled")
            status.set("Cancelling...")
            return

        if not game.get() or not output.get():
            messagebox.showerror(TITLE, "Select the game folder first.")
            return

        if os.path.exists(output.get()) and not messagebox.askyesno(TITLE, "Replace the existing file?"):
            return

        try:
            builder = Builder(
                game.get(),
                output.get(),
                log=lambda s: messages.put(("log", s)),
                progress=lambda f, s: messages.put(("progress", (f, s))),
            )
        except Exception as e:
            messagebox.showerror(TITLE, str(e))
            return

        state["builder"] = builder
        button.configure(text="Cancel")
        browse1.configure(state="disabled")
        browse2.configure(state="disabled")
        threading.Thread(target=work, args=(builder,), daemon=True).start()

    def close():
        if state["builder"] is not None:
            if not messagebox.askyesno(TITLE, "Stop the conversion?"):
                return
            state["builder"].cancel.set()
            root.after(1500, root.destroy)
        else:
            root.destroy()

    button.configure(command=start)
    root.protocol("WM_DELETE_WINDOW", close)
    poll()
    root.mainloop()
    return 0


def unrpyc():
    """Runs unrpyc, when this has been turned into an .exe file."""

    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "unrpyc"))
    sys.argv[0:2] = ["unrpyc.py"]

    import unrpyc

    unrpyc.main()
    return 0


def main():
    multiprocessing.freeze_support()

    if sys.argv[1:2] == ["--unrpyc"]:
        return unrpyc()

    p = argparse.ArgumentParser(description=TITLE + ". Without arguments, this opens a window.")
    p.add_argument("game", nargs="?", help="the folder that contains TinyBunny.exe")
    p.add_argument("output", nargs="?", default=DEFAULT, help="the .zip file to create (default: %(default)s)")
    p.add_argument("--folder", action="store_true", help="create a 'tb' folder inside OUTPUT instead of a .zip file")
    p.add_argument("--debug", action="store_true", help="show more information about errors")
    p.add_argument("--limit", type=int, help=argparse.SUPPRESS)
    args = p.parse_args()

    if args.game:
        return console(args)

    return window()


if __name__ == "__main__":
    sys.exit(main())
