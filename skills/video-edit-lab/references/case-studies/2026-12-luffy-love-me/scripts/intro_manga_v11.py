#!/usr/bin/env python3
"""LUFFY intro: a 3-panel manga page (ink + halftone, red kept) that assembles on the voice line
"I am Monkey D. Luffy", then a suction zoom into panel 3 that colourises and lands full-frame on the
music start (edit 2.50 s), then holds the first music shot to edit 3.42 (music 0.92).
Usage: python3 intro_manga.py M.mp4 out_dir [--test 30,90,140,150,170]"""
import sys, json, os, subprocess, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

SRC, OUT = sys.argv[1], sys.argv[2]
TEST = [int(x) for x in sys.argv[sys.argv.index("--test") + 1].split(",")] if "--test" in sys.argv else None
W, H, FPS = 1920, 1080, 60
T_MUSIC = 2.50                 # music starts (edit time)
T_END = 500 / 60.0             # intro file ends at music 5.833 (chop 3 hit), frames 0..499
NF = int(round(T_END * FPS))
VSH = -0.094                   # v7: voice line 1 earlier; "Luffy" now ends naturally and decays into the 2.50 hit
W_IAM, W_MONKEY, W_D, W_LUFFY = 0.55 + VSH, 1.33 + VSH, 1.90 + VSH, 2.12 + VSH   # voice syllable onsets (edit time)
Z0 = 2.22                      # zoom start
W_KEY, T_PICK = 1.631 + VSH, 2.367      # voice syllable 'key' (file 2.437) and the music lead-in pickup (measured)
T_TITLE_OUT = 4.583            # LUFFY leaves on chop 1's cut-off (music 2.083)
PAPER = np.array([214, 230, 240], np.float32)  # cream (BGR)
INK = np.array([22, 18, 20], np.float32)
FA = "/usr/share/fonts/truetype/google-fonts/ofl/archivoblack/ArchivoBlack-Regular.ttf"
FAN = "/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf"
FJ = "/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc"

def read_range(t0, t1):
    p = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", f"{t0}", "-t", f"{t1 - t0}", "-i", SRC,
                        "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE).stdout
    return np.frombuffer(p, np.uint8).reshape(-1, H, W, 3)
P1F = read_range(1.0, 2.5); P2F = read_range(44.5, 46.0); P3F = read_range(9.5, 11.5)
def fr(arr, i): return arr[int(np.clip(i, 0, len(arr) - 1))]

# ---------- ink / halftone conversion (red kept) ----------
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
SP = 8.0
U = ((xx + yy) / 1.4142) / SP; V = ((xx - yy) / 1.4142) / SP
DOT = np.sqrt((U % 1 - 0.5) ** 2 + (V % 1 - 0.5) ** 2)
def ink(img, keep_red=False):
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    gb = cv2.GaussianBlur(g, (3, 3), 0)
    lines = cv2.adaptiveThreshold(gb, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, 17, 9) == 0
    dark = np.clip((200.0 - g) / 170.0, 0, 1)
    dots = DOT < 0.62 * np.sqrt(dark)
    k = (lines | dots | (g < 50)).astype(np.float32)
    k = cv2.GaussianBlur(k, (0, 0), 0.6)[..., None]
    out = PAPER * (1 - k) + INK * k
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    if not keep_red: return out
    red = (((hsv[..., 0] < 7) | (hsv[..., 0] > 168)) & (hsv[..., 1] > 150) & (hsv[..., 2] > 80)).astype(np.float32)
    red = cv2.GaussianBlur(red, (0, 0), 1.2)[..., None]
    out = out * (1 - red) + (img.astype(np.float32) * 0.35 + np.array([30, 30, 225.0]) * 0.65) * red
    return out

# ---------- layout (page coords) ----------
P1 = np.float32([(48, 44), (1000, 44), (930, 488), (48, 512)])
P2 = np.float32([(1030, 44), (1872, 44), (1872, 470), (960, 486)])
P3 = np.float32([(48, 544), (1872, 500), (1872, 1036), (48, 1036)])
C1, C2, C3 = P1.mean(0), P2.mean(0), P3.mean(0)

def poly_mask(poly, M):
    m = np.zeros((H, W), np.uint8)
    pts = cv2.transform(poly[None], M)[0]
    cv2.fillPoly(m, [np.round(pts * 4).astype(np.int32)], 255, cv2.LINE_AA, shift=2)
    return m.astype(np.float32) / 255.0, pts

