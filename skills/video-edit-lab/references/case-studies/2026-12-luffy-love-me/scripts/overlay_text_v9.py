#!/usr/bin/env python3
"""LUFFY v2 text pass.
Voice line 2 (user's wording, placed on the voice syllable onsets): mixed-size kinetic lines (small connector
words, big key words that land on their own syllable), brush bands behind the key line, voice-reactive glow
and scale, older lines recede in depth, a light sweep on the gold words, letters shatter outward on the landing.
Outro: "MONKEY D. LUFFY" locks one letter per synth note, glow pulses with the synth; handle once.
Usage: python3 overlay_text_v2.py in.mp4 out.mp4 [--test n1,n2]"""
import sys, json, subprocess, numpy as np, cv2, scipy.signal as sg
sys.path.insert(0, "/home/claude/luffy/work")
from typo import Word, place, aff, compose_affine, boil
from PIL import Image, ImageDraw, ImageFont
W, H, FPS, TM = 1920, 1080, 60, 2.50
ROOT = "/home/claude/luffy"
FA = "/usr/share/fonts/truetype/google-fonts/ofl/archivoblack/ArchivoBlack-Regular.ttf"
FAN = "/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf"
FI = "/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf"
I2 = np.float32([[1, 0, 0], [0, 1, 0]])
WHITE, RED, GOLD, INK = (255, 255, 255, 255), (215, 30, 35, 255), (245, 180, 40, 255), (16, 14, 18, 255)

# ---- voice envelope (300-3000 Hz) mapped to edit time
def voice_env():
    SR = 24000
    y = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", f"{ROOT}/work/voice.mp3", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                                     stdout=subprocess.PIPE).stdout, np.float32)
    b, a = sg.butter(4, [300, 3000], "band", fs=SR); e = np.abs(sg.filtfilt(b, a, y))
    e = np.convolve(e, np.ones(480) / 480, "same")[::400]; e /= np.percentile(e, 99) + 1e-9     # 60 Hz
    tf = np.arange(len(e)) / 60.0
    def env(t):
        for off, a0, a1 in ((19.88, 4.76, 6.24), (25.40, 10.22, 12.70)):
            f = t - off
            if a0 <= f <= a1: return float(np.clip(np.interp(f, tf, e), 0, 1.2))
        return 0.0
    return env
VENV = voice_env()

def brush(canvas, cx, cy, w, h, prog, col, seed):
    if prog <= 0: return canvas
    r = np.random.default_rng(seed); n = 40; xs = np.linspace(-w / 2, -w / 2 + w * prog, n)
    top = [(cx + x + 30, cy - h / 2 + r.uniform(-12, 12) + x * 0.05) for x in xs]
    bot = [(cx + x - 30, cy + h / 2 + r.uniform(-12, 12) + x * 0.05) for x in xs[::-1]]
    cv2.fillPoly(canvas, [np.round(np.array(top + bot, np.float32) * 4).astype(np.int32)], col, cv2.LINE_AA, shift=2)
    for k in range(5):
        y = cy + r.uniform(-h / 2, h / 2); x1 = cx - w / 2 + w * prog
        cv2.line(canvas, (int(x1 - 160), int(y)), (int(x1 + r.uniform(10, 60)), int(y + 6)), col, int(r.uniform(3, 9)), cv2.LINE_AA)
    return canvas

