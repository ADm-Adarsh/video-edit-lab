#!/usr/bin/env python3
"""LUFFY v3 reactivity layer: ONE cue source (cues_master.json + the fitted grid + synth notes), nothing else.
  beat (grid, every 4 steps)  -> small punch + exposure (hooks/climax only)
  T2 cue (strength >= 0.55)   -> punch + RGB split + exposure kick
  phrase hits / re-lands (T1) -> 2-frame flip (ink / invert / false colour) + big punch
  roll steps                  -> glow pulse (the renderer adds the per-kick shutter/flip)
  glow                        -> breathes with the cue envelope (not raw bass)
  chop 3 cut-off (8.033)      -> fade to black following the music's loudness, black in the silence
  synth outro                 -> glow + anamorphic streak per synth note
Usage: python3 react_pass_v3.py in.mp4 out.mp4 [--test n,n]"""
import sys, json, subprocess, numpy as np, cv2
W, H, FPS, TM = 1920, 1080, 60, 2.50
ROOT = "/home/claude/luffy"
CU = json.load(open(f"{ROOT}/map/cues_master.json")); PL = json.load(open(f"{ROOT}/map/v5_plan.json"))
G0, ST = PL["G0"], PL["ST"]
CUES = [(t + TM, s) for t, s, _ in CU["cues"] if t >= 5.8]
T2 = [(t, s) for t, s in CUES if 0.55 <= s < 1.6]
T1 = [t + TM for t in PL["LAND"]]
BEATS = [G0 + n * ST + TM for n in range(0, 300, 4) if G0 + n * ST < 47.6]
ROLL = [x + TM for r in PL["ROLLS"] for x in r]
SYN = [t + TM for t, s in json.load(open(f"{ROOT}/map/synth_notes.json"))]
ON = json.load(open(f"{ROOT}/map/onsets_mine.json"))
SYN += [t + TM for t, s in ON["low"] + ON["full"] if 49.75 <= t <= 53.4 and s >= 0.4]       # soft arp pulses in the decay
SYN = sorted(SYN); FINAL = 47.5667 + TM
STABS = [34.9833, 35.0833, 35.2833]                            # measured stabs before the climax (music time)
def gain(t):
    m = t - TM
    for a, b, g in [(5.83, 8.80, 0.55), (8.80, 11.78, 0.85), (22.22, 23.70, 0.5), (23.70, 26.30, 0.75), (33.20, 35.64, 0.55)]:
        if a <= m < b: return g
    return 1.0 if 11.78 <= m < 47.6 else (0.0 if m < 5.83 else 1.0)
def pulse(evs, t, tau, win=0.5):
    return sum(a * np.exp(-(t - e) / tau) for e, a in evs if 0 <= t - e < win)
BEV = [(b, 1.0) for b in BEATS]; T2EV = [(t, min(s, 1.4)) for t, s in T2]; T1EV = [(t, 1.0) for t in T1]
RMS = None
def rms():
    global RMS
    if RMS is None:
        SR = 48000
        y = np.frombuffer(subprocess.run(["ffmpeg", "-loglevel", "error", "-i", f"{ROOT}/work/music.wav", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                                         stdout=subprocess.PIPE).stdout, np.float32)
        n = SR // FPS; F = len(y) // n; RMS = 20 * np.log10(np.sqrt((y[:F * n].reshape(F, n) ** 2).mean(1)) + 1e-9)
    return RMS
def fade3(t):
    m = t - TM
    if 8.033 <= m < 8.8167:
        R = rms(); ref = R[int(round(8.033 * FPS)) - 2]; v = R[min(len(R) - 1, int(round(m * FPS)))]
        return float(np.clip((v + 44.0) / (ref + 44.0), 0, 1) ** 1.6)
    return 1.0
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
DOT = np.sqrt((((xx + yy) / 1.4142 / 8) % 1 - 0.5) ** 2 + (((xx - yy) / 1.4142 / 8) % 1 - 0.5) ** 2)
def ink(img):
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    lines = cv2.adaptiveThreshold(cv2.GaussianBlur(g, (3, 3), 0), 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, 17, 9) == 0
    k = (lines | (DOT < 0.62 * np.sqrt(np.clip((200.0 - g) / 170.0, 0, 1))) | (g < 50)).astype(np.float32)[..., None]
    return np.array([214, 230, 240.0]) * (1 - k) + np.array([22, 18, 20.0]) * k
def false_colour(img):
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)[..., None] / 255
    return np.array([120, 20, 60.0]) * (1 - g) ** 1.4 + np.array([60, 230, 255.0]) * g ** 0.8
def red_duo(img):
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)[..., None] / 255
    return np.float32([22, 18, 20]) * (1 - g) + np.float32([40, 40, 225]) * g
