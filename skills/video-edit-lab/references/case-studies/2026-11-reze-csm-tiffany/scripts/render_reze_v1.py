#!/usr/bin/env python3
"""Reze edit v1 renderer. Usage: python3 render_reze.py [--preview] [--test 10,200] [--range a,b] --out file.mp4"""
import argparse, json, os, subprocess, sys, time, numpy as np, cv2, scipy.signal as sg
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fx import *
from collections import deque
ap = argparse.ArgumentParser(); ap.add_argument("--preview", action="store_true"); ap.add_argument("--test", default=None)
ap.add_argument("--range", default=None); ap.add_argument("--out", default="reze_v1.mp4"); A = ap.parse_args()
FPS = 60; W, H = (960, 540) if A.preview else (1920, 1080); SC = W / 1920; DUR = 66.0; NF = int(DUR * FPS)
SRC = {"twix": "media/twix.mp4", "voice": "media/voice.mp4"}
LB = int(140 * SC)                                   # native Twixtor letterbox bar

# ---------------------------------------------------------------- shot list (song time)
X = []
def S(t, src, t0=0, sp=1.0, mode="fill", grade="teal_orange", flip=False, **k):
    X.append(dict(t=t, src=src, t0=t0, sp=sp, mode=mode, grade=grade, flip=flip, **k))
# hook: clip / black / clip / black on the mute gaps
S(0.0, "twix", 19.78, 1.0, "lb", "cold", exact=True)
S(0.533, "black", exact=True)
S(1.167, "twix", 68.85, 1.0, "lb", "cold", exact=True)
S(1.650, "black", exact=True)
# intro (letterboxed, warm, cut on the strongest melody accents)
S(2.305, "twix", 2.33, 0.86, "lb", "warm", exact=True, title=True)
S(4.83, "voice", 5.45, 1.0, "lb", "warm", xf=True)
S(7.57, "twix", 6.62, 1.0, "lb", "warm", xf=True)
S(10.231, "twix", 79.90, 0.8, "lb", "warm", xf=True)
S(13.925, "voice", 12.85, 1.0, "lb", "warm", xf=True)
S(15.717, "twix", 59.03, 1.0, "lb", "warm", xf=True)
S(17.536, "twix", 38.93, 1.0, "lb", "warm", xf=True)
S(19.164, "twix", 42.55, 1.0, "lb", "dusk", xf=True)
# countdown: black with flash frames on the hits, 3-2-1 on the three loudest pickups
S(21.65, "black", exact=True)
for (a, b, t0, num) in [(22.08, 22.40, 16.50, None), (22.62, 22.86, 13.10, None), (23.43, 23.58, 24.70, None), (23.69, 23.92, 23.30, None),
                        (24.20, 24.42, 31.00, "3"), (24.54, 24.78, 87.00, "2"), (25.05, 25.32, 9.60, "1")]:
    S(a, "twix", t0, 1.0, "fill", "contrast", exact=True, flash=True, num=num); S(b, "black", exact=True)
# drop 1 (full frame, cut on the felt pulse)
P1 = 25.836; pulse = 0.9091
d1 = [(23.22, 1.2, 0), (30.65, 1.2, 0), (4.62, 1.3, 0), (68.83, 1.0, 0), (71.02, 1.3, 0), (24.60, 1.2, 0), (10.00, 1.2, 0), (16.45, 1.2, 0),
      (77.30, 1.0, 0), (86.75, 1.2, 0), (5.20, 1.2, 1), (94.10, 1.2, 0), (32.30, 1.2, 1), (13.50, 1.2, 0), (34.30, 1.3, 0)]
for i, (t0, sp, fl) in enumerate(d1):
    S(25.80 if i == 0 else P1 + i * pulse, "twix", t0, sp, "fill", "contrast" if t0 == 37.12 else "teal_orange", bool(fl))