# ---------- curves ----------
def sstep(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def recoil(dt, amp, tau=0.16, f=2.2):
    if dt < 0: return 0.0
    return amp * np.exp(-dt / tau) * np.cos(2 * np.pi * f * dt)
def suction(u): u = np.clip(u, 0, 1); return u ** 3.2      # accelerates into the cut, peak speed ON the cut

# ---------- text layers ----------
def text_rgba(word, font, size, fill, stroke, sw, shear=-0.22, shadow=None, glow=None, tracking=0):
    f = ImageFont.truetype(font, size)
    bb = f.getbbox(word, stroke_width=sw)
    pad = sw * 4 + 40
    w = bb[2] - bb[0] + pad * 2 + abs(int(shear * size)) + tracking * len(word); h = bb[3] - bb[1] + pad * 2
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    x0, y0 = pad - bb[0] + max(0, int(-shear * size * 0.5)), pad - bb[1]
    if shadow is not None:
        d.text((x0 + 10, y0 + 10), word, font=f, fill=shadow, stroke_width=sw, stroke_fill=shadow)
    d.text((x0, y0), word, font=f, fill=fill, stroke_width=sw, stroke_fill=stroke)
    a = np.array(im).astype(np.float32)
    if shear:
        Ms = np.float32([[1, shear, -shear * h * 0.5], [0, 1, 0]])
        a = cv2.warpAffine(a, Ms, (w, h), flags=cv2.INTER_CUBIC)
    a = a[..., [2, 1, 0, 3]]   # RGBA -> BGRA
    if glow is not None:
        al = cv2.GaussianBlur(a[..., 3], (0, 0), 18) / 255.0
        g = np.zeros_like(a); g[..., :3] = glow; g[..., 3] = np.clip(al * 255 * 1.4, 0, 255)
        a = over(g, a)
    return a
def over(bot, top):
    at = top[..., 3:4] / 255.0; ab = bot[..., 3:4] / 255.0
    ao = at + ab * (1 - at)
    c = (top[..., :3] * at + bot[..., :3] * ab * (1 - at)) / np.maximum(ao, 1e-6)
    return np.concatenate([c, ao * 255], -1)

T_IAM = text_rgba("I AM", FA, 120, (255, 255, 255, 255), (20, 18, 22, 255), 10, shadow=(200, 30, 30, 255))
T_MON = text_rgba("MONKEY", FA, 118, (255, 255, 255, 255), (20, 18, 22, 255), 10, shadow=(200, 30, 30, 255))
T_D = text_rgba("D.", FA, 150, (235, 40, 40, 255), (20, 18, 22, 255), 11, shadow=(20, 18, 22, 255))
T_LUF = text_rgba("LUFFY", FAN, 330, (255, 255, 255, 255), (16, 14, 18, 255), 16, shear=-0.16, shadow=(210, 25, 30, 255), glow=(30, 30, 230))
def kanji_rgba():
    f = ImageFont.truetype(FJ, 54); chars = "モンキー・D・ルフィ"
    im = Image.new("RGBA", (90, 64 * len(chars) + 30), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for i, ch in enumerate(chars):
        d.text((14, 10 + i * 64), ch, font=f, fill=(225, 35, 35, 255), stroke_width=3, stroke_fill=(255, 255, 255, 255))
    a = np.array(im).astype(np.float32); return a[..., [2, 1, 0, 3]]
T_KAN = kanji_rgba()

def place(canvas, layer, M, alpha=1.0):
    """warp a BGRA layer with affine M (layer px -> canvas px) and composite."""
    w = cv2.warpAffine(layer, M, (W, H), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))
    a = (w[..., 3:4] / 255.0) * alpha
    return canvas * (1 - a) + w[..., :3] * a

def aff(cx, cy, s, rot_deg, lx, ly):
    """layer point (lx,ly) -> canvas (cx,cy), scaled s, rotated."""
    M = cv2.getRotationMatrix2D((float(lx), float(ly)), rot_deg, s)
    M[0, 2] += cx - lx; M[1, 2] += cy - ly
    return M

# ===================== v2: flicker sources + kinetic typography =====================
A_SRC = os.path.join(os.path.dirname(SRC), "A.mp4")
def read_any(path, t0, dur):
    p = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", f"{t0}", "-t", f"{dur}", "-i", path,
                        "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE).stdout
    return np.frombuffer(p, np.uint8).reshape(-1, H, W, 3)
FLK_SRC1 = [("A", 57.0), ("M", 29.7), ("A", 106.5), ("M", 17.2), ("A", 50.6), ("A", 88.6), ("G", 3.3), ("M", 47.6),
            ("A", 97.6), ("A", 60.7), ("G", 72.1), ("M", 33.1), ("A", 32.0), ("G", 167.7), ("A", 53.7), ("M", 21.6)]
FLK_SRC2 = [("G", 62.5), ("G", 74.6), ("M", 5.7), ("A", 95.95), ("A", 103.0), ("G", 86.9), ("A", 81.6), ("G", 12.2),
            ("A", 92.55), ("M", 34.6), ("G", 170.7), ("A", 113.85), ("B", 1.1), ("A", 105.05), ("G", 26.8), ("M", 8.1)]
G_SRC = os.path.join(os.path.dirname(SRC), "G.mp4"); B_SRC = os.path.join(os.path.dirname(SRC), "B.mp4")
PATH = {"A": A_SRC, "M": SRC, "G": G_SRC, "B": B_SRC}
FLK1 = [read_any(PATH[s], t0, 0.15) for s, t0 in FLK_SRC1] + [P1F[::3][:9], P2F[::3][:9]]
FLK2 = [read_any(PATH[s], t0, 0.15) for s, t0 in FLK_SRC2] + [P1F[30::3][:9], P2F[30::3][:9]]
LOOK1 = ["colour", "colour", "ink", "colour", "duo", "colour", "colour", "ink", "colour", "duo"]
LOOK2 = ["colour", "ink", "colour", "duo", "colour", "colour", "ink", "colour", "duo", "colour", "colour"]
ACC1 = [0.050, 0.217, 0.650, 0.883, 1.100, 1.367, 2.000, 2.083]   # measured cues (cues_master.json), flicker 1
ACC2 = [2.850, 3.017, 3.133, 3.467, 3.700, 3.850, 4.000, 5.050]   # flicker 2 (2.85 = chop 2 hit)
CUT1, BACK1, CUT2, BACK2 = 2.083, 2.850, 5.050, 5.8333           # chop cut-offs -> fade -> music returns
G0, ST = 2.8501, 0.18631                                          # music grid (k = 1/4 beat)
def gridframes(a, b, div):
    n0 = int(np.floor((a - G0) / (ST / div))) - 1; out = []
    while True:
        t = G0 + n0 * ST / div; n0 += 1
        if t >= b: break
        if t >= a: out.append(int(round(t * FPS)))
    return out
CUES = [c for c in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "map", "cues_master.json")))["cues"] if c[0] < 5.9]
STR = {}                                   # swap frame -> (strength, tier)
def swaps(start_t, cut_t, end_t, acc=None):
    """v6 roulette = the chop's own rhythm: a fresh frame on every measured onset (the vocal chops are swung,
    9/24 onsets sit 4-5 f off a strict 1/16 grid), averaging ~1/16 note; a 1/32 burst (extra mid swap) after the
    strongest hits only; no swaps after the cut-off (the last frame plays on and fades with the decay)."""
    cs = [c for c in CUES if start_t - 0.02 <= c[0] <= cut_t + 0.01]
    fr_ = []; af = set()
    for t, s_, tr in cs:
        f = int(round(t * FPS)); fr_.append(f); STR[f] = (s_, tr)
        if tr <= 2: af.add(f)
    for t, s_, tr in cs:
        if tr <= 2 and abs(t - cut_t) > 0.02:                 # burst where the music bursts, never on a cut-off
            f0 = int(round(t * FPS)); f = int(round((t + ST / 2) * FPS))
            nxt = min([x for x in fr_ if x > f0], default=10 ** 6)
            if nxt - f >= 4: fr_.append(f); STR[f] = (0.3, 3)
    fr_ = sorted(set(x for x in fr_ if x >= 2))
    filled = []                                          # v8: no slow spots - split any gap > 9 f evenly (hits stay the anchors)
    for a_, b_ in zip(fr_, fr_[1:]):
        filled.append(a_); g_ = b_ - a_
        if g_ > 9:
            m_ = int(np.ceil(g_ / 8.0))
            for j in range(1, m_):
                f_ = a_ + int(round(g_ * j / m_)); filled.append(f_); STR.setdefault(f_, (0.22, 3))
    filled.append(fr_[-1])
    return filled, af