class Line:
    """segments: (text, t_on, font, size, fill, ext, tokens) laid out left->right around (cx, cy)."""
    def __init__(self, segs, cx, cy, rot, band=None, seed=1):
        self.words = []; gap = 26
        tmp = [Word(tx, f, sz, 0, 0, ton, stag=0.028, rot=0, fill=fl, ext=ex, ext_len=10, seed=seed + i, tokens=tk)
               for i, (tx, ton, f, sz, fl, ex, tk) in enumerate(segs)]
        total = sum(w.w for w in tmp) + gap * (len(tmp) - 1); x = cx - total / 2
        cr, sr = np.cos(np.radians(rot)), np.sin(np.radians(rot))
        for i, (w, s) in enumerate(zip(tmp, segs)):
            wx = x + w.w / 2; dx = wx - cx
            w.cx, w.cy, w.rot = cx + dx * cr, cy - dx * sr + (s[3] - 100) * 0.12, rot
            self.words.append(w); x += w.w + gap
        self.t_on = min(s[1] for s in segs); self.cx, self.cy, self.total, self.band, self.seed = cx, cy, total, band, seed
        self.hmax = max(s[3] for s in segs)
    def draw(self, c, z, t, recede, ex, pulse):
        if t < self.t_on - 0.06: return c, z
        e = recede
        M = aff(self.cx, self.cy - 30 * e, 1 - 0.16 * e, 0, self.cx, self.cy)
        al = 1 - 0.42 * e
        if self.band is not None:
            col, key_t = self.band
            prog = np.clip((t - (key_t - 0.06)) / 0.10, 0, 1)
            if ex is not None: prog *= max(0, 1 - ex / 0.12)
            if prog > 0:
                lay = c.copy(); bx, by, _ = boil(t, self.seed + 70, 4, 0)
                lay = brush(lay, self.cx + bx, self.cy + by + 8 - 30 * e, self.total * 1.12 * (1 - 0.16 * e), self.hmax * 1.25 * (1 - 0.16 * e),
                            prog, col, int(t * 12) % 4 + self.seed)
                c = c * (1 - al) + lay * al
        for w in self.words:
            c = w.draw(c, t, M, alpha=al, ex=ex, pulse=pulse)
            z = w.draw(z, t, M, alpha=al, ex=ex, pulse=pulse)
        return c, z

def seg(tx, ton, size, fill, ext, font=FA, tokens=None): return (tx, ton, font, size, fill, ext, tokens)
# voice 2a: syllables 24.72 / 24.92 / 25.18 / 25.51 / 25.80 (edit); shatter on the swell landing 26.16
A_LINES = [
    Line([seg("I AM", 24.72, 70, WHITE, RED), seg("THE ONE", 24.92, 108, WHITE, RED)], 960, 610, -3, seed=11),
    Line([seg("WHO WILL", 25.18, 70, WHITE, RED), seg("BEAT", 25.51, 140, WHITE, RED, FAN)], 960, 750, 2, seed=21),
    Line([seg("YOU GUYS", 25.80, 165, WHITE, RED, FAN)], 960, 915, -2, band=((40, 30, 205), 25.80), seed=31),
]
A_EXIT = 26.2167                 # swell hit (music 23.7167)
# voice 2b: syllables 35.69 / 35.80 / 36.31 / 37.14 / 37.49 (edit); shatter on the climax 38.18
B_LINES = [
    Line([seg("AND", 35.69, 70, WHITE, GOLD), seg("BECOME", 35.80, 112, WHITE, GOLD)], 960, 610, 2, seed=41),
    Line([seg("THE", 36.31, 70, WHITE, GOLD), seg("KING", 36.31, 150, GOLD, INK, FAN)], 960, 750, -3, seed=51),
    Line([seg("OF", 37.14, 80, WHITE, GOLD), seg("PIRATES!", 37.49, 170, GOLD, INK, FAN)], 960, 920, -2, band=((18, 14, 16), 37.14), seed=61),
]
B_EXIT = 38.15                   # climax hit (music 35.65)

# outro title: one letter per synth note from music 50.42
ON = json.load(open(f"{ROOT}/map/onsets_mine.json"))
notes = sorted(set(round(t, 3) for t, s in ON["full"] + ON["low"] if t >= 50.40 and s > 0.4))
lock = []
for t in notes:
    if not lock or t - lock[-1] >= 0.10: lock.append(t)
TOK = list("MONKEY") + [" ", "D.", " "] + list("LUFFY")
letters = [i for i, tk in enumerate(TOK) if tk != " "]
times = [0.0] * len(TOK); li = 0
for i in letters:
    times[i] = (lock[li] if li < len(lock) else lock[-1] + 0.12 * (li - len(lock) + 1)) + TM; li += 1
for i, tk in enumerate(TOK):
    if tk == " ": times[i] = times[i - 1]