S(39.21, "twix", 69.75, 0.95, "fill")                          # kick roll
S(40.38, "twix", 20.30, 1.0, "fill", "cold")
S(40.80, "twix", 20.30 + 0.42, 0.0, "fill", "cold", freeze=True)   # stop: freeze + drain
# groove B (lighter, held bars)
S(41.45, "twix", 83.00, 1.0, "fill", "cold")
S(43.11, "twix", 65.20, 1.0, "fill", "cold")
S(44.93, "twix", 0.05, 1.0, "fill", "cold")
# riser -> pin pull ends on its flash at land 2
S(46.88, "twix", 47.25, 1.1, "fill", "cold", riser=True)
S(48.15, "twix", 45.95, 0.9, "fill", "teal_orange", riser=True)
# drop 2 (hardest)
P2 = 49.472
d2 = [(48.75, 1.2, 0), (4.62, 1.3, 1), (51.32, 1.2, 0), (31.50, 1.3, 0), (71.50, 1.3, 1), (23.22, 1.3, 1), (52.60, 1.3, 0), (68.83, 1.2, 1),
      (47.50, 1.0, 0), (49.90, 1.3, 1), (78.40, 1.2, 0)]
for i, (t0, sp, fl) in enumerate(d2):
    S(49.43 if i == 0 else P2 + i * pulse, "twix", t0, sp, "fill", "lift" if t0 in (37.50, 47.50) else "teal_orange", bool(fl))
S(59.47, "twix", 17.00, 1.2, "fill")
for (t, t0, fl) in [(59.64, 5.80, 0), (59.87, 53.50, 1), (60.12, 33.00, 0), (60.35, 23.90, 0), (60.58, 72.20, 0)]:
    S(t, "twix", t0, 1.3, "fill", "teal_orange", bool(fl))
S(61.29, "twix", 11.00, 1.3, "fill")
S(62.20, "twix", 50.60, 1.3, "fill"); S(62.65, "twix", 70.00, 1.3, "fill", flip=True); S(63.11, "twix", 5.90, 1.3, "fill")
S(63.55, "twix", 83.20, 0.6, "fill", "cold", end=True)

X.sort(key=lambda s: s["t"])
cf = lambda t, ex=False: int(round(t * FPS)) if ex else cut_frame(t, FPS)
starts = np.array([cf(s["t"], s.get("exact", False)) for s in X])
for i, s in enumerate(X):
    s["n0"] = int(starts[i]); s["n1"] = int(starts[i + 1]) if i + 1 < len(X) else NF; s["D"] = (s["n1"] - s["n0"]) / FPS
slot_of = lambda n: max(0, int(np.searchsorted(starts, n, side="right") - 1))

# ---------------------------------------------------------------- sections / gain
SEC = [(0, 2.3, "hook"), (2.3, 21.64, "intro"), (21.64, 25.78, "count"), (25.78, 40.79, "drop1"), (40.79, 41.43, "stop"),
       (41.43, 46.87, "groove"), (46.87, 49.41, "riser"), (49.41, 63.53, "drop2"), (63.53, 99, "end")]
G = dict(hook=0.5, intro=0.12, count=0.6, drop1=1.0, stop=0.0, groove=0.5, riser=0.4, drop2=1.3, end=0.15)
def sec(t):
    for a, b, k in SEC:
        if a <= t < b: return k
    return "end"
T = np.arange(NF) / FPS; SECN = [sec(t) for t in T]; GA = np.array([G[k] for k in SECN])

