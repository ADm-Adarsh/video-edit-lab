#!/usr/bin/env python3
"""LUFFY v4 mask compositor. Builds the masked moments from RAW footage (keys need ungraded frames) and writes
them over the render_edit output, before the reactivity + text passes. Every swap sits on a beat / synth note.

Moments (music time; edit = music + 2.50):
  A60  14.774-16.264  sky replacement behind the hat-tip grin: real sky -> red-dot halftone (15.147, 8th)
                       -> manga speed lines (15.519, beat) -> rising-sun rays (15.892, 8th); cut 16.264
  M16  17.755-19.245  cutout of Luffy flying, white paper border + neon outline pulsing on beats; bg swaps:
                       real sky -> Thousand Sunny (18.128) -> halftone burst (18.500) -> Wano fire riso (18.873);
                       19.12-19.245 silhouette zoom-through: the cutout grows to fill the frame with the next shot inside
  A54  22.971-23.717  "who will BEAT / YOU GUYS": Gear 4 Luffy cutout in front of Kaido: flames riso (22.971)
                       -> Kaido grin duotone (23.344); red outline; cut on the swell hit 23.717
  ROLL 38.00/41.00/43.967 16th rolls -> print strobe (CMY halftone / red riso / ink / cyan riso per hit)
  G34  47.567-50.421  outro: Luffy's back, the moon's core behind him becomes a window: Sunny (48.517) ->
                       crew (49.15) -> lanterns (49.60) on synth notes, rim glow pulses per note; no camera bridges
Usage: comp_v4.py base.mp4 out.mp4 [--test edit_t,edit_t,...]"""
import sys, json, subprocess, numpy as np, cv2
sys.path.insert(0, "/home/claude/luffy/work")
from keys_v4 import fg_sky, fg_luma, moon, moon_disc
W, H, FPS, TM = 1920, 1080, 60, 2.50
R = "/home/claude/luffy/work"
SRC = {s: f"{R}/{s}.mp4" for s in "AMBG"}
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
SYN = json.load(open("/home/claude/luffy/map/synth_notes.json"))