SW1, AF1 = swaps(0.0, CUT1, BACK1 - 0.15)
SW2, AF2 = swaps(2.85, CUT2, BACK2 - 0.15)
print("roulette swaps flicker1", [round(x / FPS, 3) for x in SW1]); print("roulette swaps flicker2", [round(x / FPS, 3) for x in SW2])
# music loudness (60 fps) -> fade-to-black gain that follows the real decay into each gap
def _rms():
    SR_ = 48000
    y_ = np.frombuffer(subprocess.run(["ffmpeg", "-loglevel", "error", "-i", os.path.join(os.path.dirname(SRC), "music.wav"), "-ac", "1", "-ar", str(SR_),
                                       "-f", "f32le", "-"], stdout=subprocess.PIPE).stdout, np.float32)
    n_ = SR_ // FPS; F_ = len(y_) // n_
    return 20 * np.log10(np.sqrt((y_[:F_ * n_].reshape(F_, n_) ** 2).mean(1)) + 1e-9)
RMS = _rms()
def fade_gain(mt):
    for c_, b_ in ((CUT1, BACK1), (CUT2, BACK2)):
        if c_ <= mt < b_:
            ref = RMS[int(round(c_ * FPS)) - 2]; floor = -44.0
            v = RMS[min(len(RMS) - 1, int(round(mt * FPS)))]
            return float(np.clip((v - floor) / (ref - floor), 0, 1) ** 1.6)
    return 1.0
def flk_state(mf):
    """music frame -> (kind, img_idx, k, local, look, acc)"""
    for SW, AF, FL, LK, blk in ((SW1, AF1, FLK1, LOOK1, 1), (SW2, AF2, FLK2, LOOK2, 2)):
        if SW[0] <= mf < (int(round((BACK1 - 0.15) * FPS)) if blk == 1 else int(round((BACK2 - 0.15) * FPS))):
            k = int(np.searchsorted(SW, mf, side="right") - 1); local = mf - SW[k]
            ci = (k * 7 + blk) % len(FL)
            look = LK[k % len(LK)]
            acc = SW[k] in AF
            tr_ = STR.get(SW[k], (0.3, 3))[1]
            if local == 0 and tr_ == 1: look = "neg"          # the big hit: negative flash
            elif tr_ == 2: look = "duo"                        # strong hits: red / gold duotone stamp
            return blk, FL[ci], k, local, look, acc
    return None

def place(canvas, layer, M, alpha=1.0):
    """composite a BGRA layer with affine M, warping only the destination bbox (fast)."""
    h, w = layer.shape[:2]
    c = cv2.transform(np.float32([[[0, 0], [w, 0], [0, h], [w, h]]]), M)[0]
    x0, y0 = max(0, int(c[:, 0].min()) - 2), max(0, int(c[:, 1].min()) - 2)
    x1, y1 = min(W, int(c[:, 0].max()) + 3), min(H, int(c[:, 1].max()) + 3)
    if x1 <= x0 or y1 <= y0 or alpha <= 0: return canvas
    M2 = M.copy(); M2[0, 2] -= x0; M2[1, 2] -= y0
    wl = cv2.warpAffine(layer, M2, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))
    a = (wl[..., 3:4] / 255.0) * alpha
    roi = canvas[y0:y1, x0:x1]
    canvas[y0:y1, x0:x1] = roi * (1 - a) + wl[..., :3] * a
    return canvas

def letter_tiles(ch, font, size, fill, stroke, sw, shear, ext_col, ext_len):
    """one letter: main tile + a version with a 3D extrusion (stacked shadow) baked in."""
    f = ImageFont.truetype(font, size)
    bb = f.getbbox(ch, stroke_width=sw); pad = sw + ext_len + 24
    w = bb[2] - bb[0] + pad * 2 + int(abs(shear) * size); h = bb[3] - bb[1] + pad * 2
    def mk(with_ext):
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        x0, y0 = pad - bb[0] + int(abs(shear) * size * 0.5), pad - bb[1]
        if with_ext:
            for k in range(ext_len, 0, -1):
                d.text((x0 + k, y0 + k), ch, font=f, fill=ext_col, stroke_width=sw, stroke_fill=(15, 12, 16, 255))
        d.text((x0, y0), ch, font=f, fill=fill, stroke_width=sw, stroke_fill=stroke)
        a = np.array(im).astype(np.float32)
        if shear:
            a = cv2.warpAffine(a, np.float32([[1, shear, -shear * h * 0.5], [0, 1, 0]]), (w, h), flags=cv2.INTER_CUBIC)
        return np.ascontiguousarray(a[..., [2, 1, 0, 3]])
    return mk(False), mk(True), f.getlength(ch) + sw * 0.6