# ---------------------------------------------------------------- music envelopes + cues
EV = np.load("map_full/envelopes.npz"); env = lambda k: np.interp(T, EV["t"], EV[k])
BASS = np.clip(np.maximum(env("sub"), env("b808")), 0, 1.2); MEL = env("melody"); HAT = env("hats")
b = np.maximum(EV["b808"], EV["sub"]); o = np.maximum(0, np.diff(np.log(b + 1e-3), prepend=0)); pk, _ = sg.find_peaks(o, height=0.15, distance=8)
att = [(float(EV["t"][i]), float(b[i:i + 8].max())) for i in pk if b[i:i + 8].max() > 0.6]
att = [(t, v) for t, v in att if sec(t) in ("drop1", "groove", "drop2")]
gi = lambda t: G[sec(t)]
ZS = spring_track(NF, att, lambda v, t: 0.07 * min(v, 1.1) ** 1.6 * gi(t), fps=FPS)
ATT = decay_env(NF, [(t, v * gi(t)) for t, v in att], 3, FPS)
# strongest snare/clap hit inside each pulse (the busy phonk kit has no fixed backbeat)
SR = 48000
y = np.frombuffer(subprocess.run(["ffmpeg", "-loglevel", "error", "-i", "media/music.mp3", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], stdout=subprocess.PIPE).stdout, np.float32).copy()
bb, cc = sg.butter(4, [1500, 5000], "band", fs=SR); e = np.convolve(np.abs(sg.filtfilt(bb, cc, y)), np.ones(192) / 192, "same")[::48]
le = np.log(e + 1e-4); dS = np.convolve(np.maximum(0, np.diff(le, prepend=le[0])), np.ones(5) / 5, "same")
snares = []
for a0, a1, P in ((25.8, 40.75, P1), (41.45, 46.8, 41.29), (49.43, 63.5, P2)):
    k = 0
    while P + k * pulse < a1:
        w0 = P + k * pulse + 0.05; w1 = w0 + pulse - 0.1; seg = dS[int(w0 * 1000):int(w1 * 1000)]
        if len(seg) and seg.max() > np.percentile(dS[int(a0 * 1000):int(a1 * 1000)], 99.0): snares.append(round(w0 + np.argmax(seg) / 1000 - 0.012, 3))
        k += 1
PH = [25.80, 33.11, 49.43, 56.745, 63.55]                     # landings
RL = [41.45, 49.43, 56.745]                                    # zoom-through re-lands
shk = [(t, 34 * SC * gi(t), 0 if i % 2 else 180, 0.9 * gi(t)) for i, t in enumerate(snares)]
shk += [(p, 64 * SC, 90, 1.8) for p in PH] + [(41.213, 18 * SC, 0, 0.4), (41.45, 40 * SC, 180, 1.0)]
ROLLS = json.load(open("rolls.json"))["rolls"]
for r in ROLLS:
    for i, k in enumerate(r): shk.append((k, 24 * SC, 0 if i % 2 else 180, 1.4))
SX, SY, ROT = shake_track(NF, shk, FPS)
SNAP = decay_env(NF, [(t, gi(t)) for t in snares], 1.5, FPS)
KR = {}
for r in ROLLS:
    for i, k in enumerate(r):
        for j in range(4): KR[cut_frame(k, FPS) + j] = (i, j)
NEG = {}
for p in PH: NEG[cut_frame(p, FPS)] = True; NEG[cut_frame(p, FPS) + 1] = False
ECHO = {}
for p in PH:
    for j in range(24): ECHO[cut_frame(p, FPS) + j] = 0.95 * (1 - j / 24)
RELAND = {}
for p in RL:
    for j in range(16): RELAND[cut_frame(p, FPS) + j] = j
FLARE = np.zeros(NF)
def addfl(t, s, tau):
    for j in range(16):
        n = cut_frame(t, FPS) + j
        if n < NF: FLARE[n] = max(FLARE[n], s * np.exp(-j / tau))
for p in PH: addfl(p, 1.3, 7)
for t, v in att: addfl(t, 0.35 * gi(t), 3)
HTB = {cut_frame(p, FPS) + j: 0.45 * (1 - j / 10) for p in PH for j in range(10)}
SPL = set()
for p in PH: SPL |= set(range(cut_frame(p, FPS) + 2, cut_frame(p, FPS) + 7))
DIVES = [26.6, 34.0, 52.21, 58.48]
FALL = np.zeros(NF)
for t in DIVES:
    a, b2 = cut_frame(t, FPS), cut_frame(t + 0.42, FPS)
    for n in range(a, b2): FALL[n] = ((n - a) / (b2 - a)) ** 1.4