TITLE = Word("MONKEY D. LUFFY", FAN, 140, 960, 652, min(times), rot=-2, fill=WHITE, ext=RED, ext_len=12, seed=91, tokens=TOK, times=times, ticks=True)
SYN = [t + TM for t in notes]
T_FADE0, T_FADE1 = 55.60, 56.00
# ---- v8: audio drivers for the type (music beat grid + measured onsets)
_CU = json.load(open(f"{ROOT}/map/cues_master.json"))["cues"]
_ON = [(t + TM, min(s_, 1.4), tr) for t, s_, tr in _CU]
_BT = [2.8501 + k * 0.18631 * 4 + TM for k in range(-4, 70)]
def _pulse(evs, t, tau, win=0.4):
    return sum(w_ * np.exp(-(t - e) / tau) for e, w_ in evs if 0 <= t - e < win)
def type_fx(base, txt, t):
    """treat the freshly drawn words as a layer and move it with the music: beat scale pulse, onset jolt + red/gold edge split."""
    d = np.abs(txt - base).max(2); a = np.clip(d / 40.0, 0, 1)
    if a.max() == 0: return txt
    pb = _pulse([(b, 1.0) for b in _BT], t, 0.08); po = _pulse([(e, w_) for e, w_, tr in _ON if tr <= 2], t, 0.05, 0.3)
    p3 = _pulse([(e, w_) for e, w_, tr in _ON if tr == 3], t, 0.04, 0.2)
    ys, xs = np.nonzero(a > 0.3); c = (float(xs.mean()), float(ys.mean())) if len(xs) else (W / 2, H / 2)
    sc = 1 + 0.018 * pb + 0.022 * min(po, 1.2) + 0.008 * p3 + 0.01 * VENV(t)
    r = np.random.default_rng(int(t * 60)); j = 4 * min(po, 1.2)
    M = cv2.getRotationMatrix2D(c, r.uniform(-0.6, 0.6) * min(po, 1.0), sc); M[0, 2] += r.uniform(-j, j); M[1, 2] += r.uniform(-j, j)
    lay = cv2.warpAffine(txt, M, (W, H), borderMode=cv2.BORDER_REPLICATE); la = cv2.warpAffine(a, M, (W, H))
    sh = int(round(6 * min(po, 1.2) + 2 * p3))
    if sh:
        lr = np.roll(la, sh, 1)[..., None]; lg = np.roll(la, -sh, 1)[..., None]
        base = base + lr * (1 - la[..., None]) * np.float32([40, 40, 225]) * 0.55 + lg * (1 - la[..., None]) * np.float32([60, 190, 255]) * 0.45
    return base * (1 - la[..., None]) + lay * la[..., None]

TAG_ON, TAG_OFF = 54.85, 56.0          # stamped on the page after the title locks; held to the end fade
def hanko():
    """red seal with the handle knocked out (rough ink edges), as an alpha map 0..1."""
    f = ImageFont.truetype(FI, 62); txt = "@admeliodas"
    tw = int(sum(f.getlength(ch) for ch in txt) + 5 * len(txt)); w, h = tw + 76, 126
    im = Image.new("L", (w + 40, h + 40), 0); d = ImageDraw.Draw(im)
    d.rounded_rectangle((20, 20, 20 + w, 20 + h), radius=14, fill=255)
    d.rounded_rectangle((30, 30, 10 + w, 10 + h), radius=10, outline=0, width=3)
    x = 52
    for ch in txt: d.text((x, 46), ch, font=f, fill=0); x += f.getlength(ch) + 5
    a = np.array(im).astype(np.float32) / 255.0
    r = np.random.default_rng(7); n = cv2.GaussianBlur(r.random(a.shape).astype(np.float32), (0, 0), 1.2)
    a = a * np.clip((n - 0.06) * 4, 0.55, 1)                                   # light dry-ink texture (stays legible)
    return a
HANKO = hanko()
def tag_blend(c, t):
    """red hanko seal stamped onto the page: multiply blend (paper and ink show through), stamp-in with a slight overshoot."""
    dt = t - TAG_ON
    if dt < 0: return c
    sc = 1.0 + 0.35 * np.exp(-dt / 0.05); al = min(1.0, dt / 0.03)
    hh, ww = HANKO.shape
    M = cv2.getRotationMatrix2D((ww / 2, hh / 2), -5, sc); M[0, 2] += 1290 - ww / 2; M[1, 2] += 118 - hh / 2
    a = cv2.warpAffine(HANKO, M, (W, H))[..., None] * al
    red = np.float32([45, 40, 205]) / 255.0
    return c * (1 - a * (1 - red))                                              # multiply