def tint(tile, bgr, a=0.55):
    t = tile.copy(); t[..., :3] = bgr; t[..., 3] *= a; return t

def boil(t, seed, px=2.5, deg=1.2):
    """stepped hand-drawn jitter at 12 fps."""
    r = np.random.default_rng(int(t * 12) * 131 + seed)
    return r.uniform(-px, px), r.uniform(-px, px), r.uniform(-deg, deg)

def impact_ticks(canvas, cx, cy, d, rad, col=(20, 18, 22)):
    """manga impact marks radiating from a stamped word."""
    if d < 0 or d > 0.2: return canvas
    u = d / 0.2
    for k in range(10):
        ang = k * 2 * np.pi / 10 + 0.3
        r0 = rad * (0.9 + 0.5 * u); r1 = r0 + 70 * (1 - u) + 10
        p0 = (int(cx + np.cos(ang) * r0 * 1.6), int(cy + np.sin(ang) * r0))
        p1 = (int(cx + np.cos(ang) * r1 * 1.6), int(cy + np.sin(ang) * r1))
        cv2.line(canvas, p0, p1, (255, 255, 255), int(14 * (1 - u)) + 4, cv2.LINE_AA)
        cv2.line(canvas, p0, p1, col, int(8 * (1 - u)) + 2, cv2.LINE_AA)
    return canvas

class Word:
    """letters slam in one by one (spring scale + drop + spin), 3D extrusion grows in,
    RGB ghosts on entry, stepped boil while held, impact ticks on the stamp."""
    def __init__(self, text, font, size, cx, cy, t_on, stag=0.028, rot=0, fill=(255, 255, 255, 255),
                 stroke=(20, 18, 22, 255), sw=9, shear=-0.2, ext=(205, 30, 32, 255), ext_len=10, ticks=True, seed=1, tokens=None):
        text = tokens or list(text)
        self.L = [letter_tiles(c, font, size, fill, stroke, sw, shear, ext, ext_len) if c != " " else None for c in text]
        adv = [l[2] if l else size * 0.32 for l in self.L]
        tot = sum(adv); x = -tot / 2; self.off = []
        for a in adv: self.off.append(x + a / 2); x += a
        self.cx, self.cy, self.t_on, self.stag, self.rot, self.ticks, self.seed = cx, cy, t_on, stag, rot, ticks, seed
        self.rad = tot * 0.32
        self.r0 = np.random.default_rng(seed).uniform(-14, 14, len(text))
    def draw(self, canvas, t, Mcam):
        if t < self.t_on: return canvas
        if self.ticks:
            c = cv2.transform(np.float32([[[self.cx, self.cy]]]), Mcam)[0, 0]
            canvas = impact_ticks(canvas, c[0], c[1], t - self.t_on, self.rad)
        cr, sr = np.cos(np.radians(self.rot)), np.sin(np.radians(self.rot))
        for i, l in enumerate(self.L):
            if l is None: continue
            d = t - (self.t_on + i * self.stag)
            if d < 0: continue
            main, extr, _ = l
            sc = 1 + 1.3 * np.exp(-d / 0.04) - 0.10 * np.exp(-d / 0.09) * np.sin(2 * np.pi * 6 * d)
            dy = -80 * np.exp(-d / 0.045)
            bx, by, bd = boil(t, self.seed * 31 + i)
            rot = self.rot + self.r0[i] * np.exp(-d / 0.06) + bd
            lx, ly = self.off[i] * cr, self.off[i] * sr
            Ml = aff(self.cx + lx + bx, self.cy + ly + dy + by, sc, -rot, main.shape[1] / 2, main.shape[0] / 2)
            M = compose_affine(Mcam, Ml)
            al = min(1.0, d / 0.025)
            g = 14 * np.exp(-d / 0.05)
            if g > 1:
                canvas = place(canvas, tint(main, (255, 230, 40)), compose_affine(np.float32([[1, 0, -g], [0, 1, 0]]), M), al)
                canvas = place(canvas, tint(main, (40, 40, 255)), compose_affine(np.float32([[1, 0, g], [0, 1, 0]]), M), al)
            canvas = place(canvas, extr if d > 0.05 else main, M, al)
        return canvas

PAGE_WORDS = [
    Word("I AM", FA, 140, 330, 395, W_IAM, stag=0.05, rot=4, seed=2),
    Word("MONKEY", FA, 128, 1350, 170, W_MONKEY, stag=0.035, rot=-3, seed=3),
    Word("D.", FA, 175, 1705, 375, W_D, stag=0.05, rot=-6, fill=(235, 40, 40, 255), ext=(20, 18, 22, 255), seed=4, tokens=["D."]),
]