def read_seq(s, t0, n, speed=1.0, half=False):
    dur = n * speed / FPS + 0.1; w_, h_ = (W // 2, H // 2) if half else (W, H)
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", f"{t0}", "-t", f"{dur}", "-i", SRC[s], "-vf", f"fps=60,scale={w_}:{h_}",
                          "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE).stdout
    a = np.frombuffer(raw, np.uint8).reshape(-1, h_, w_, 3)
    idx = np.clip(np.round(np.arange(n) * speed).astype(int), 0, len(a) - 1)
    return Seq(a, idx)
class Seq:
    """speed-remapped view of decoded frames (no copies)."""
    def __init__(self, a, idx): self.a, self.idx = a, idx
    def __len__(self): return len(self.idx)
    def __getitem__(self, i): return self.a[self.idx[i]]
def frame_at(s, t):
    return read_seq(s, t, 1)[0]

# ---------- plates ----------
def dots(img, ink, paper, cell=12, ang=0.785, gain=1.0):
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0
    u = (xx * np.cos(ang) + yy * np.sin(ang)) / cell; v = (-xx * np.sin(ang) + yy * np.cos(ang)) / cell
    d = np.sqrt((u % 1 - 0.5) ** 2 + (v % 1 - 0.5) ** 2)
    k = np.clip((0.62 * np.sqrt(np.clip((1 - g) * gain, 0, 1)) - d) / 0.06, 0, 1)[..., None]
    return np.float32(paper) * (1 - k) + np.float32(ink) * k
def riso(img, c1, c2, shift=6):
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0
    g = np.round(g * 4) / 4
    a = np.float32(c1) * (1 - g[..., None]) + np.float32(c2) * g[..., None]
    a[..., 2] = np.roll(a[..., 2], shift, 1)                               # misregistration
    return a + np.random.default_rng(3).normal(0, 7, a.shape).astype(np.float32)
def cmy(img, cell=11):
    out = np.full((H, W, 3), 245, np.float32)
    for ch, ang, col in ((0, 0.26, (255, 255, 0)), (1, 1.31, (255, 0, 255)), (2, 0.0, (0, 255, 255))):
        c = img[..., ch].astype(np.float32) / 255.0
        u = (xx * np.cos(ang) + yy * np.sin(ang)) / cell; v = (-xx * np.sin(ang) + yy * np.cos(ang)) / cell
        d = np.sqrt((u % 1 - 0.5) ** 2 + (v % 1 - 0.5) ** 2)
        k = np.clip((0.6 * np.sqrt(1 - c) - d) / 0.06, 0, 1)[..., None]
        out = out * (1 - k * (1 - np.float32(col) / 255.0))
    return out
def ink(img):
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    lines = cv2.adaptiveThreshold(cv2.GaussianBlur(g, (3, 3), 0), 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, 17, 9) == 0
    d = np.sqrt((((xx + yy) / 1.4142 / 8) % 1 - 0.5) ** 2 + (((xx - yy) / 1.4142 / 8) % 1 - 0.5) ** 2)
    k = (lines | (d < 0.62 * np.sqrt(np.clip((200.0 - g) / 170.0, 0, 1))) | (g < 50)).astype(np.float32)[..., None]
    return np.float32([214, 230, 240]) * (1 - k) + np.float32([22, 18, 20]) * k
PAPER_ = np.float32([214, 230, 240]); INK_ = np.float32([22, 18, 20]); RED_ = np.float32([40, 40, 225]); GOLD_ = np.float32([60, 190, 255])
def ink_red(img):
    """theme print: ink + halftone on cream paper, straw-hat red kept."""
    out = ink(img)
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    red = (((hsv[..., 0] < 8) | (hsv[..., 0] > 168)) & (hsv[..., 1] > 130) & (hsv[..., 2] > 70)).astype(np.float32)
    red = cv2.GaussianBlur(red, (0, 0), 1.2)[..., None]
    return out * (1 - red) + (img.astype(np.float32) * 0.35 + RED_ * 0.65) * red
def warm_shadows(img):
    """theme: the source's lilac shadows -> warm rose-grey (stays inside paper/ink/red/gold)."""
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV).astype(np.float32)
    w = np.clip((hsv[..., 1] - 35) / 60, 0, 1) * np.clip(1 - np.abs(hsv[..., 0] - 140) / 22, 0, 1)
    w = cv2.GaussianBlur(w, (0, 0), 1.5)
    hsv[..., 0] = hsv[..., 0] * (1 - w) + 172 * w; hsv[..., 1] *= (1 - 0.55 * w)
    return cv2.cvtColor(np.clip(hsv, 0, [179, 255, 255]).astype(np.uint8), cv2.COLOR_HSV2BGR)
def paper_gold(img):
    """awakening: the page turns to white paper and ink; light becomes Gear 5 gold."""
    base = ink(img); g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
    hl = cv2.GaussianBlur(np.clip((g - 165) / 70.0, 0, 1), (0, 0), 3)[..., None]
    return base * (1 - hl) + (GOLD_ * 0.55 + 255 * 0.45) * hl
def paper_bg(t):
    r = np.random.default_rng(int(t * 30)); n = cv2.resize(r.normal(0, 4, (H // 4, W // 4)).astype(np.float32), (W, H))[..., None]
    return np.broadcast_to(PAPER_, (H, W, 3)) + n
def speed_lines(cx, cy, seed, fg=(20, 18, 22), bg=(240, 244, 246)):
    r = np.random.default_rng(seed); lay = np.zeros((H, W), np.float32)
    for _ in range(140):
        a = r.uniform(0, 2 * np.pi); r0 = r.uniform(260, 420); w = r.uniform(2, 11)
        p0 = (int(cx + np.cos(a) * r0), int(cy + np.sin(a) * r0)); p1 = (int(cx + np.cos(a) * 2400), int(cy + np.sin(a) * 2400))
        cv2.line(lay, p0, p1, 1.0, int(w), cv2.LINE_AA)
    k = lay[..., None]; return np.float32(bg) * (1 - k) + np.float32(fg) * k
def sun_rays(cx, cy, rot, c1=(40, 35, 215), c2=(235, 240, 245), n=16):
    ang = (np.arctan2(yy - cy, xx - cx) + rot) % (2 * np.pi)
    k = (np.floor(ang / (2 * np.pi / n)) % 2)[..., None]
    out = np.float32(c1) * k + np.float32(c2) * (1 - k)
    disc = (np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) < 150)[..., None]
    return np.where(disc, np.float32(c1), out)
def burst_dots(cx, cy, ink_=(40, 35, 215), paper=(220, 236, 250), cell=16):
    r = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / (0.75 * W)
    u = (xx + yy) / 1.4142 / cell; v = (xx - yy) / 1.4142 / cell
    d = np.sqrt((u % 1 - 0.5) ** 2 + (v % 1 - 0.5) ** 2)
    k = np.clip((0.55 * np.clip(r, 0, 1) - d) / 0.05, 0, 1)[..., None]
    return np.float32(paper) * (1 - k) + np.float32(ink_) * k

# ---------- compositing helpers ----------
def cam(img, s, dx=0.0, dy=0.0, rot=0.0):
    M = cv2.getRotationMatrix2D((W / 2, H / 2), rot, s); M[0, 2] += dx; M[1, 2] += dy
    return cv2.warpAffine(img, M, (W, H), borderMode=cv2.BORDER_REFLECT)
def rec(dt, amp, tau=0.09):
    return amp * np.exp(-dt / tau) if dt >= 0 else 0.0
def edge_band(m, width):
    mb = (m > 0.5).astype(np.uint8)
    dil = cv2.dilate(mb, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * width + 1, 2 * width + 1)))
    return (dil - mb).astype(np.float32)