STROBE = {cut_frame(t, FPS) + j: j for t in (48.60, 48.86, 49.04, 49.17, 49.27, 49.34) for j in range(2)}
CHOP = {cf(t, True) + j: j for t in (0.0, 1.167) for j in range(14)}
SL = [speed_lines((H, W), 40 + i) for i in range(3)]
rn = np.random.RandomState(21); RX = np.convolve(rn.normal(0, 1, NF), np.ones(3) / 3, "same"); RY = np.convolve(rn.normal(0, 1, NF), np.ones(3) / 3, "same")

# ---------------------------------------------------------------- grades
def grade2(img, name):
    if name == "warm":
        f = cv2.LUT(img, LUTS["warm_faded"]).astype(np.float32); f = f * np.float32([0.94, 1.0, 1.06]) + 6; return np.clip(saturate(np.clip(f, 0, 255).astype(np.uint8), 0.95), 0, 255)
    if name == "dusk": return grade(img, "teal_orange")
    if name == "contrast":
        g = grade(img, "teal_orange").astype(np.float32); return np.clip((g - 128) * 1.35 + 128, 0, 255).astype(np.uint8)
    if name == "lift":
        g = grade(img, "teal_orange").astype(np.float32); return np.clip(g * 1.45 + 18, 0, 255).astype(np.uint8)
    if name == "cold": f = cv2.LUT(img, LUTS["cold"]); return saturate(f, 0.85)
    return grade(img, name)

# ---------------------------------------------------------------- sources
class Reader:
    def __init__(self, s):
        src = SRC[s["src"]]; self.fs = 60.0 if s["src"] == "twix" else 30.0
        L = max(s["D"] * max(s["sp"], 0.0), 0.0); self.max = int(np.ceil(L * self.fs)) + 2
        vf = f"crop=1422:800:249:140,scale={W}:{H}" if (s["mode"] == "fill" and s["src"] == "twix") else f"scale={W}:{H}"
        self.p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-ss", f"{s['t0']:.4f}", "-i", src, "-frames:v", str(self.max), "-vf", vf,
                                   "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
        self.buf = {}; self.next = 0; self.flip = s["flip"]
    def get(self, i):
        i = min(max(i, 0), self.max - 1)
        while self.next <= i:
            b = self.p.stdout.read(W * H * 3)
            if len(b) < W * H * 3: self.max = self.next; break
            fr = np.frombuffer(b, np.uint8).reshape(H, W, 3)
            self.buf[self.next] = fr[:, ::-1] if self.flip else fr
            for o_ in [x for x in self.buf if x < self.next - 4]: del self.buf[o_]
            self.next += 1
        if not self.buf: return np.zeros((H, W, 3), np.uint8)
        return self.buf[i] if i in self.buf else self.buf[max(self.buf)]
    def close(self):
        try: self.p.kill(); self.p.stdout.close()
        except Exception: pass
CAP = {}
def reader(k):
    if k not in CAP:
        CAP[k] = Reader(X[k])
        for o_ in [x for x in CAP if x < k - 1]: CAP[o_].close(); del CAP[o_]
    return CAP[k]
def source(k, n):
    s = X[k]; R = reader(k); fs = R.fs
    if s.get("riser"): n = n - (n - s["n0"]) % 5                   # 12 fps stutter in the riser
    tau = max(n - s["n0"], 0) / FPS; srel = tau * s["sp"]; f = srel * fs; i0 = int(f); a = f - i0
    A0 = R.get(i0); A1 = R.get(i0 + 1)
    img = flow_interp(A0, A1, a) if (0 < s["sp"] < 0.9 and 0.08 < a < 0.92) else (A0 if a < 0.5 else A1)
    img = grade2(img, s["grade"])
    if s["mode"] == "lb": img = img.copy(); img[:LB] = 0; img[-LB:] = 0
    return img, min(tau / max(s["D"], 1e-6), 1)

