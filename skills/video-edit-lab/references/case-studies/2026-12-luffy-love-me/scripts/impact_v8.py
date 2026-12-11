#!/usr/bin/env python3
"""v8 impact masking pass (runs on comp.mp4, before react): on strong sound impacts the character is cut out
(masks from impact_masks_v8.py) and the background behind him is printed - ink halftone multiplied into a theme
plate (red / gold) + radial speed lines + zoom blur - then blends back to the real background as the hit decays.
The character pops forward (parallax) with a cream paper edge and a theme glow that pulses on the hit.
Usage: python3 impact_v8.py in.mp4 out.mp4 [--test n1,n2]"""
import sys, subprocess, numpy as np, cv2
W, H, FPS = 1920, 1080, 60
MASKS = "/home/claude/luffy/build/v8/imasks"
RED, GOLD, INK = np.float32([40, 40, 225]), np.float32([60, 190, 255]), np.float32([22, 18, 20])
HITS = {14.283: RED, 32.183: RED, 47.833: GOLD}
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
DOT = np.sqrt((((xx + yy) / 1.4142 / 9) % 1 - 0.5) ** 2 + (((xx - yy) / 1.4142 / 9) % 1 - 0.5) ** 2)
DATA = {}
for h, col in HITS.items():
    d = np.load(f"{MASKS}/{h}.npz"); DATA[int(d["f0"])] = (d["a"], col, h)

def strength(d, n):                     # full for 6 frames after the flash clears, then eases back to the real bg
    if d < 6: return 1.0
    u = np.clip((d - 6) / (n - 7), 0, 1); return float(1 - u * u * (3 - 2 * u))
def zoom(img, s, c):
    M = cv2.getRotationMatrix2D(c, 0, s); return cv2.warpAffine(img, M, (W, H), borderMode=cv2.BORDER_REFLECT101)
def plate(bg, col, c, d):
    g = cv2.cvtColor(np.clip(bg, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
    tone = (DOT < np.sqrt(np.clip(1 - g, 0, 1)) * 0.62).astype(np.float32)          # halftone: darker -> bigger dots
    paper = np.float32([214, 230, 240])
    pr = paper * (1 - tone[..., None]) + INK * tone[..., None]
    pr = pr * (0.45 + 0.55 * col / 255.0)                                            # multiply into the theme plate
    ang = np.arctan2(yy - c[1], xx - c[0]); rr = np.hypot(xx - c[0], yy - c[1])
    lines = ((np.sin(ang * 70 + d * 0.15) > 0.93) & (rr > 260)).astype(np.float32) * np.clip((rr - 260) / 300, 0, 1)
    return pr * (1 - 0.8 * lines[..., None]) + INK * 0.8 * lines[..., None]

def frame(img, n):
    for f0, (A, col, h) in DATA.items():
        d = n - f0
        if 0 <= d < len(A):
            a = A[d].astype(np.float32) / 255; w = strength(d, len(A))
            ys, xs = np.nonzero(a > 0.5); c = (float(xs.mean()), float(ys.mean())) if len(xs) else (W / 2, H / 2)
            src = img.astype(np.float32)
            bg = zoom(src, 1 + 0.05 * w, c)                                           # bg pushed back + zoom blur
            bl = sum(zoom(bg, 1 + 0.012 * k * w, c) for k in range(4)) / 4
            bgp = bl * (1 - w) + plate(bl, col, c, d) * w
            pop = 1 + 0.045 * np.exp(-d / 6)                                          # character pops forward
            ch = zoom(src, pop, c); ca = cv2.warpAffine(a, cv2.getRotationMatrix2D(c, 0, pop), (W, H))
            edge = np.clip(cv2.GaussianBlur(cv2.dilate((ca > 0.5).astype(np.uint8), np.ones((15, 15), np.uint8)).astype(np.float32), (0, 0), 1.5) - ca, 0, 1)
            glow = cv2.GaussianBlur(edge, (0, 0), 10) * (0.4 + 0.6 * w)
            out = bgp + glow[..., None] * col * 0.9
            ea = (edge * (0.35 + 0.65 * w))[..., None]; out = out * (1 - ea) + np.float32([214, 230, 240]) * ea     # paper edge
            out = out * (1 - ca[..., None]) + ch * ca[..., None]
            return np.clip(out, 0, 255).astype(np.uint8)
    return img

if __name__ == "__main__":
    inp, outp = sys.argv[1], sys.argv[2]
    TEST = [int(x) for x in sys.argv[sys.argv.index("--test") + 1].split(",")] if "--test" in sys.argv else None
    rd = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", inp, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
    wr = None if TEST else subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                                             "-c:v", "libx264", "-preset", "medium", "-crf", "14", "-pix_fmt", "yuv420p", outp], stdin=subprocess.PIPE)
    n = 0; changed = 0
    while True:
        b = rd.stdout.read(W * H * 3)
        if len(b) < W * H * 3: break
        img = np.frombuffer(b, np.uint8).reshape(H, W, 3)
        if TEST:
            if n in TEST: cv2.imwrite(f"{outp}_{n}.jpg", cv2.resize(frame(img, n), (640, 360)))
            if n > max(TEST): break
        else:
            o = frame(img, n); changed += o is not img; wr.stdin.write(o.tobytes())
        n += 1
    if wr: wr.stdin.close(); wr.wait()
    print("impact frames", n, "changed", changed)