def compose_cutout(fg, m, bg, t_local, swaps, outline_col, paper=True, glow=1.0, beat_env=0.0):
    m3 = m[..., None]
    # drop shadow on the bg
    sh = cv2.GaussianBlur(np.roll(np.roll(m, 14, 0), 10, 1), (0, 0), 9)[..., None]
    bg = bg * (1 - 0.45 * sh)
    out = bg
    if paper:
        band = cv2.GaussianBlur(edge_band(m, 12), (0, 0), 1.2)[..., None]
        out = out * (1 - band) + np.float32([246, 248, 250]) * band
    out = out * (1 - m3) + fg.astype(np.float32) * m3
    w = int(5 + 7 * beat_env)
    ring = cv2.GaussianBlur(edge_band(cv2.dilate((m > 0.5).astype(np.uint8), np.ones((25, 25), np.uint8)).astype(np.float32), w), (0, 0), 1.5)
    gl = cv2.GaussianBlur(ring, (0, 0), 10 + 10 * beat_env)
    col = np.float32(outline_col)
    out = out + (ring[..., None] * 0.9 + gl[..., None] * (0.8 + 1.2 * beat_env) * glow) * col
    return out
import os
CACHE = "/home/claude/luffy/comp_cache5"; os.makedirs(CACHE, exist_ok=True)
class Sink:
    """disk-backed frame store (uint8), so long moments don't need RAM."""
    def __init__(self, name, n):
        self.a = np.lib.format.open_memmap(f"{CACHE}/{name}.npy", mode="w+", dtype=np.uint8, shape=(n, H, W, 3)); self.i = 0
    def append(self, f):
        self.a[self.i] = f; self.i += 1
def swap_index(t, swaps):
    k = 0
    for i, s in enumerate(swaps):
        if t >= s: k = i
    return k

# ---------- moments ----------
CUES_ = [(t, s) for t, s, _ in json.load(open("/home/claude/luffy/map/cues_master.json"))["cues"]]
def g(k): return 2.8501 + k * 0.18631
def snap(t, tol=1.6 / 60):
    c = [x for x in CUES_ if abs(x[0] - t) <= tol and x[1] >= 0.3]
    return max(c, key=lambda x: x[1])[0] if c else t
BEATS = lambda a, b: [2.8501 + n * 0.18631 for n in range(0, 300, 4) if a <= 2.8501 + n * 0.18631 < b]
def env(t, evs, tau=0.12):
    return min(1.5, sum(np.exp(-(t - e) / tau) for e in evs if 0 <= t - e < 0.6))