# ---- LUFFY title: brush swoosh + letters + speed burst; colour flips with the flicker ----
LUF_SETS = [
    [letter_tiles(c, FAN, 330, (255, 255, 255, 255), (16, 14, 18, 255), 16, -0.16, (210, 25, 30, 255), 14) for c in "LUFFY"],
    [letter_tiles(c, FAN, 330, (16, 14, 18, 255), (255, 255, 255, 255), 16, -0.16, (210, 25, 30, 255), 14) for c in "LUFFY"],
    [letter_tiles(c, FAN, 330, (230, 30, 35, 255), (255, 255, 255, 255), 16, -0.16, (16, 14, 18, 255), 14) for c in "LUFFY"],
]
_adv = [l[2] for l in LUF_SETS[0]]; _x = -sum(_adv) / 2; LUF_OFF = []
for a_ in _adv: LUF_OFF.append(_x + a_ / 2); _x += a_
LUF_W = sum(_adv)
LUF_R0 = np.random.default_rng(9).uniform(-18, 18, 5)

def brush(canvas, cx, cy, w, h, prog, col, seed):
    """rough red brush stroke behind the title, wiping left -> right."""
    if prog <= 0: return canvas
    r = np.random.default_rng(seed)
    n = 40; xs = np.linspace(-w / 2, -w / 2 + w * prog, n)
    top = [(cx + x + 30, cy - h / 2 + r.uniform(-14, 14) + x * 0.06) for x in xs]
    bot = [(cx + x - 30, cy + h / 2 + r.uniform(-14, 14) + x * 0.06) for x in xs[::-1]]
    pts = np.array(top + bot, np.float32)
    cv2.fillPoly(canvas, [np.round(pts * 4).astype(np.int32)], col, cv2.LINE_AA, shift=2)
    for k in range(5):   # dry-brush streaks at the head
        y = cy + r.uniform(-h / 2, h / 2); x1 = cx - w / 2 + w * prog
        cv2.line(canvas, (int(x1 - 160), int(y)), (int(x1 + r.uniform(10, 60)), int(y + 6)), col, int(r.uniform(3, 9)), cv2.LINE_AA)
    return canvas

def speed_burst(canvas, cx, cy, t, amt):
    if amt <= 0: return canvas
    r = np.random.default_rng(int(t * 30))   # re-drawn at 30 fps
    lay = np.zeros((H, W), np.float32)
    for k in range(70):
        ang = r.uniform(0, 2 * np.pi); r0 = r.uniform(380, 560); r1 = r0 + r.uniform(300, 1200)
        cv2.line(lay, (int(cx + np.cos(ang) * r0), int(cy + np.sin(ang) * r0 * 0.7)),
                 (int(cx + np.cos(ang) * r1), int(cy + np.sin(ang) * r1 * 0.7)), 1.0, int(r.uniform(2, 7)), cv2.LINE_AA)
    a = (lay * amt)[..., None]
    return canvas * (1 - a) + 255 * a

def luffy_title(canvas, t):
    e = suction((t - Z0) / (T_MUSIC - Z0)) if t >= Z0 else 0.0
    e = 1.0 if t >= T_MUSIC else e
    Mcam0, _ = camera(min(t, Z0))
    p0 = cv2.transform(np.float32([[[960, 840]]]), Mcam0)[0, 0]
    cx = p0[0] * (1 - e) + W * 0.5 * e; cy = p0[1] * (1 - e) + H * 0.78 * e
    base = 0.80 * (1 + 0.16 * e)
    if t >= T_MUSIC: base *= 1 + 0.10 * np.exp(-(t - T_MUSIC) / 0.08)
    mf = int(round((t - T_MUSIC) * FPS)); st_ = flk_state(mf) if mf >= 2 else None
    if t >= T_TITLE_OUT + 0.10: return canvas
    k = st_[2] if (st_ and st_[0] == 1) else -1; loc_f = st_[3] if st_ else 0
    set_i = 0 if k < 0 else [0, 1, 0, 2][k % 4]
    out_u = np.clip((t - T_TITLE_OUT) / 0.10, 0, 1)
    # speed burst + brush behind
    if t >= T_MUSIC: canvas = speed_burst(canvas, cx, cy, t, 0.35 * (1 - out_u) * (1 - np.clip((t - 4.4) / 0.3, 0, 1) * 0))
    bcol = (35, 30, 215) if set_i != 2 else (20, 18, 22)
    bx, by, _ = boil(t, 77, 4, 0)
    bw = LUF_W * base * 1.30 * (1 - 0.6 * out_u)
    canvas = brush(canvas, cx + bx, cy + by + 10, bw, 235 * base, sstep((t - (W_LUFFY - 0.05)) / 0.10), bcol, int(t * 12) % 4 + 5)
    for i, l in enumerate(LUF_SETS[set_i]):
        d = t - (W_LUFFY + i * 0.022)
        if d < 0: continue
        main, extr, _ = l
        sc = base * (1 + 1.4 * np.exp(-d / 0.04) - 0.12 * np.exp(-d / 0.09) * np.sin(2 * np.pi * 6 * d))
        jx, jy, jd = boil(t, 50 + i, 3.5, 1.6)
        if k >= 0:   # swap kick: letters jump on every flicker swap
            loc = loc_f / FPS
            rr = np.random.default_rng(k * 7 + i); jx += rr.uniform(-10, 10) * np.exp(-loc / 0.03); jy += rr.uniform(-8, 8) * np.exp(-loc / 0.03)
        dy = -90 * np.exp(-d / 0.045)
        x = cx + LUF_OFF[i] * base * (1 + 1.5 * out_u) + jx
        rot = LUF_R0[i] * np.exp(-d / 0.06) + jd - 2 * (1 - e)
        Ml = aff(x, cy + dy + jy, sc, -rot, main.shape[1] / 2, main.shape[0] / 2)
        if out_u > 0:
            Ml = compose_affine(np.float32([[1 + 0.8 * out_u, 0, -0.8 * out_u * cx], [0, 1 - 0.8 * out_u, 0.8 * out_u * cy]]), Ml)
        al = min(1.0, d / 0.025) * (1 - out_u)
        g = 16 * np.exp(-d / 0.05) + (10 * np.exp(-loc_f / 2.0) if k >= 0 else 0)
        if g > 1:
            canvas = place(canvas, tint(main, (255, 230, 40)), compose_affine(np.float32([[1, 0, -g], [0, 1, 0]]), Ml), al)
            canvas = place(canvas, tint(main, (40, 40, 255)), compose_affine(np.float32([[1, 0, g], [0, 1, 0]]), Ml), al)
        canvas = place(canvas, extr if d > 0.05 else main, Ml, al)
    return canvas

