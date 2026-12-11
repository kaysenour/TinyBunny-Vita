"""Re-encodes large sounds and the videos with FFmpeg."""

import os
import subprocess

# Sounds that are larger than this are compressed to 128 kbit/s.
LARGE_SOUND = 500000


def ffmpeg():
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


def run(args):
    flags = 0x08000000 if os.name == "nt" else 0  # No console window.
    p = subprocess.run(
        [ffmpeg(), "-nostdin", "-y", "-loglevel", "error"] + args,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        creationflags=flags,
    )

    if p.returncode:
        raise RuntimeError("FFmpeg failed: " + p.stdout.decode("utf-8", "replace").strip()[-500:])


def sound(src, dst):
    run(["-i", src, "-map", "0:a:0", "-c:a", "libvorbis", "-b:a", "128k", "-f", "ogg", dst])


def video(src, dst):
    # The result is an MP4 file. It keeps the .webm name the scripts use.
    run([
        "-i", src,
        "-vf",
        "scale='min(960,iw)':'min(544,ih)':force_original_aspect_ratio=decrease:flags=lanczos,"
        "crop=trunc(iw/2)*2:trunc(ih/2)*2",
        "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-profile:v", "high", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k", "-ac", "2",
        "-f", "mp4", "-movflags", "+faststart", dst,
    ])