def moment_A60(t_a, t_b, t0_src):
    N = int(round((t_b - t_a) * FPS))
    fr = read_seq("A", t0_src, N); out = Sink("A60", N)
    sw = [t_a, snap(g(66)), snap(g(68)), snap(g(70))]
    for i in range(N):
        t = t_a + i / FPS; k = swap_index(t, sw); dt = t - sw[k]
        m = fg_sky(fr[i], close=35); img = warm_shadows(fr[i])   # key on raw, then warm the lilac shadows
        cx, cy = W * 0.5, H * 0.35
        if k == 0: bg = img.astype(np.float32)
        elif k == 1: bg = dots(img, (40, 35, 215), (220, 236, 250), cell=14, gain=1.4)
        elif k == 2: bg = speed_lines(cx, cy, int(t * 12))
        else: bg = sun_rays(cx, cy, 0.6 * (t - sw[3]) + 0.1)
        bg = cam(bg, 1.0 + rec(dt, 0.06), 0, 0)
        o = bg * (1 - m[..., None]) + img.astype(np.float32) * m[..., None]
        o = o + 140 * np.exp(-dt / 0.03) * (1 - m[..., None]) * (k > 0)
        s = 1.0 + 0.03 * (i / N) + rec(dt, 0.025 if k else 0.0)
        out.append(np.clip(cam(o, s), 0, 255).astype(np.uint8))
    out.a.flush(); return t_a, out.a
def moment_M16(t_a, t_b, next_src):
    N = int(round((t_b - t_a) * FPS))
    fr = read_seq("M", 28.05, N, speed=0.9)
    sun = read_seq("A", 72.0, N); fire = read_seq("B", 1.2, N); nxt = read_seq(*next_src, 12)
    sw = [t_a, snap(g(82)), snap(g(84)), snap(g(86))]; cols = [(60, 190, 255), (40, 40, 230), (245, 245, 250), (60, 190, 255)]   # theme: gold / red / white
    beats = BEATS(17.7, 19.3) + sw
    zt0 = t_b - 0.125; out = Sink("M16", N)
    for i in range(N):
        t = t_a + i / FPS; k = swap_index(t, sw); dt = t - sw[k]
        img = fr[i]; m = fg_sky(img)
        if k == 0: bg = img.astype(np.float32)
        elif k == 1: bg = ink_red(sun[i])                              # the Sunny as a manga panel
        elif k == 2: bg = burst_dots(W * 0.55, H * 0.35)
        else: bg = riso(fire[i], (20, 15, 60), (60, 190, 255))           # Wano fire: red-ink to gold riso
        bg = cam(bg, 1.04 + rec(dt, 0.07) + 0.02 * (i / N), -20 * (i / N), 0)
        o = compose_cutout(img, m, bg, dt, sw, cols[k], paper=(k > 0), beat_env=env(t, beats))
        o = o + 120 * np.exp(-dt / 0.03) * (1 - m[..., None]) * (k > 0)
        if t >= zt0:   # silhouette zoom-through: cutout grows, next shot inside it
            u = ((t - zt0) / (t_b - zt0)) ** 2.6
            ys, xs = np.nonzero(m > 0.5); cx_, cy_ = (xs.mean(), ys.mean()) if len(xs) else (W / 2, H / 2)
            M = cv2.getRotationMatrix2D((cx_, cy_), 0, 1 + 14 * u); M[0, 2] += (W / 2 - cx_) * u; M[1, 2] += (H / 2 - cy_) * u
            mz = cv2.warpAffine(m, M, (W, H)); oz = cv2.warpAffine(o, M, (W, H), borderMode=cv2.BORDER_REFLECT)
            inside = nxt[min(len(nxt) - 1, int((t - zt0) * FPS))].astype(np.float32)
            o = oz * (1 - mz[..., None]) + inside * mz[..., None]
        out.append(np.clip(cam(o, 1.0 + rec(dt, 0.02 if k else 0)), 0, 255).astype(np.uint8))
    out.a.flush(); return t_a, out.a
def moment_A54(t_a, t_b):
    N = int(round((t_b - t_a) * FPS))
    fr = read_seq("A", 88.47, N); fl = read_seq("B", 7.3, N); kd = read_seq("B", 27.3, N)
    sw = [t_a, snap(g(110))]; out = Sink("A54", N)
    for i in range(N):
        t = t_a + i / FPS; k = swap_index(t, sw); dt = t - sw[k]
        img = fr[i]; m = fg_luma(img)
        bg = riso(fl[i], (20, 10, 90), (60, 80, 255)) if k == 0 else dots(kd[i], (15, 10, 30), (60, 50, 230), cell=10, gain=1.3)
        bg = cam(bg, 1.05 + rec(dt, 0.08), 0, 0)
        o = compose_cutout(img, m, bg, dt, sw, (40, 40, 255), paper=True, beat_env=env(t, sw + BEATS(22.9, 23.8), 0.1))
        o = o + 150 * np.exp(-dt / 0.03) * (1 - m[..., None])
        out.append(np.clip(cam(o, 1.0 + 0.03 * (i / N) + rec(dt, 0.03)), 0, 255).astype(np.uint8))
    out.a.flush(); return t_a, out.a