def paper_bg(t):
    rng = np.random.default_rng(int(t * 30))   # paper grain changes at 30 fps (hand feel)
    n = rng.normal(0, 4, (H // 4, W // 4)).astype(np.float32)
    n = cv2.resize(n, (W, H))[..., None]
    return np.broadcast_to(PAPER, (H, W, 3)) + n

def camera(t):
    """page camera (page px -> canvas px)."""
    s = 1.0 + 0.10 * np.exp(-t / 0.12) * (t < 0.6)          # open: settles from 1.10
    s += 0.035 * sstep(t / 2.2)                               # slow push across the line
    s += recoil(t - W_IAM, 0.025) + recoil(t - W_MONKEY, 0.022) + recoil(t - W_D, 0.012) + recoil(t - W_LUFFY, 0.04)
    s += recoil(t - W_KEY, 0.02) + recoil(t - T_PICK, 0.03)       # 'Mon-KEY' syllable + music pickup before the hit
    rot = -0.7 * sstep(t / 2.2)
    sx = recoil(t - W_LUFFY, 9, 0.09, 7) + recoil(t - W_IAM, 4, 0.08, 7)
    sy = recoil(t - W_LUFFY, 6, 0.09, 6) + recoil(t - W_MONKEY, 4, 0.08, 7)
    cx, cy, px, py = W / 2 + sx, H / 2 + sy, W / 2, H / 2
    if t >= Z0:   # suction zoom into panel 3
        e = suction((t - Z0) / (T_MUSIC - Z0))
        s = s + (2.30 - s) * e; rot = rot * (1 - e)
        px, py = (W / 2) * (1 - e) + C3[0] * e, (H / 2) * (1 - e) + (C3[1] + 10) * e
    return aff(cx, cy, s, rot, px, py), s

def content_M_page(poly_center, t_in, t, oy=0):
    """content (full frame) drawn inside a panel: scale so it covers the panel, slight pop-in scale."""
    k = 0.97 + 0.16 * np.exp(-max(0, t - t_in) / 0.07)
    return aff(poly_center[0], poly_center[1] + oy, k, 0, W / 2, H / 2)

def compose_affine(A, B):  # A after B (2x3)
    A3 = np.vstack([A, [0, 0, 1]]); B3 = np.vstack([B, [0, 0, 1]]); return (A3 @ B3)[:2]

def wipe_alpha(mask_pts, t_in, t, dur=0.09):
    """diagonal ink wipe-in of a panel's content."""
    u = np.clip((t - t_in) / dur, 0, 1)
    if u >= 1: return 1.0
    x0, y0 = mask_pts[:, 0].min(), mask_pts[:, 1].min(); x1, y1 = mask_pts[:, 0].max(), mask_pts[:, 1].max()
    d = ((xx - x0) / max(1, x1 - x0) + (yy - y0) / max(1, y1 - y0)) / 2.0
    return np.clip((u * 1.25 - d) / 0.08, 0, 1)


# ---- v9: smaller, full-body manga Luffy (M.mp4 27.4 s, grabCut + traced leg hints, refined at full res) in front of
# the roulette: ~60 % frame height, right of centre, so the swapping backgrounds stay readable
_CUT = cv2.imread(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "build", "v8", "luffy_manga_full.png"), cv2.IMREAD_UNCHANGED).astype(np.float32)
_CA = _CUT[..., 3] / 255.0; _CH, _CW = _CA.shape
_bin = (_CA > 0.5).astype(np.uint8)
_PAPA = cv2.GaussianBlur(cv2.dilate(_bin, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25))).astype(np.float32), (0, 0), 1.2)
_OUTA = np.clip(cv2.GaussianBlur(cv2.dilate(_bin, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 41))).astype(np.float32), (0, 0), 2.0) - _PAPA, 0, 1)
_STK = np.dstack([_CUT[..., :3] * _CA[..., None] + np.float32([214, 230, 240]) * (1 - _CA[..., None]), _PAPA])
_SHA = cv2.GaussianBlur(_PAPA, (0, 0), 12)
_EDGE_IN = np.clip(_bin.astype(np.float32) - cv2.erode(_bin, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))).astype(np.float32), 0, 1)
_EDGE_IN = cv2.GaussianBlur(_EDGE_IN, (0, 0), 2.0)
_RIM = np.clip(cv2.dilate(_bin, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))).astype(np.float32) - _bin, 0, 1)
def cutout_layer(img, dt, blk, lt, kick, rng):
    """v10: Luffy composited INTO the roulette, centred just behind the LUFFY title (the title is drawn later, on top):
    colour cutout, white-blue inner edge light + red outer glow (like the M16 flying cutout), no paper border / shadow.
    Slams in on the first hit, punches + glows on every swap, bobs on the beat."""
    db = dt - SW1[0] / FPS
    sc = 0.70 * (1 + 0.22 * np.exp(-db / 0.06)) * (1 + 0.035 * db / 2.1) * (1 + 0.45 * kick * np.exp(-lt / 0.05))
    cx = 960 + rng.uniform(-6, 6) * np.exp(-lt / 0.05)
    cy = 470 + 90 * np.exp(-db / 0.06) + 5 * np.sin(2 * np.pi * dt / 0.745) + rng.uniform(-5, 5) * np.exp(-lt / 0.05)
    rot = 2.0 + rng.uniform(-1.2, 1.2) * np.exp(-lt / 0.08)
    M = cv2.getRotationMatrix2D((_CW / 2, _CH / 2), rot, sc); M[0, 2] += cx - _CW / 2; M[1, 2] += cy - _CH / 2
    w = lambda a_: cv2.warpAffine(a_, M, (W, H), flags=cv2.INTER_LINEAR, borderValue=0)
    ca = w(_CA); rim = w(_RIM); ein = w(_EDGE_IN)
    col = cv2.warpAffine(_CUT[..., :3], M, (W, H), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0))
    pulse = 0.6 + 0.4 * np.exp(-lt / 0.08)
    red = np.float32([45, 45, 240]); ice = np.float32([255, 235, 200])
    outer = cv2.GaussianBlur(rim, (0, 0), 14) * 1.6 + cv2.GaussianBlur(rim, (0, 0), 5) * 0.8      # red outer glow
    img = img + np.clip(outer, 0, 1.2)[..., None] * red * 0.85 * pulse
    img = img * (1 - ca[..., None]) + col * ca[..., None]                                         # the character
    img = img + (ein * ca)[..., None] * ice * 0.55 * pulse                                        # white-blue inner edge light
    img = img + cv2.GaussianBlur(rim, (0, 0), 2.5)[..., None] * ice * 0.6 * pulse                 # thin bright rim
    return img