# ---------------------------------------------------------------- text
def text_mask(word, height, scale=1.0, alpha=1.0, cy=None, stretch=1.35, gap=0.12):
    boxes, tw = word_boxes(word, height, gap, stretch); F = np.zeros((H, W), np.float32)
    x0 = W / 2 - tw * scale / 2; cy = H / 2 if cy is None else cy
    for i, (a, b2) in enumerate(boxes):
        g = glyph(word[i], height, stretch); nh, nw = max(1, int(g.shape[0] * scale)), max(1, int(g.shape[1] * scale)); gg = cv2.resize(g, (nw, nh))
        xx, yy = int(x0 + a * scale), int(cy - nh / 2); xs, xe = max(xx, 0), min(xx + nw, W); ys, ye = max(yy, 0), min(yy + nh, H)
        if xe > xs and ye > ys: F[ys:ye, xs:xe] = np.maximum(F[ys:ye, xs:xe], gg[ys - yy:ye - yy, xs - xx:xe - xx] * alpha)
    return F
def diff_text(f, m, outline=(20, 110, 255), glow_amt=0.7):
    Fs = cv2.GaussianBlur(m, (0, 0), 0.8)[..., None]; out = f * (1 - Fs) + np.abs(255 - f) * Fs
    Fb = (m > 0.5).astype(np.uint8); O = (cv2.dilate(Fb, K(max(3, int(11 * SC)))).astype(np.float32) - Fb); O = cv2.GaussianBlur(O, (0, 0), 0.9) * m.max()
    gl = np.clip(cv2.GaussianBlur(O, (0, 0), 8 * SC) * glow_amt, 0, 1)[..., None]; out = 255 - (255 - out) * (1 - gl * np.float32([0.1, 0.45, 1.0]) * 0.7)
    return out * (1 - O[..., None]) + np.float32(outline) * O[..., None]
def solid_text(f, m, fill=(30, 30, 34), outline=(20, 110, 255), shadow=True, glow_amt=0.5):
    Fs = cv2.GaussianBlur(m, (0, 0), 0.8)[..., None]
    if shadow:
        sh = cv2.GaussianBlur(np.roll(np.roll(m, int(8 * SC), 0), int(8 * SC), 1), (0, 0), 6 * SC)[..., None]; f = f * (1 - 0.55 * sh)
    Fb = (m > 0.5).astype(np.uint8); O = (cv2.dilate(Fb, K(max(3, int(9 * SC)))).astype(np.float32) - Fb); O = cv2.GaussianBlur(O, (0, 0), 0.9) * m.max()
    gl = np.clip(cv2.GaussianBlur(O, (0, 0), 8 * SC) * glow_amt, 0, 1)[..., None]; f = 255 - (255 - f) * (1 - gl * np.float32([0.1, 0.45, 1.0]) * 0.7)
    f = f * (1 - Fs) + np.float32(fill) * Fs
    return f * (1 - O[..., None]) + np.float32(outline) * O[..., None]
TITLE_H = int(230 * SC)
def title_layer(f, t):
    if not (2.305 <= t < 4.80): return f
    locks = [2.55, 2.75, 2.95, 3.15]; out_k = min(max((t - 4.45) / 0.33, 0), 1)
    m = scramble_text((H, W), "REZE", t, locks, 2.305, TITLE_H, out_k)
    m = np.roll(m, int(H * 0.22), 0)                     # lower third, off her face
    return solid_text(f, m)