def place_cutout(canvas, cut, m, win, frac, cx, bottom, top=8):
    """paste a cutout so its bounding box is centred on cx, sits on `bottom`, and fills `frac` of the visible
    window height (bottom - top)."""
    ys, xs = np.nonzero(m > 0.5)
    if not len(ys): return canvas
    bh = ys.max() - ys.min(); bcx = (xs.max() + xs.min()) / 2
    scale = frac * (bottom - top) / max(1, bh)
    M = np.float32([[scale, 0, cx - scale * bcx], [0, scale, bottom - scale * ys.max()]])
    c = cv2.warpAffine(cut.astype(np.float32), M, (W, H)); mm = cv2.warpAffine(m, M, (W, H))
    band = cv2.GaussianBlur(edge_band(mm, 6), (0, 0), 1.0)                   # thin white paper edge
    gl = cv2.GaussianBlur(edge_band(mm, 3), (0, 0), 9)
    a = mm[..., None]; b = band[..., None]; gg = gl[..., None]
    out = canvas * (1 - b) + 250 * b
    out = out + gg * np.float32([255, 240, 220]) * 0.9
    return out * (1 - a) + c * a
def moment_G45(t_a, t_b, t0_src, speed=0.49):
    """Final hit -> end, ONE shot. The moon is a window behind Luffy; Luffy cutouts are placed into it while the
    window background shakes on every synth note, a different effect per state:
      48.517 Thousand Sunny (cool) + flying Luffy cutout | 49.60 rising-sun rays + thumbs-up grin cutout |
      50.421 lantern sky (Gear 5 Luffy) as the title locks in | 51.71 back to the real moon.
    Subtle light streak + slow push only; no cuts."""
    N = int(round((t_b - t_a) * FPS))
    fr = read_seq("G", t0_src, N, speed)
    sw = [t_a, 48.517, 49.60, 50.421, 51.71]
    notes = sorted(set([round(t, 3) for t, s in SYN] + sw[1:]))
    def span(a, b, s_, t0_, sp_=1.0):
        return int(round((a - t_a) * FPS)), read_seq(s_, t0_, int(round((b - a) * FPS)) + 2, sp_)
    sunny = span(sw[1], sw[2] + 0.08, "A", 72.5); fly = span(sw[1], sw[2] + 0.08, "M", 28.2, 0.7)
    grin = span(sw[2], sw[3] + 0.08, "M", 29.6, 0.8); lan = span(sw[3], sw[4] + 0.7, "G", 161.8)
    def at(sp, i):
        i0, arr = sp; return arr[int(np.clip(i - i0, 0, len(arr) - 1))]
    out = Sink("G45", N)
    for i in range(N):
        t = t_a + i / FPS; k = swap_index(t, sw); dt = t - sw[k]
        img = fr[i].astype(np.float32); win = moon_disc(fr[i])
        e = env(t, notes, 0.16)
        # window background shake: a decaying kick on each synth note, random direction per note
        dx = dy = 0.0
        for j, nt in enumerate(notes):
            if 0 <= t - nt < 0.3:
                r = np.random.default_rng(j + 5); a_ = r.uniform(0, 2 * np.pi); amp = 16 * np.exp(-(t - nt) / 0.07)
                dx += np.cos(a_) * amp; dy += np.sin(a_) * amp
        col = np.nonzero(win[:, W // 2] > 0.5)[0]; wbot = col.max() if len(col) else H * 0.4   # visible window bottom at the centre
        if k == 0: inside = img
        elif k == 1:
            bg = cam(at(sunny, i).astype(np.float32) * np.float32([1.08, 1.0, 0.9]), 1.06 + 0.02 * e, dx, dy)
            fi = at(fly, i); inside = place_cutout(bg, fi, fg_sky(fi), None, 0.78, W * 0.62, wbot - 40 + 8 * np.sin(t * 3))
        elif k == 2:
            bg = cam(sun_rays(W / 2, H / 2, 0.5 * (t - sw[2])), 1.04 + 0.03 * e, dx, dy)
            gi = at(grin, i); inside = place_cutout(bg, gi, fg_sky(gi, close=21), None, 0.95, W * 0.5, wbot - 18)
        elif k == 3:
            inside = cam(at(lan, i).astype(np.float32) * 1.06, 1.03 + 0.02 * e, dx * 0.6, dy * 0.6)
        else:
            a_ = min(1.0, dt / 0.6); inside = cam(at(lan, i).astype(np.float32) * 1.06, 1.03, 0, 0) * (1 - a_) + img * a_
        if 0 < k < 4 and dt < 0.067:                                  # 4-frame dissolve between window states
            prevk = k - 1
            prev = img if prevk == 0 else (cam(at(sunny, i).astype(np.float32), 1.06, dx, dy) if prevk == 1 else cam(sun_rays(W / 2, H / 2, 0.5 * (t - sw[2])), 1.04, dx, dy))
            a_ = dt / 0.067; inside = prev * (1 - a_) + inside * a_
        w3 = win[..., None]
        o = img * (1 - w3) + inside * w3
        rim = cv2.GaussianBlur(edge_band((win > 0.5).astype(np.float32), 5), (0, 0), 9)[..., None]
        o = o + rim * np.float32([170, 225, 255]) * (0.25 + 0.8 * e) * (1 if 0 < k < 4 else 0.5)
        out.append(np.clip(cam(o, 1.0 + 0.07 * (i / N)), 0, 255).astype(np.uint8))   # one slow push-in
    out.a.flush(); return t_a, out.a

# ---------------- closing manga page (mirror of the intro page) ----------------
PM = np.float32([(40, 40), (1880, 40), (1880, 598), (40, 640)])
P2 = np.float32([(40, 678), (650, 678), (610, 1040), (40, 1040)])
P3 = np.float32([(688, 678), (1252, 678), (1230, 1040), (648, 1040)])
P4 = np.float32([(1290, 678), (1880, 678), (1880, 1040), (1268, 1040)])
BIG = np.float32([(-80, -80), (2000, -80), (2000, 1160), (-80, 1160)])
def poly_mask_(poly):
    m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.round(poly * 4).astype(np.int32)], 255, cv2.LINE_AA, shift=2)
    return m.astype(np.float32) / 255.0
