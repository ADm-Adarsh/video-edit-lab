#!/usr/bin/env python3
"""LUFFY v7 life pass: music-driven camera + moving effects, run on react.mp4 before the text pass.
Layers (all amplitudes scale with the section gain so voice lines and the closing page stay calm):
  float   - handheld drift (incommensurate sines) + tiny roll: never fully still
  drift   - per-shot slow push in/out + pan, alternating per cut (screen direction flows)
  bounce  - down-and-spring on every beat; on 8ths in loud sections
  impact  - decaying 2D shake + roll kick on T1 (big) / T2 (small)
  blur    - motion blur on cut bridges (radial for zoom/punch, directional for push/whip) and on fast shake
  sweep   - gold light bar crossing the frame after each phrase hit (after the panel slam)
Usage: python3 life_pass_v7.py in.mp4 out.mp4 [--test n1,n2,...] [--range a,b] [--metrics]"""
import sys, json, subprocess, numpy as np, cv2
ROOT = "/home/claude/luffy"; W, H, FPS = 1920, 1080, 60
TM = 2.50; G0, ST = 2.8501, 0.18631
CU = json.load(open(f"{ROOT}/map/cues_master.json"))["cues"]
EDL = json.load(open(f"{ROOT}/work/edl_v6_motion.json"))
SECT = EDL["sections"]; SLOTS = EDL["slots"]
FINAL = 47.5667 + TM                     # final hit (edit 50.067); closing page after
BODY0 = 8.333
T1 = [t + TM for t, s, tr in CU if tr == 1 and t + TM >= BODY0 - 0.01]
T2 = [(t + TM, min(s, 1.4)) for t, s, tr in CU if tr == 2 and t + TM >= BODY0 - 0.01]
BEAT = [G0 + n * ST + TM for n in range(-16, 300, 4)]
EIGHT = [G0 + n * ST + TM for n in range(-16, 300, 2)]
PH = [t for t in T1 if 11.0 + TM < t < FINAL - 0.01]                        # phrase hits that get the panel slam
CUTS = [(s["t"], s.get("bridge") or {}) for s in SLOTS if BODY0 - 0.01 < s["t"] < FINAL + 0.01]
SYN = sorted(t + TM for t, s in json.load(open(f"{ROOT}/map/synth_notes.json")))

def gain(t):
    g = 1.0
    for s in SECT:
        if s["from"] <= t < s["to"]: g = s["gain"]
    return g
def last(evs, t):
    best = None
    for e in evs:
        if e <= t: best = e
        else: break
    return best

def camera(n):
    """returns dx, dy (px), rot (deg), scale, blur spec"""
    t = n / FPS
    if t < BODY0:                                            # intro: its own cue-driven motion; only a light float
        a = 0.45
        return (a * (7 * np.sin(2 * np.pi * 0.31 * t) + 4 * np.sin(2 * np.pi * 0.53 * t + 1)),
                a * (5 * np.sin(2 * np.pi * 0.27 * t + 2) + 3 * np.sin(2 * np.pi * 0.61 * t)),
                a * 0.25 * np.sin(2 * np.pi * 0.21 * t), 1.02, None)
    outro = t >= FINAL + 0.35
    g = 0.45 if outro else gain(t)
    e = 0.55 + 0.45 * g                                      # energy factor
    if outro: e = 0.5                                        # closing page: gentle float, keep the page border in frame
    # float
    dx = e * (9 * np.sin(2 * np.pi * 0.31 * t) + 5 * np.sin(2 * np.pi * 0.53 * t + 1.0) + 2.5 * np.sin(2 * np.pi * 1.7 * t))
    dy = e * (7 * np.sin(2 * np.pi * 0.27 * t + 2.0) + 4 * np.sin(2 * np.pi * 0.61 * t) + 2.0 * np.sin(2 * np.pi * 1.3 * t + 0.5))
    rot = e * (0.35 * np.sin(2 * np.pi * 0.21 * t) + 0.12 * np.sin(2 * np.pi * 0.77 * t + 1))
    sc = 1.02 if outro else 1.035
    # per-shot drift (body only)
    if not outro:
        idx = max(i for i, (c, _) in enumerate(CUTS) if c <= t + 1e-6) if any(c <= t + 1e-6 for c, _ in CUTS) else 0
        c0 = CUTS[idx][0]; c1 = CUTS[idx + 1][0] if idx + 1 < len(CUTS) else FINAL
        u = np.clip((t - c0) / max(c1 - c0, 0.2), 0, 1); u = u * u * (3 - 2 * u)
        sgn = 1 if idx % 2 == 0 else -1
        sc += 0.022 * g * (u if sgn > 0 else 1 - u)
        dx += sgn * 16 * g * (u - 0.5); dy += -sgn * 6 * g * (u - 0.5)
    # bounce on the groove
    if not outro:
        grid = EIGHT if g >= 0.85 else BEAT
        b = last(grid, t)
        if b is not None:
            x = t - b; amp = (9 if b in BEAT else 5) * g
            dy += amp * np.exp(-x / 0.07) * np.cos(2 * np.pi * x / 0.22)
            sc += 0.006 * g * np.exp(-x / 0.06)
    # impacts
    blur = None
    if not outro:
        b1 = last(T1, t)
        if b1 is not None and t - b1 < 0.45:
            x = t - b1; k = np.exp(-x / 0.11)
            dx += 16 * k * np.sin(2 * np.pi * 17 * x + 0.3); dy += 12 * k * np.sin(2 * np.pi * 13 * x + 1.9)
            rot += 1.1 * k * np.sin(2 * np.pi * 9 * x)
        for tt, s in T2:
            x = t - tt
            if 0 <= x < 0.25:
                k = np.exp(-x / 0.06) * s * g
                dx += 6 * k * np.sin(2 * np.pi * 19 * x + tt); dy += 5 * k * np.sin(2 * np.pi * 15 * x + 2 * tt)
    else:                                                    # closing page: breathe on synth notes, no shakes
        sn = last(SYN, t)
        if sn is not None: sc += 0.006 * np.exp(-(t - sn) / 0.25)
    # motion blur on cut bridges
    if not outro or t < FINAL + 0.1:
        for c, br in CUTS:
            dn = n - int(round(c * FPS))
            if -2 <= dn <= 3:
                kind = br.get("kind") or "punch"
                if kind == "none" and dn < 0: continue
                w_ = [0.45, 0.8, 1.0, 0.75, 0.45, 0.2][dn + 2]
                amp = float(br.get("amp", 0.15)) if kind in ("zoom", "punch") else 1.0
                if kind in ("zoom", "punch", "none"):
                    blur = ("radial", w_ * min(0.07, 0.035 + 0.2 * amp * 0.25))
                elif kind == "whip": blur = ("none",)               # the renderer's whip already smears; don't stack
                else:
                    d = br.get("dir", [1, 0]); d = d if isinstance(d, list) else [1, 0]
                    blur = ("dir", w_ * 46, (float(d[0]), float(d[1])))
                break
    return dx, dy, rot, sc, blur

YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
def warp(img, dx, dy, rot, sc):
    M = cv2.getRotationMatrix2D((W / 2, H / 2), rot, sc); M[0, 2] += dx; M[1, 2] += dy
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT101)
def radial_blur(img, s):
    acc = img.astype(np.float32); k = 6
    for i in range(1, k):
        acc += warp(img, 0, 0, 0, 1 + s * i / k).astype(np.float32)
    return acc / k
def dir_blur(img, L, d):
    L = int(max(3, L)); ker = np.zeros((L, L), np.float32); c = L // 2
    nx, ny = d; nn = np.hypot(nx, ny) or 1; nx, ny = nx / nn, ny / nn
    cv2.line(ker, (int(c - nx * c), int(c - ny * c)), (int(c + nx * c), int(c + ny * c)), 1.0, 1)
    return cv2.filter2D(img.astype(np.float32), -1, ker / ker.sum())
GOLD = np.float32([60, 190, 255])
def sweep(out, t):
    p = last(PH, t)
    if p is None: return out
    x = t - p - 5 / FPS                                      # after the 5-frame panel slam
    if not (0 <= x < 0.5): return out
    u = x / 0.5; pos = -0.3 + 1.6 * (u * u * (3 - 2 * u))       # eased left -> right
    d = (XX / W + 0.35 * YY / H) - pos
    band = np.exp(-(d / 0.07) ** 2) * np.sin(np.pi * u) * 0.32 * gain(t)
    return out + band[..., None] * GOLD

PREV = [None]
def frame(img, n):
    dx, dy, rot, sc, blur = camera(n)
    out = warp(img, dx, dy, rot, sc).astype(np.float32)
    if PREV[0] is not None:                                  # blur fast camera moves along their velocity
        vx, vy = dx - PREV[0][0], dy - PREV[0][1]; v = np.hypot(vx, vy)
        if v > 5 and blur is None: blur = ("dir", min(v * 1.2, 30), (vx, vy))
    PREV[0] = (dx, dy)
    if blur and blur[0] != "none":
        out = radial_blur(out, blur[1]) if blur[0] == "radial" else dir_blur(out, blur[1], blur[2])
    t = n / FPS
    if BODY0 <= t < FINAL: out = sweep(out, t)
    return np.clip(out, 0, 255).astype(np.uint8)

if __name__ == "__main__":
    inp, outp = sys.argv[1], sys.argv[2]
    TEST = [int(x) for x in sys.argv[sys.argv.index("--test") + 1].split(",")] if "--test" in sys.argv else None
    if "--metrics" in sys.argv:                              # camera path summary only
        P = np.array([camera(n)[:4] for n in range(3360)])
        sp = np.hypot(np.diff(P[:, 0]), np.diff(P[:, 1]))
        print("camera speed px/f: mean", round(sp.mean(), 2), "p95", round(np.percentile(sp, 95), 2), "max", round(sp.max(), 2))
        for a, b, lab in [(8.4, 14.2, "build"), (14.3, 24.7, "hook A"), (24.7, 26.2, "voice 2a"), (35.7, 38.1, "voice 2b"), (38.2, 50.0, "climax"), (50.5, 56, "closing page")]:
            s_ = sp[int(a * 60):int(b * 60)]; print(f"{lab:13s} mean {s_.mean():5.2f}  p95 {np.percentile(s_, 95):5.2f}  scale range {P[int(a*60):int(b*60),3].min():.3f}-{P[int(a*60):int(b*60),3].max():.3f}")
        sys.exit()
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
            elif n + 1 in TEST: camera(n); PREV[0] = camera(n)[:2]
            if n > max(TEST): break
        else: wr.stdin.write(frame(img, n).tobytes())
        n += 1
    if wr: wr.stdin.close(); wr.wait()
    print("life pass frames", n)