# ---------------------------------------------------------------- frame
hist = deque(maxlen=6); st = {"tx": 0, "ty": 0, "z": 1}
def render(n):
    t = n / FPS; k = slot_of(n); s = X[k]; g = GA[n]; sc_ = SECN[n]
    if s["src"] == "black":
        f = np.zeros((H, W, 3), np.float32)
        hist.append(f); return grain(f, n + 77, 3 * SC).astype(np.uint8)
    img, u = source(k, n); j0 = n - s["n0"]
    # intro cross-dissolve (10 frames, outgoing shot keeps pushing in)
    if s.get("xf") and j0 < 10:
        prv, _ = source(k - 1, n); a = ease_in_out((j0 + 1) / 11)
        img = cv2.addWeighted(prv, float(1 - a), img, float(a), 0)
    drain = 0.45 * FALL[n]
    if sc_ == "stop": drain = min(1.0, (n - cut_frame(40.80)) / 8)
    if sc_ == "riser": drain = 0.75 * min(max((t - 46.88) / 2.2, 0), 1)
    if sc_ == "end": drain = 0.3
    img = audio_grade(img, BASS[n], ATT[n], SNAP[n] * g, g, drain=drain)
    # geometry
    push = (0.05 if s["D"] >= 1.5 else 0.02) * u
    z = (1 + push) * (1 + ZS[n] + 0.012 * BASS[n] * g) * (1 - 0.02 * FALL[n])
    if n in RELAND: jj = RELAND[n]; z *= 1 + 0.28 * np.exp(-jj / 4) * np.cos(2 * np.pi * 4.5 * jj / 60)
    if n in CHOP: z *= 1 + 0.16 * spring(CHOP[n] / FPS, 4.5, 0.07)
    if s.get("flash"): z *= 1 + 0.10 * spring(j0 / FPS, 5, 0.07)
    if sc_ == "riser": z *= 1 + 0.22 * ((t - 46.88) / 2.54) ** 1.6
    if sc_ == "stop": z *= 1 + 0.04 * (t - 40.80) / 0.65
    if sc_ == "end": z *= 1 + 0.06 * (t - 63.55) / 2.4
    rum = 3.5 * SC * max(BASS[n] - 0.3, 0) * g; tx = SX[n] + rum * RX[n]; ty = SY[n] + rum * RY[n]; rot = ROT[n] + FALL[n]
    sp = float(np.clip(((0.5 + 5 * max(BASS[n] - 0.35, 0) / 0.65) * g + 90 * max(ZS[n], 0) + 3 * SNAP[n] + 10 * FALL[n]
                        + (14 * np.exp(-RELAND[n] / 4) if n in RELAND else 0) + (16 * np.exp(-CHOP[n] / 3) if n in CHOP else 0)
                        + (10 * np.exp(-j0 / 3) if s.get("flash") else 0)) * SC, 0, 24 * SC))
    img = transform_rgb_split(img, z, rot, tx, ty, sp)
    vx, vy, dz = tx - st["tx"], ty - st["ty"], z - st["z"]; st.update(tx=tx, ty=ty, z=z); vm = np.hypot(vx, vy)
    if vm > 2.5 * SC: img = directional_blur(img, min(vm * 0.45, 24 * SC), np.degrees(np.arctan2(vy, vx)))
    if abs(dz) > 0.004: img = zoom_blur(img, min(abs(dz) * 2.5, 0.05))
    if sc_ == "riser": img = zoom_blur(img, 0.045 * ((t - 46.88) / 2.54) ** 1.5)
    # one stylised frame effect
    if n in NEG: img = negative_frame(img, NEG[n])
    elif n in KR: i, jk = KR[n]; img = kick_roll_look(img, i, jk, 4000 + n)
    elif n in STROBE: img = strobe_bw(img, STROBE[n] == 1)
    f = img.astype(np.float32)
    if s.get("flash") and j0 < 2: f = np.clip(f * (2.2 - 0.6 * j0) + 40, 0, 255)
    if n in CHOP and CHOP[n] < 1: f = np.clip(f * 1.9 + 30, 0, 255)
    if n in ECHO and hist: f = echo(f, list(hist), ECHO[n])
    elif sc_ == "end" and hist: f = echo(f, list(hist), 0.55)
    hist.append(f.copy())
    f = glow(np.clip(f, 0, 255).astype(np.uint8), (0.07 + 0.38 * BASS[n] * g) + 3 * max(ZS[n], 0) + 0.15 * ATT[n] * g + (0.25 * MEL[n] if sc_ == "intro" else 0))
    if sc_ == "intro": f = screen(f, light_leak((H, W), t * 0.6, 0.10 + 0.10 * MEL[n]))
    fl = FLARE[n] + (0.22 * MEL[n] if sc_ == "intro" else 0)
    if fl > 0.03: px, py = brightest_point(f); f = lens_flare(f, px, py, fl * (0.7 + 0.5 * MEL[n]))
    if n in HTB: f = halftone_overlay(f, HTB[n], max(8, int(16 * SC)))
    if n in SPL: f = 255 - (255 - f) * (1 - SL[n % 3][..., None] * 0.75)
    # typography
    if s.get("title"): f = title_layer(f, t)
    if s.get("num"):
        m = text_mask(s["num"], int(520 * SC), 1 + 0.30 * spring(j0 / FPS, 5, 0.07), 1.0); f = solid_text(f, m, (40, 40, 235), (12, 12, 14), True, 0.0)
    nb = n - cut_frame(49.43)
    if 0 <= nb < 26:
        m = text_mask("BOOM", int(230 * SC), (1 + 0.22 * spring(nb / FPS, 5, 0.07)) * (1 + 0.003 * nb), 1 - max(nb - 16, 0) / 10); f = diff_text(f, m, (30, 60, 255), 0.9)
    if 64.0 <= t < 65.6:
        a = min((t - 64.0) / 0.35, 1) * min((65.6 - t) / 0.3, 1)
        m = text_mask("@ADMELIODAS", int(46 * SC), 1.0, a, cy=H * 0.80, stretch=1.2, gap=0.10)
        f = f * (1 - m[..., None]) + 245 * m[..., None]
    f = vignette(f, 0.30 + 0.12 * BASS[n] * g); f = grain(f, n + 77, (5.0 + 3 * min(HAT[n], 1) * g) * SC)
    # letterbox: native in intro/lb shots; snaps in on the stop; closes at the end
    if sc_ == "stop": f = letterbox(f, LB)
    if sc_ == "end": f = letterbox(f, int(LB * 1.25 * min(max((t - 63.65) / 1.2, 0), 1) ** 1.5))
    f = dust(np.clip(f, 0, 255).astype(np.uint8), n).astype(np.float32)
    if t >= 64.9: f = f * max(0, (65.9 - t) / 1.0) ** 1.3
    return np.clip(f, 0, 255).astype(np.uint8)

if __name__ == "__main__":
    if A.test:
        for x in A.test.split(","):
            n = int(x)
            for m_ in range(max(0, n - 7), n): render(m_)
            cv2.imwrite(f"test/t_{n:05d}.jpg", render(n)); print("wrote", n, flush=True)
        sys.exit()
    a, b2 = (0, NF) if not A.range else tuple(int(float(v) * FPS) for v in A.range.split(","))
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-ss", str(a / FPS), "-t", str((b2 - a) / FPS), "-i", "mix_v1.wav", "-map", "0:v", "-map", "1:a",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "23" if A.preview else "17", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", A.out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE); t0 = time.time()
    for n in range(max(0, a - 7), b2):
        fr = render(n)
        if n >= a: p.stdin.write(fr.tobytes())
        if n % 120 == 0: print(f"frame {n}/{b2} {time.time() - t0:.0f}s", flush=True)
    p.stdin.close(); p.wait(); print("done", time.time() - t0, flush=True)
