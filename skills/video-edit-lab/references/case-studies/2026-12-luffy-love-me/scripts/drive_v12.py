#!/usr/bin/env python3
"""v12 drive + grade pass (after accent, before text). Mid-to-end pace was lagging the music (38-50: 1.0-1.3 cuts/s
under the densest hits; hook B start lowest motion), so the picture now moves at the music's rate:
  GRADE   8.4-50.07  richer finish: S-curve contrast, vibrance, warm highlight halation; contrast + saturation pump with
                     the sub-bass envelope; chapter lean inside the theme (hook B red mids, climax Gear 5 gold highlights)
  DRIVE   26.2-50.07 punch on every 8th note, exposure tick + 2 px colour split on T3 onsets
  IMPACT  38.2-50.07 2-frame manga impact frames on T2 hits (inverted ink + red, then a hard colour split)
Usage: python3 drive_v12.py in.mp4 out.mp4 [--test n1,n2]"""
import sys, json, subprocess, numpy as np, cv2
W, H, FPS, TM = 1920, 1080, 60, 2.50
ROOT = "/home/claude/luffy"
G0, ST = 2.8501, 0.18631
CU = json.load(open(f"{ROOT}/map/cues_master.json"))["cues"]
T1 = [c[0] + TM for c in CU if c[2] == 1]
T2 = [c[0] + TM for c in CU if c[2] == 2]
T3 = [c[0] + TM for c in CU if c[2] == 3]
EIGHT = [G0 + k * ST * 2 + TM for k in range(-8, 160)]
SHOCKS = [11.3167, 14.2833, 38.15, 41.1167, 44.1, 47.0833]
B0, B1, CLIMAX, HOOKB, VOICE2B = 8.4, 50.0667, 38.15, (26.2167, 35.68), (35.68, 38.15)
d = np.load("/tmp/bands.npz") if len(sys.argv) < 0 else None
import os
BANDS = f"{ROOT}/build/v12_bands.npz"
bd = np.load(BANDS); SUBT, SUB = bd["t"], bd["sub"]
SUBE = np.clip((np.convolve(SUB, np.ones(5) / 5, "same") + 24) / 16, 0, 1)        # 0..1 sub-bass envelope
def sub_env(t): return float(np.interp(t, SUBT, SUBE))
def last(evs, t, win):
    best = None
    for e in evs:
        if 0 <= t - e < win: best = e
    return best
LUT_S = np.clip(np.arange(256) / 255.0, 0, 1)
def scurve(x, k):                                                                  # contrast around mid-grey
    return x + k * (x - x * x) * (2 * x - 1) * -1 * -1 if False else np.clip(0.5 + (x - 0.5) * (1 + k) - k * 0.5 * (2 * x - 1) ** 3 * 0.5, 0, 1)
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
INK = np.float32([22, 18, 20]); RED = np.float32([40, 40, 225]); GOLD = np.float32([60, 190, 255])