# ---- v8 end card: on the last synth note the page closes into clean paper and only the tag stays (viewers see who made it)
T_CLOSE = 49.60 + TM                       # last synth note (edit 52.10); the music's fade starts here
_YY, _XX = np.mgrid[0:H, 0:W].astype(np.float32)
_NOISE = cv2.GaussianBlur(np.random.default_rng(11).random((H // 8, W // 8)).astype(np.float32), (0, 0), 1.5)
_NOISE = cv2.resize(_NOISE, (W, H))
_PAPER = np.float32([214, 230, 240])
_R = np.random.default_rng(5); _ANG = _R.uniform(0, 2 * np.pi, 14)
_SPL = [(np.cos(a_) * _R.uniform(520, 700), np.sin(a_) * _R.uniform(170, 300), _R.uniform(4, 12)) for a_ in _ANG]   # flecks thrown around the seal
def end_card(c, t):
    dt = t - T_CLOSE
    if dt < 0: return c
    cx, cy = W / 2, H / 2 - 10
    u = np.clip(dt / 0.24, 0, 1); e = 1 - (1 - u) ** 3
    r = e * 1300 + (_NOISE - 0.5) * 160 * (1 - u * 0.5)                                 # paper floods out from the centre, rough ink edge
    dist = np.hypot(_XX - cx, (_YY - cy) * 1.25)
    m = np.clip((r - dist) / 14, 0, 1)
    edge = np.clip(1 - np.abs(r - dist) / 18, 0, 1) * (1 - u)
    g = (np.random.default_rng(int(t * 12)).random((H // 3, W // 3)).astype(np.float32) - 0.5) * 10   # paper grain, 12 fps boil
    paper = _PAPER + cv2.resize(g, (W, H))[..., None] * 0.6 - (dist / 1400)[..., None] * 26        # soft vignette
    c = c * (1 - m[..., None]) + paper * m[..., None]
    c = c * (1 - 0.85 * edge[..., None]) + np.float32([22, 18, 20]) * 0.85 * edge[..., None]
    return c
T_SEAL = 48.05 + TM + 0.05                  # v9: stamped on the closing page on the outro's strongest synth note (edit 50.60)
P0, P1 = np.float32([1395, 150]), np.float32([W / 2, H / 2 - 10])
def seal(c, t):
    """the tag lives through the whole outro: stamps on the page, breathes on the synth, then glides + grows to centre as the page closes."""
    ds = t - T_SEAL
    if ds < 0: return c
    syn = min(1.0, sum(np.exp(-(t - s_) / 0.18) for s_ in SYN if 0 <= t - s_ < 0.8))
    v = np.clip((t - T_CLOSE) / 0.38, 0, 1); e = v * v * (3 - 2 * v)                  # glide to centre on the last synth note
    pos = P0 * (1 - e) + P1 * e + np.float32([0, -60]) * np.sin(np.pi * e)             # slight arc
    base = 1.25 * (1 - e) + 2.05 * e
    sc = base * (1 + 0.32 * np.exp(-ds / 0.05)) * (1 + 0.012 * syn) * (1 + 0.03 * min(max(t - T_CLOSE - 0.38, 0) / 3.2, 1)) * (1 + 0.06 * np.sin(np.pi * e))
    rot = -6 * (1 - e) - 4 * e + 1.5 * np.exp(-ds / 0.06)
    al = min(1.0, ds / 0.03); hh, ww = HANKO.shape
    def place(p_, s_, r_):
        M = cv2.getRotationMatrix2D((ww / 2, hh / 2), r_, s_); M[0, 2] += p_[0] - ww / 2; M[1, 2] += p_[1] - hh / 2
        return cv2.warpAffine(HANKO, M, (W, H))
    a = place(pos, sc, rot)
    if 0 < e < 1:                                                                         # motion trail while it travels
        dv = (P1 - P0) * 0.06
        a = np.maximum(a, 0.45 * place(pos - dv, sc * 0.985, rot)); a = np.maximum(a, 0.22 * place(pos - 2 * dv, sc * 0.97, rot))
    a = a[..., None] * al
    red = np.float32([45, 40, 205]) / 255.0
    c = c * (1 - a * (1 - red))                                                            # red ink multiplied (page ink shows through)
    if t < T_CLOSE:                                                                        # on the page: a cream knock-back so it reads on dark ink
        pass
    dl = t - T_CLOSE - 0.38
    if dl > 0:
        for (ox, oy, rad) in _SPL:
            k = min(1.0, dl / 0.04); cv2.circle(c, (int(P1[0] + ox * (1 + 0.15 * k)), int(P1[1] + oy * (1 + 0.15 * k))), int(rad), (40.5, 36, 184.5), -1, cv2.LINE_AA)
        if 1.0 < dl < 1.8:
            u = (dl - 1.0) / 0.8; band = np.exp(-(((_XX - (P1[0] - 700 + 1400 * u)) + (_YY - P1[1]) * 0.4) / 70) ** 2)
            c = c + (band * a[..., 0])[..., None] * 90
    return c
def glow_add(c, z, amt, col):
    sm = cv2.resize(z, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    gl = cv2.GaussianBlur(sm, (0, 0), 6) + cv2.GaussianBlur(sm, (0, 0), 16) * 0.8
    gl = (cv2.resize(gl.mean(2), (W, H)) / 255.0)[..., None]
    return c + gl * np.float32(col) * amt

def frame_fx(img, t):
    c = img.astype(np.float32); z = np.zeros_like(c)
    for lines, t0, t_exit, col in ((A_LINES, 24.66, A_EXIT, (60, 60, 255)), (B_LINES, 35.63, B_EXIT, (60, 190, 255))):
        if not (t0 <= t <= t_exit + 0.32): continue
        ex = (t - t_exit) if t >= t_exit else None
        pulse = VENV(t)
        recs = [float(np.clip((t - (lines[i + 1].t_on if i + 1 < len(lines) else 1e9)) / 0.08, 0, 1)) for i in range(len(lines))]
        dummy = np.zeros_like(c)
        for L, rec in zip(lines, recs): _, z = L.draw(dummy, z, t, rec, ex, pulse)       # pass 1: glow source
        c = glow_add(c, z, 0.45 + 0.8 * pulse, col)                                      # glow sits BEHIND the letters
        txt = c.copy()
        for L, rec in zip(lines, recs): txt, _ = L.draw(txt, dummy, t, rec, ex, pulse)   # pass 2: letters
        c = type_fx(c, txt, t)                                                             # v8: the words move with the music
        if lines is B_LINES and t < t_exit:         # light sweep across the gold words
            u = ((t - 36.31) % 0.9) / 0.9
            band = np.exp(-(((np.arange(W)[None, :] - (u * (W + 600) - 300)) + (np.arange(H)[:, None] - 800) * 0.5) / 60.0) ** 2)
            m = (z.mean(2) > 40).astype(np.float32)
            c = c + (band * m)[..., None] * 140
    if t >= T_CLOSE - 0.02: c = end_card(c, t)
    if t >= T_SEAL: c = seal(c, t)
    return np.clip(c, 0, 255).astype(np.uint8)

ACTIVE = lambda t: (24.66 <= t <= A_EXIT + 0.32) or (35.63 <= t <= B_EXIT + 0.32) or (t >= T_SEAL - 0.02)
if __name__ == "__main__":
    inp, out = sys.argv[1], sys.argv[2]
    TEST = [int(x) for x in sys.argv[sys.argv.index("--test") + 1].split(",")] if "--test" in sys.argv else None
    rd = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", inp, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
    wr = None if TEST else subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "15", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    n = 0
    while True:
        b = rd.stdout.read(W * H * 3)
        if len(b) < W * H * 3: break
        t = n / FPS; img = np.frombuffer(b, np.uint8).reshape(H, W, 3)
        if TEST:
            if n in TEST: cv2.imwrite(f"{out}_{n}.jpg", cv2.resize(frame_fx(img, t), (960, 540)))
            if n > max(TEST): break
        else: wr.stdin.write((frame_fx(img, t) if ACTIVE(t) else img).tobytes())
        n += 1
    if wr: wr.stdin.close(); wr.wait()
    print("text pass frames", n)
