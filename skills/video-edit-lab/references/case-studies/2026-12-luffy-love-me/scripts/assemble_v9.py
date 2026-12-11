#!/usr/bin/env python3
"""v9 comp = new intro (p0 frames 0-499) + v6 comp, with the three whip windows replaced by the re-rendered pushes."""
import subprocess, numpy as np, sys
W, H = 1920, 1080; FS = W * H * 3
R = "/home/claude/luffy/render9"
def reader(p): return subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", p, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
WIN = {}                                                   # old frame index -> replacement bytes
for name, first, skip in [("w_18.7833.mp4", 1126, 1), ("w_31.3167.mp4", 1878, 0), ("w_39.3833.mp4", 2362, 0)]:
    rd = reader(f"{R}/{name}"); i = 0
    while True:
        b = rd.stdout.read(FS)
        if len(b) < FS: break
        if i >= skip: WIN[first + i] = b
        i += 1
p0, old = reader(f"{R}/p0b.mp4"), reader("/home/claude/luffy/render6/comp.mp4")
wr = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", "60", "-i", "-",
                       "-c:v", "libx264", "-preset", "fast", "-crf", "12", "-pix_fmt", "yuv420p", f"{R}/comp.mp4"], stdin=subprocess.PIPE)
n = 0; rep = 0
while True:
    b = old.stdout.read(FS)
    if len(b) < FS: break
    if n < 500: b = p0.stdout.read(FS)
    elif n in WIN: b = WIN[n]; rep += 1
    wr.stdin.write(b); n += 1
wr.stdin.close(); wr.wait(); print("assembled", n, "frames; whip frames replaced", rep)