FLIPS = [ink, red_duo]                                                    # theme: manga ink / straw-hat red only
PAPER = np.float32([214, 230, 240])
def paper_grain(out, t):
    r = np.random.default_rng(int(t * 24)); n = cv2.resize(r.normal(0, 3.0, (H // 4, W // 4)).astype(np.float32), (W, H))[..., None]
    return out * (0.955 + 0.045 * PAPER / 255.0) + n
SLAM = [t for t in T1 if 11.0 < t - TM < 47.0]
def panel_slam(out, n):
    """phrase-hit motif from the intro: for 5 frames the shot sits inset in an ink-bordered panel on paper and slams out to full."""
    for t1 in SLAM:
        k = n - int(round(t1 * FPS))
        if 0 <= k < 5:
            u = k / 5.0; s = 0.84 + 0.16 * (1 - (1 - u) ** 2)
            inner = cv2.resize(out, (int(W * s), int(H * s)), interpolation=cv2.INTER_LINEAR)
            cv = np.broadcast_to(PAPER, (H, W, 3)).copy(); y0 = (H - inner.shape[0]) // 2; x0 = (W - inner.shape[1]) // 2
            cv[y0:y0 + inner.shape[0], x0:x0 + inner.shape[1]] = inner
            bw = max(3, int(12 * (1 - u)))
            cv2.rectangle(cv, (x0, y0), (x0 + inner.shape[1] - 1, y0 + inner.shape[0] - 1), (20, 18, 22), bw, cv2.LINE_AA)
            return cv
    return out
def bloom(img, amt, tint=(1.0, 1.0, 1.0)):
    small = cv2.resize(img, (W // 4, H // 4), interpolation=cv2.INTER_AREA).astype(np.float32)
    hi = np.clip(small - 150, 0, 255) * 1.6
    b = cv2.GaussianBlur(hi, (0, 0), 7) + cv2.GaussianBlur(hi, (0, 0), 20) * 0.7
    amt *= float(np.clip(1.45 - small.mean() / 140.0, 0.25, 1.0))
    return img + cv2.resize(b, (W, H)) * np.float32(tint) * amt
def streak(img, amt):
    small = cv2.resize(img, (W // 4, H // 4), interpolation=cv2.INTER_AREA).astype(np.float32)
    s = cv2.GaussianBlur(np.clip(small - 185, 0, 255) * 2.0, (0, 0), sigmaX=90, sigmaY=1.2)
    amt *= float(np.clip(1.45 - small.mean() / 140.0, 0.3, 1.0))
    return img + cv2.resize(s, (W, H)) * np.float32([1.0, 0.85, 0.55]) * amt
def rgb(img, sh):
    if sh <= 0: return img
    b_, g_, r_ = cv2.split(img); return cv2.merge([np.roll(b_, -sh, 1), g_, np.roll(r_, sh, 1)])
def zoom(img, sc, rot=0.0):
    if sc <= 1.001 and abs(rot) < 0.01: return img
    return cv2.warpAffine(img, cv2.getRotationMatrix2D((W / 2, H / 2), rot, sc), (W, H), borderMode=cv2.BORDER_REFLECT)

def frame(img, n):
    t = n / FPS
    if t < 8.333: return img                                     # intro file is already cue-driven
    out = img.astype(np.float32)
    f3 = fade3(t)
    if f3 < 1:
        dk = t - TM - 8.033                                       # chop 3 cut-off: sharp kick, then the loudness fade
        if 0 <= dk < 0.12:
            out = rgb(out, int(round(12 * np.exp(-dk / 0.04)))) + 140 * np.exp(-dk / 0.03)
            out = zoom(out, 1 + 0.05 * np.exp(-dk / 0.06))
        return np.clip(out * f3, 0, 255).astype(np.uint8)
    if t >= FINAL + 0.35:                                        # cinematic synth
        p = min(pulse([(s, 1.0) for s in SYN], t, 0.16, 1.0), 1.6)
        out = bloom(out, 0.10 + 0.18 * p, (0.85, 0.95, 1.08)); out = streak(out, 0.06 + 0.14 * p)   # subtle warm glow + light streak on synth notes
        return np.clip(out, 0, 255).astype(np.uint8)
    g = gain(t)
    pb = pulse(BEV, t, 0.07) * (1.0 if g >= 0.8 else 0.0)
    p2 = pulse(T2EV, t, 0.06); p2f = pulse(T2EV, t, 0.035)
    p1 = pulse(T1EV, t, 0.09, 0.6)
    pr = pulse([(r, 1.0) for r in ROLL], t, 0.05)
    for i, t1 in enumerate(T1):
        if n == int(round(t1 * FPS)) + 1 and t1 - TM > 11.0:     # 1 frame, right after the renderer's negative frame
            out = FLIPS[i % len(FLIPS)](np.clip(out, 0, 255).astype(np.uint8)).astype(np.float32); break
    sc = 1 + g * (0.015 * pb + 0.035 * min(p2, 1.4)) + 0.05 * p1
    out = zoom(out, sc, 0.5 * p2f * (1 if n % 2 else -1))
    out = rgb(out, int(round(g * 9 * min(p2f, 1.4) + 12 * pulse(T1EV, t, 0.04, 0.3))))
    out = out + g * 26 * min(p2f, 1.4)                                  # v9: brightness only on real hits; beats keep the motion pulse only
    st_ = pulse([(x + TM, 1.0) for x in STABS], t, 0.035, 0.2)      # pre-climax stabs: full strength regardless of section gain
    if st_ > 0.02:
        out = rgb(out + 110 * st_, int(round(10 * st_))); out = zoom(out, 1 + 0.03 * st_)
    env = min(1.0, 0.5 * pb * g + 0.8 * min(p2, 1.2) + p1 + 0.6 * pr)
    out = bloom(out, 0.14 + 0.36 * env, (0.85, 0.95, 1.08))            # warm glow
    out = paper_grain(out, t)
    out = panel_slam(out, n)
    return np.clip(out, 0, 255).astype(np.uint8)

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
            if n in TEST: cv2.imwrite(f"{outp}_{n}.jpg", cv2.resize(frame(img, n), (960, 540)))
            if n > max(TEST): break
        else: wr.stdin.write(frame(img, n).tobytes())
        n += 1
    if wr: wr.stdin.close(); wr.wait()
    print("react v3 frames", n)