def draw_border(c, poly, prog=1.0, w=8):
    seg = np.concatenate([poly, poly[:1]]); per = [np.linalg.norm(seg[i + 1] - seg[i]) for i in range(4)]; want = sum(per) * prog
    for i in range(4):
        if want <= 0: break
        f = min(1, want / per[i]); a, b = seg[i], seg[i] + (seg[i + 1] - seg[i]) * f
        cv2.line(c, tuple(np.round(a * 4).astype(int)), tuple(np.round(b * 4).astype(int)), (20, 18, 22), w, cv2.LINE_AA, shift=2); want -= per[i]
    return c
def wipe(poly, u):
    if u >= 1: return 1.0
    x0, y0 = poly[:, 0].min(), poly[:, 1].min(); x1, y1 = poly[:, 0].max(), poly[:, 1].max()
    d = ((xx - x0) / max(1, x1 - x0) + (yy - y0) / max(1, y1 - y0)) / 2.0
    return np.clip((u * 1.25 - d) / 0.08, 0, 1)
def panel_content(img, poly, t_in, t, oy=0, k=0.52):
    """content fills its panel (slight pop-in scale), printed in the theme ink + red."""
    c = poly.mean(0); sc = k * (1 + 0.14 * np.exp(-max(0, t - t_in) / 0.07)) * (W / img.shape[1])
    M = np.float32([[sc, 0, c[0] - sc * img.shape[1] / 2], [0, sc, c[1] + oy - sc * img.shape[0] / 2]])
    return ink_red(cv2.warpAffine(img, M, (W, H), borderMode=cv2.BORDER_REFLECT))