def grade(f, t):
    e = sub_env(t)
    x = f / 255.0
    x = scurve(x, 0.20 + 0.14 * e)                                                 # contrast pumps with the sub
    g = x.mean(2, keepdims=True)
    sat = 1.20 + 0.12 * e                                                          # vibrance (less on already-saturated px)
    s_now = x.max(2, keepdims=True) - x.min(2, keepdims=True)
    x = g + (x - g) * (1 + (sat - 1) * (1 - s_now))
    lum = cv2.cvtColor(np.clip(x * 255, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
    hi = np.clip((lum - 0.62) / 0.38, 0, 1)
    sm = cv2.resize(cv2.GaussianBlur(cv2.resize(hi, (W // 4, H // 4)), (0, 0), 6), (W, H))
    x = x + sm[..., None] * np.float32([0.55, 0.75, 1.0]) * (0.16 + 0.10 * e)     # warm halation
    if HOOKB[0] <= t < HOOKB[1]:                                                   # hook B: red into the mids
        mid = np.clip(1 - np.abs(lum - 0.45) / 0.35, 0, 1)[..., None]
        x = x * (1 - 0.10 * mid) + (RED / 255) * 0.10 * mid
    if t >= CLIMAX:                                                                # climax: tame off-theme blue/cyan, Gear 5 gold highlights, ink-red shadows
        hsv = cv2.cvtColor(np.clip(x * 255, 0, 255).astype(np.uint8), cv2.COLOR_BGR2HSV).astype(np.float32)
        blue = np.clip(1 - np.abs(hsv[..., 0] - 105) / 25, 0, 1) * np.clip((hsv[..., 1] - 40) / 80, 0, 1)
        hsv[..., 1] *= 1 - 0.5 * blue; hsv[..., 2] *= 1 - 0.30 * blue                  # blues -> deep ink-navy
        x = cv2.cvtColor(np.clip(hsv, 0, 255).astype(np.uint8), cv2.COLOR_HSV2BGR).astype(np.float32) / 255
        x = x * (1 - 0.24 * hi[..., None]) + (GOLD / 255) * 0.24 * hi[..., None]
        sh = np.clip((0.30 - lum) / 0.30, 0, 1)[..., None]
        x = x * (1 - 0.12 * sh) + np.float32([0.06, 0.04, 0.16]) * 0.12 * sh
    return x * 255

def scale_about(img, s):
    M = cv2.getRotationMatrix2D((W / 2, H / 2), 0, s); return cv2.warpAffine(img, M, (W, H), borderMode=cv2.BORDER_REFLECT101)

def impact(f, k):
    if k == 0:                                                                      # inverted ink impact frame + red
        g = cv2.cvtColor(np.clip(f, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY)
        edge = cv2.adaptiveThreshold(g, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, 15, 6).astype(np.float32) / 255
        inv = 1 - (g.astype(np.float32) / 255 > 0.55).astype(np.float32) * edge     # ink on paper, inverted values
        out = np.float32([214, 230, 240]) * inv[..., None] + INK * (1 - inv[..., None])
        hsv = cv2.cvtColor(np.clip(f, 0, 255).astype(np.uint8), cv2.COLOR_BGR2HSV)
        red = (((hsv[..., 0] < 10) | (hsv[..., 0] > 168)) & (hsv[..., 1] > 110)).astype(np.float32)[..., None]
        out = out * (1 - red) + RED * red
        ang = np.arctan2(YY - H / 2, XX - W / 2); rr = np.hypot(XX - W / 2, YY - H / 2)
        ln = ((np.sin(ang * 90) > 0.86) & (rr > 300)).astype(np.float32)[..., None]   # radial ink speed lines
        return out * (1 - ln) + INK * ln
    b_, g_, r_ = cv2.split(f); s = 10                                               # frame 2: hard colour split
    return cv2.merge([np.roll(b_, -s, 1), g_, np.roll(r_, s, 1)]) * 1.08

def frame(img, n):
    t = n / FPS
    if not (B0 <= t < B1): return img
    f = grade(img.astype(np.float32), t)
    if t >= HOOKB[0]:
        in_shock = any(0 <= t - s < 0.42 for s in SHOCKS)
        e8 = last(EIGHT, t, 0.2)
        if e8 is not None and not in_shock and not (VOICE2B[0] <= t < VOICE2B[1]):
            f = scale_about(f, 1 + 0.012 * np.exp(-(t - e8) / 0.06))               # 8th-note punch
        e3 = last(T3, t, 0.12)
        if e3 is not None:
            x = t - e3; f = f + 12 * np.exp(-x / 0.03)
            if x < 0.05:
                b_, g_, r_ = cv2.split(f); f = cv2.merge([np.roll(b_, -2, 1), g_, np.roll(r_, 2, 1)])
        if t >= CLIMAX + 0.05:
            for h in T2:
                k = n - int(round(h * FPS)) - 1                                     # right after the hit frame
                if 0 <= k < 2 and not any(abs(h - s) < 0.1 for s in SHOCKS):
                    f = impact(f, k); break
    return np.clip(f, 0, 255).astype(np.uint8)

if __name__ == "__main__":
    inp, outp = sys.argv[1], sys.argv[2]
    TEST = [int(x) for x in sys.argv[sys.argv.index("--test") + 1].split(",")] if "--test" in sys.argv else None
    rd = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", inp, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
    wr = None if TEST else subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                                             "-c:v", "libx264", "-preset", "medium", "-crf", "15", "-pix_fmt", "yuv420p", outp], stdin=subprocess.PIPE)
    n = 0
    while True:
        b = rd.stdout.read(W * H * 3)
        if len(b) < W * H * 3: break
        img = np.frombuffer(b, np.uint8).reshape(H, W, 3)
        if TEST:
            if n in TEST:
                o = frame(img, n); cv2.imwrite(f"{outp}_{n}.jpg", cv2.resize(np.hstack([img, o]), (1280, 360)))
            if n > max(TEST): break
        else: wr.stdin.write(frame(img, n).tobytes())
        n += 1
    if wr: wr.stdin.close(); wr.wait()
    print("drive frames", n)