def render(n):
    t = n / FPS
    if t >= T_MUSIC:      # music running: strip lands -> flicker 1 -> black gap -> flicker 2 -> fade -> black gap
        dt = t - T_MUSIC
        mf = int(round(dt * FPS))
        st = flk_state(mf)
        if mf < SW1[0]:                        # landing frames until the first (accent-locked) swap: no hole
            img = fr(P3F, (t - W_LUFFY) * FPS).astype(np.float32); look = "colour"; k = 0; local = mf; blk = 1; acc = False
        elif False:
            blk, arr, k, local, look, acc = flk_state(320)
            img = fr(arr, 2).astype(np.float32); u = (mf - 321) / 9.0
            hsv = cv2.cvtColor(img.astype(np.uint8), cv2.COLOR_BGR2HSV)
            red = ((((hsv[..., 0] < 10) | (hsv[..., 0] > 165)) & (hsv[..., 1] > 120))).astype(np.float32)[..., None]
            img = img * (1 - u) * (1 - red) + img * red * (1 - 0.5 * u) + cv2.GaussianBlur(img, (0, 0), 12) * red * 0.5 * u
            look = "none"; local = 99
        elif st is None:
            return np.zeros((H, W, 3), np.uint8)
        else:
            blk, arr, k, local, look, acc = st
            img = fr(arr, local + 1).astype(np.float32)
        if look == "ink": img = ink(img.astype(np.uint8), True)
        elif look == "neg": img = 255 - img
        elif look == "duo":
            g = cv2.cvtColor(img.astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)[..., None] / 255
            img = np.array([25, 18, 30.0]) * (1 - g) + (np.array([60, 60, 245.0]) if blk == 1 else np.array([40, 180, 245.0])) * g      # theme: red (flicker 1) / gold (flicker 2) on ink
        rng = np.random.default_rng(k * 3 + blk * 101)
        lt = local / FPS
        bstart = 0.0 if blk == 1 else 2.85
        db = dt - bstart
        kick = 0.025 + 0.045 * min(1.0, STR.get(SW1[k] if blk == 1 and k < len(SW1) else (SW2[k] if k < len(SW2) else -1), (0.3, 3))[0] / 0.6) if st is not None and mf >= SW1[0] else 0.04
        s = 1.0 + 0.07 * np.exp(-max(db, 0) / 0.10) + kick * np.exp(-lt / 0.035) + 0.02 * np.sin(dt * 3)
        M = aff(W / 2 + rng.uniform(-16, 16) * np.exp(-lt / 0.04), H / 2 + rng.uniform(-12, 12) * np.exp(-lt / 0.04),
                s, rng.uniform(-1.8, 1.8) * np.exp(-lt / 0.08), W / 2, H / 2)
        img = cv2.warpAffine(img, M, (W, H), borderMode=cv2.BORDER_REFLECT)
        if st is not None and mf >= SW1[0] and local < 4:                 # v9: each new background slides in (alternating sides) with blur
            dx_ = (1 if k % 2 else -1) * 140 * (1 - local / 4) ** 2
            img = np.roll(img, int(dx_), 1)
            L_ = int(abs(dx_) * 0.5) | 1
            if L_ > 3: img = cv2.blur(img, (L_, 1))
        if False:                                                          # v11: no foreground cutout (Adarsh: plain frame roulette)
            img = cutout_layer(img, dt, blk, lt, kick, np.random.default_rng(k * 7 + blk))
        sh = int(round(14 * np.exp(-max(db, 0) / 0.07) + (12 if acc else 7) * np.exp(-lt / 0.03)))
        if sh > 0:
            b_, g_, r_ = cv2.split(img); img = cv2.merge([np.roll(b_, -sh, 1), g_, np.roll(r_, sh, 1)])
        fl = 0.85 * np.exp(-max(db, 0) / 0.045) + (0.5 * np.exp(-lt / 0.035) if acc else 0)
        img = img * (1 - fl) + 255 * fl
        if 0 <= db < 0.28:
            rr = 120 + 1900 * (db / 0.28) ** 0.6
            ring = np.exp(-((np.sqrt((xx - W * 0.52) ** 2 + (yy - H * 0.55) ** 2) - rr) / 22.0) ** 2) * (1 - db / 0.28)
            img = img + ring[..., None] * np.array([120, 140, 255.0])
        fg = fade_gain(dt)                     # fade to black with the music's own decay; black in the silence
        if fg < 1: img = img * fg
        img = img * (0.86 + 0.14 * (1 - ((xx - W / 2) ** 2 / (W * 0.62) ** 2 + (yy - H / 2) ** 2 / (H * 0.7) ** 2)).clip(0, 1))[..., None]
        canvas = np.ascontiguousarray(img, np.float32)
    else:
        Mcam, s = camera(t)
        canvas = paper_bg(t)
        canvas = np.ascontiguousarray(cv2.warpAffine(canvas.astype(np.float32), Mcam, (W, H), borderMode=cv2.BORDER_REFLECT))
        # faint screentone in empty panels
        for poly, t_in, arr, C, off in [(P1, W_IAM, P1F, C1, 40), (P2, W_MONKEY, P2F, C2, 60)]:
            m, pts = poly_mask(poly, Mcam)
            if t < t_in:
                tone = (DOT < 0.18).astype(np.float32) * 0.18
                canvas = canvas * (1 - (m * tone)[..., None]) + INK * (m * tone)[..., None]
                continue
            src = fr(arr, (t - t_in) * FPS * 0.6)
            Mc = compose_affine(Mcam, content_M_page(C, t_in, t, off))
            c = ink(cv2.warpAffine(src, Mc, (W, H), borderMode=cv2.BORDER_REFLECT))
            a = (m * wipe_alpha(pts, t_in, t))[..., None]
            canvas = canvas * (1 - a) + c * a
        # panel 3: drawn in canvas space so it can grow to full frame without losing resolution
        m3, pts3 = poly_mask(P3, Mcam)
        if t < W_LUFFY:
            tone = (DOT < 0.18).astype(np.float32) * 0.18
            canvas = canvas * (1 - (m3 * tone)[..., None]) + INK * (m3 * tone)[..., None]
        else:
            src = fr(P3F, (t - W_LUFFY) * FPS)
            Mpage = compose_affine(Mcam, content_M_page(C3, W_LUFFY, t, -150))
            e = suction((t - Z0) / (T_MUSIC - Z0)) if t >= Z0 else 0.0
            Mc = Mpage * (1 - e) + np.float32([[1, 0, 0], [0, 1, 0]]) * e
            raw = cv2.warpAffine(src, Mc, (W, H), borderMode=cv2.BORDER_REFLECT)
            c = ink(raw, True)
            if e > 0:   # colourise, bright areas first
                lum = cv2.cvtColor(raw, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0
                mix = np.clip((e * 1.6 - (1 - lum)) / 0.35, 0, 1)[..., None]
                c = c * (1 - mix) + raw.astype(np.float32) * mix
            a = (m3 * wipe_alpha(pts3, W_LUFFY, t, 0.06))[..., None]
            canvas = canvas * (1 - a) + c * a
            if e > 0.05:   # zoom blur along the push
                k = 1 + 0.06 * e
                Mb = aff(W / 2, H / 2, k, 0, W / 2, H / 2)
                canvas = canvas * 0.55 + cv2.warpAffine(canvas, Mb, (W, H), borderMode=cv2.BORDER_REFLECT) * 0.45
        # borders (ink, drawn on 0.10-0.45)
        draw = sstep((t - 0.10) / 0.35)
        for poly in (P1, P2, P3):
            pts = cv2.transform(poly[None], Mcam)[0]
            L = int(round(4 * draw * 100))
            if L <= 0: continue
            seg = np.concatenate([pts, pts[:1]])
            per = [np.linalg.norm(seg[i + 1] - seg[i]) for i in range(4)]; tot = sum(per); want = tot * draw
            for i in range(4):
                if want <= 0: break
                f_ = min(1, want / per[i]); a_, b_ = seg[i], seg[i] + (seg[i + 1] - seg[i]) * f_
                cv2.line(canvas, tuple(np.round(a_ * 4).astype(int)), tuple(np.round(b_ * 4).astype(int)),
                         (20, 18, 22), max(2, int(8 * s)), cv2.LINE_AA, shift=2)
                want -= per[i]
        # page texts (live on the page)
        if t >= W_IAM + 0.12:
            dk = t - W_IAM - 0.12; bx, by, bd = boil(t, 5, 1.5, 0.6)
            canvas = place(canvas, T_KAN, compose_affine(Mcam, aff(112 + bx, 285 + by - 40 * np.exp(-dk / 0.05), 0.78 * (1 + 0.5 * np.exp(-dk / 0.04)), bd, T_KAN.shape[1] / 2, T_KAN.shape[0] / 2)), min(1, dk / 0.03))
        for wd in PAGE_WORDS:
            canvas = wd.draw(canvas, t, Mcam)
    # LUFFY in canvas space: slams in panel 3, rides the zoom to the centre, holds over the first shot
    if t >= W_LUFFY - 0.05:
        canvas = luffy_title(canvas, t)
    if T_PICK <= t < T_MUSIC:   # pickup flash
        canvas = canvas + 160 * np.exp(-(t - T_PICK) / 0.035)
    # open from black
    canvas = canvas * sstep(t / 0.22)
    return np.clip(canvas, 0, 255).astype(np.uint8)

os.makedirs(OUT, exist_ok=True)
if TEST:
    for n in TEST: cv2.imwrite(os.path.join(OUT, f"intro_{n:03d}.jpg"), render(n), [cv2.IMWRITE_JPEG_QUALITY, 88])
else:
    p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
                          "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-pix_fmt", "yuv420p", os.path.join(OUT, "intro.mp4")], stdin=subprocess.PIPE)
    for n in range(NF):
        p.stdin.write(render(n).tobytes())
    p.stdin.close(); p.wait(); print("intro frames", NF)