def moment_PAGE(t0_src, speed=0.49, t_a0=47.5667):
    """48.05 (strongest synth note) -> 53.50. The final colour shot pulls back into the top panel of a manga page and
    prints to ink; the boy / the straw hat / the legend slam into the bottom row on 48.383 / 48.80 / 49.15; the page
    breathes on every decay pulse (title + seal come from the text pass). One continuous camera, no cuts."""
    t_a, t_b = 48.05, 53.50; N = int(round((t_b - t_a) * FPS))
    off = int(round((t_a - t_a0) * FPS))                                     # keep the main shot continuous with the render
    main = read_seq("G", t0_src, N + off, speed)
    slams = [(48.383, P2, ("G", 3.3), 30), (48.80, P3, ("A", 53.62), 40), (49.15, P4, ("A", 97.55), 70)]
    subs = [read_seq(s_, t0_, int(round((t_b - ti) * FPS)) + 2, 0.6, half=True) for ti, _, (s_, t0_), _ in slams]
    ON_ = json.load(open("/home/claude/luffy/map/onsets_mine.json"))
    pulses = sorted(set([round(t, 3) for t, s in SYN] + [round(t, 3) for t, s in ON_["low"] + ON_["full"] if 49.6 <= t <= 53.4 and s >= 0.4]))
    out = Sink("PAGE", N)
    for i in range(N):
        t = t_a + i / FPS; u = np.clip((t - t_a) / (49.60 - t_a), 0, 1); e = 1 - (1 - u) ** 3      # pull-back: velocity on the note, glide in
        # page camera: subtle recoil on each slam + each synth pulse, slow drift after
        rc = sum(0.03 * np.exp(-(t - ti) / 0.09) for ti, *_ in slams if t >= ti) + sum(0.006 * np.exp(-(t - p) / 0.12) for p in pulses if 0 <= t - p < 0.5)
        rc += 0.05 * np.exp(-(t - t_a) / 0.08)                                 # print kick on 48.05
        drift = 0.025 * np.clip((t - 49.6) / 3.9, 0, 1)
        canvas = paper_bg(t)
        # main shot -> top panel, colour -> ink
        img = main[i + off]
        sc = 1.0 + (0.958 - 1.0) * e; cy = 540 + (440 - 540) * e        # frame the moon arc + Luffy inside the top panel
        M = np.float32([[sc, 0, 960 - sc * 960], [0, sc, cy - sc * 540]])
        mimg = cv2.warpAffine(img, M, (W, H), borderMode=cv2.BORDER_REFLECT).astype(np.float32)
        pm = BIG + (PM - BIG) * e
        pr = np.clip((t - t_a) / 1.0, 0, 1) ** 0.8                              # printing amount
        mimg = mimg * (1 - pr) + ink(np.clip(mimg, 0, 255).astype(np.uint8)) * pr   # pure ink: the bolt reads as manga lightning, red stays on the hats
        mk = poly_mask_(pm)[..., None]; canvas = canvas * (1 - mk) + mimg * mk
        canvas = draw_border(canvas, pm, 1.0, max(2, int(8 * e)))
        for (ti, poly, _, oy), seq in zip(slams, subs):
            if t < ti:
                tone = (np.sqrt((((xx + yy) / 1.4142 / 8) % 1 - 0.5) ** 2 + (((xx - yy) / 1.4142 / 8) % 1 - 0.5) ** 2) < 0.18).astype(np.float32) * 0.16 * poly_mask_(poly) * e
                canvas = canvas * (1 - tone[..., None]) + INK_ * tone[..., None]
                canvas = draw_border(canvas, poly, e, 6) if e > 0.05 else canvas
                continue
            j = int((t - ti) * FPS); img2 = seq[min(len(seq) - 1, j)]
            pc = panel_content(img2, poly, ti, t, oy)
            a = (poly_mask_(poly) * wipe(poly, (t - ti) / 0.08))[..., None]
            canvas = canvas * (1 - a) + pc * a
            canvas = draw_border(canvas, poly, 1.0, 8)
            if t - ti < 0.05: canvas = canvas + 120 * np.exp(-(t - ti) / 0.02) * poly_mask_(poly)[..., None]    # slam flash
        Mc = cv2.getRotationMatrix2D((W / 2, H / 2), 0, 1.0 + rc + drift)
        out.append(np.clip(cv2.warpAffine(canvas.astype(np.float32), Mc, (W, H), borderMode=cv2.BORDER_REFLECT), 0, 255).astype(np.uint8))
    out.a.flush(); return t_a, out.a

