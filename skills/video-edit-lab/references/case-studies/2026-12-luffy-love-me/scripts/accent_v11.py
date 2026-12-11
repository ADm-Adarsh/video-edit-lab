#!/usr/bin/env python3
"""v11 accent pass (after life, before text): three effects, each tied to a named moment in the music.
  RISER    12.95 -> 14.283  the build's +30 dB high-band sweep into the hook A drop: speed lines creep in, slow push,
                            radial colour stretch, edges close in; releases on the drop.
  VACUUM   38.03 -> 38.15   the mix's 7-frame vacuum dip before the climax: picture inhales (drains to ink, darkens,
                            vignette closes, inward blur).
  SHOCK    biggest sub-bass slams (11.317, 41.117, 44.10, 47.083) + the two releases (14.283, 38.15): an expanding
                            distortion ring with a thin gold edge and colour split, 0.42 s.
Usage: python3 accent_v11.py in.mp4 out.mp4 [--test n1,n2]"""
import sys, subprocess, numpy as np, cv2
W, H, FPS = 1920, 1080, 60
RISER = (12.95, 14.2833); VAC = (38.03, 38.15)
SHOCKS = [11.3167, 14.2833, 38.15, 41.1167, 44.1, 47.0833]
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
CX, CY = W / 2, H / 2
dx, dy = xx - CX, yy - CY; RR = np.sqrt(dx * dx + dy * dy) + 1e-3; ANG = np.arctan2(dy, dx)
RMAX = np.hypot(CX, CY)
VIG = np.clip((RR / RMAX - 0.45) / 0.55, 0, 1) ** 1.6
GOLD = np.float32([60, 190, 255]); INK = np.float32([22, 18, 20])

def scale_about(img, s):
    M = cv2.getRotationMatrix2D((CX, CY), 0, s); return cv2.warpAffine(img, M, (W, H), borderMode=cv2.BORDER_REFLECT101)
def riser(img, t):
    u = (t - RISER[0]) / (RISER[1] - RISER[0]); e = u * u
    out = scale_about(img, 1 + 0.06 * e).astype(np.float32)                      # slow push (scale > 1: no edges)
    k = 0.012 * e                                                                 # radial colour stretch
    b_, g_, r_ = cv2.split(out); out = cv2.merge([scale_about(b_, 1 - k * 0.5), g_, scale_about(r_, 1 + k)])
    lines = ((np.sin(ANG * 64 + t * 1.5) > 0.90) & (RR > 330)).astype(np.float32) * np.clip((RR - 330) / 420, 0, 1)
    la = (lines * (0.55 * e))[..., None]
    out = out * (1 - la) + 245 * la                                               # white speed lines creep in
    out = out * (1 - 0.45 * e * VIG[..., None])                                   # edges close in
    if u > 0.88: out = out + 90 * ((u - 0.88) / 0.12) ** 2                        # last 0.16 s: exposure lift into the drop
    return out
def vacuum(img, t):
    u = (t - VAC[0]) / (VAC[1] - VAC[0]); e = u ** 1.5
    f = img.astype(np.float32)
    acc = f.copy()
    for i in range(1, 5): acc += scale_about(f, 1 + 0.025 * e * i)                # inward blur (all scales > 1)
    f = acc / 5
    g = cv2.cvtColor(np.clip(f, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)[..., None]
    f = f * (1 - 0.7 * e) + g * 0.7 * e                                           # drains toward ink
    f = f * (1 - 0.45 * e) * (1 - 0.6 * e * VIG[..., None])                       # darkens, vignette closes
    return f
def shock(img, x):
    u = x / 0.42; r0 = 120 + 2300 * u ** 0.7; w = 70 + 60 * u; amp = 30 * (1 - u) ** 1.3
    prof = np.exp(-((RR - r0) / w) ** 2)
    disp = amp * prof * np.sign(RR - r0 + 1e-3) * -1                              # pixels pushed outward at the front
    mx = (xx + disp * dx / RR).astype(np.float32); my = (yy + disp * dy / RR).astype(np.float32)
    f = img.astype(np.float32)
    out = cv2.remap(f, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT101)
    sh = int(round(6 * (1 - u)))
    if sh:
        b_, g_, r_ = cv2.split(out); edge = prof[..., None]
        split = cv2.merge([np.roll(b_, -sh, 1), g_, np.roll(r_, sh, 1)]); out = out * (1 - edge) + split * edge
    ring = np.exp(-((RR - r0) / 6.0) ** 2) * (1 - u) * 0.7
    return out + ring[..., None] * GOLD

def frame(img, n):
    t = n / FPS; out = None
    if RISER[0] <= t < RISER[1]: out = riser(img, t)
    elif VAC[0] <= t < VAC[1]: out = vacuum(img, t)
    for s in SHOCKS:
        x = t - (s + 1 / FPS)
        if 0 <= x < 0.42:
            out = shock(img if out is None else np.clip(out, 0, 255), x); break
    return img if out is None else np.clip(out, 0, 255).astype(np.uint8)

if __name__ == "__main__":
    inp, outp = sys.argv[1], sys.argv[2]
    TEST = [int(x) for x in sys.argv[sys.argv.index("--test") + 1].split(",")] if "--test" in sys.argv else None
    rd = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", inp, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
    wr = None if TEST else subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                                             "-c:v", "libx264", "-preset", "medium", "-crf", "15", "-pix_fmt", "yuv420p", outp], stdin=subprocess.PIPE)
    n = 0; ch = 0
    while True:
        b = rd.stdout.read(W * H * 3)
        if len(b) < W * H * 3: break
        img = np.frombuffer(b, np.uint8).reshape(H, W, 3)
        if TEST:
            if n in TEST: cv2.imwrite(f"{outp}_{n}.jpg", cv2.resize(frame(img, n), (640, 360)))
            if n > max(TEST): break
        else:
            o = frame(img, n); ch += o is not img; wr.stdin.write(o.tobytes())
        n += 1
    if wr: wr.stdin.close(); wr.wait()
    print("accent frames", n, "changed", ch)