ROLLS = [[38.0, 38.1333, 38.25, 38.3667, 38.6167], [41.0, 41.1167, 41.2333, 41.60], [43.9667, 44.1, 44.2167, 44.5833]]
def autolevel(img):
    lo, hi = np.percentile(img, 2), np.percentile(img, 98)
    return np.clip((img.astype(np.float32) - lo) * 255.0 / max(20.0, hi - lo), 0, 255).astype(np.uint8)
AWAKE = (33.2167, 35.65)
def awake_look(img, t):
    if AWAKE[0] <= t < AWAKE[1]: return paper_gold(img)
    return None
def roll_look(img, t):
    for r in ROLLS:
        for j in range(len(r) - 1):
            if r[j] <= t < r[j + 1]:
                f = [ink_red, lambda x: riso(x, (20, 15, 25), (40, 40, 225)), lambda x: dots(x, (40, 35, 215), (214, 230, 240), cell=10, gain=1.3), lambda x: riso(x, (20, 15, 25), (60, 190, 255))][j % 4]
                return f(autolevel(img))
    return None

if __name__ == "__main__":
    base, outp = sys.argv[1], sys.argv[2]
    TEST = [float(x) for x in sys.argv[sys.argv.index("--test") + 1].split(",")] if "--test" in sys.argv else None
    E = json.load(open(f"{R}/edl_v5_motion.json"))
    def slot_t0(mt, default):
        if E is None: return default
        for s in E["slots"]:
            if abs(s["t"] - (mt + TM)) < 0.003: return s["t0"]
        return default
    SL_ = E["slots"]
    def span_of(mt):
        for i_, s_ in enumerate(SL_):
            if abs(s_["t"] - (mt + TM)) < 0.05:
                return s_["t"] - TM, (SL_[i_ + 1]["t"] - TM if i_ + 1 < len(SL_) else 53.5), s_["t0"], (SL_[i_ + 1] if i_ + 1 < len(SL_) else None)
        raise SystemExit(f"no slot near {mt}")
    ONLY = os.environ.get("ONLY", "A60,M16,A54,PAGE").split(",")
    moments = []
    if "A60" in ONLY: a_, b_, t0_, nx = span_of(14.75); moments.append(moment_A60(a_, b_, t0_))
    if "M16" in ONLY: a_, b_, t0_, nx = span_of(17.733); moments.append(moment_M16(a_, b_, (nx["src"], nx["t0"])))
    if "A54" in ONLY: a_, b_, t0_, nx = span_of(22.983); moments.append(moment_A54(a_, b_))
    if "PAGE" in ONLY: a_, b_, t0_, nx = span_of(47.5667); moments.append(moment_PAGE(t0_))
    REP = {}
    for t_a, frames in moments:
        n0 = int(round((t_a + TM) * FPS))
        for j, f in enumerate(frames): REP[n0 + j] = f
    print("replaced frames:", len(REP))
    if TEST:
        cap = cv2.VideoCapture(base)
        for te in TEST:
            n = int(round(te * FPS))
            if n in REP: img = np.clip(REP[n], 0, 255).astype(np.uint8)
            else:
                cap.set(cv2.CAP_PROP_POS_FRAMES, n); ok, img = cap.read()
                rl = roll_look(img, te - TM)
                if rl is None: rl = awake_look(img, te - TM)
                if rl is not None: img = np.clip(rl, 0, 255).astype(np.uint8)
            cv2.imwrite(f"{outp}_{te:.2f}.jpg", cv2.resize(img, (960, 540)))
        sys.exit()
    rd = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", base, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
    wr = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "15", "-pix_fmt", "yuv420p", outp], stdin=subprocess.PIPE)
    n = 0
    while True:
        b = rd.stdout.read(W * H * 3)
        if len(b) < W * H * 3: break
        img = np.frombuffer(b, np.uint8).reshape(H, W, 3)
        if n in REP: img = np.clip(REP[n], 0, 255).astype(np.uint8)
        else:
            rl = roll_look(img, n / FPS - TM)
            if rl is None: rl = awake_look(img, n / FPS - TM)
            if rl is not None: img = np.clip(rl, 0, 255).astype(np.uint8)
        wr.stdin.write(img.tobytes()); n += 1
    wr.stdin.close(); wr.wait(); print("comp v4 frames", n)
