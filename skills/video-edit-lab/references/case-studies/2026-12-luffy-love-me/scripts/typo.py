"""Kinetic typography kit (LUFFY edit): per-letter slams with 3D extrusion, RGB ghosts, stepped boil, impact ticks."""
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
W, H = 1920, 1080
def aff(cx, cy, s, rot_deg, lx, ly):
    M = cv2.getRotationMatrix2D((float(lx), float(ly)), rot_deg, s)
    M[0, 2] += cx - lx; M[1, 2] += cy - ly
    return M
def compose_affine(A, B):
    A3 = np.vstack([A, [0, 0, 1]]); B3 = np.vstack([B, [0, 0, 1]]); return (A3 @ B3)[:2]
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
                 stroke=(20, 18, 22, 255), sw=9, shear=-0.2, ext=(205, 30, 32, 255), ext_len=10, ticks=True, seed=1, tokens=None, times=None):
        text = tokens or list(text)
        self.L = [letter_tiles(c, font, size, fill, stroke, sw, shear, ext, ext_len) if c != " " else None for c in text]
        adv = [l[2] if l else size * 0.32 for l in self.L]
        tot = sum(adv); x = -tot / 2; self.off = []
        for a in adv: self.off.append(x + a / 2); x += a
        self.cx, self.cy, self.t_on, self.stag, self.rot, self.ticks, self.seed = cx, cy, t_on, stag, rot, ticks, seed
        self.rad = tot * 0.32; self.w = tot; self.times = times
        self.r0 = np.random.default_rng(seed).uniform(-14, 14, len(text))
    def draw(self, canvas, t, Mcam, alpha=1.0, ex=None, pulse=0.0):
        """alpha: overall opacity; ex: seconds since explode (letters fly outward); pulse: 0..1 voice/music swell."""
        if t < self.t_on: return canvas
        if self.ticks:
            c = cv2.transform(np.float32([[[self.cx, self.cy]]]), Mcam)[0, 0]
            canvas = impact_ticks(canvas, c[0], c[1], t - self.t_on, self.rad)
        cr, sr = np.cos(np.radians(self.rot)), np.sin(np.radians(self.rot))
        for i, l in enumerate(self.L):
            if l is None: continue
            d = t - (self.times[i] if self.times else self.t_on + i * self.stag)
            if d < 0: continue
            main, extr, _ = l
            sc = (1 + 1.3 * np.exp(-d / 0.04) - 0.10 * np.exp(-d / 0.09) * np.sin(2 * np.pi * 6 * d)) * (1 + 0.06 * pulse)
            dy = -80 * np.exp(-d / 0.045)
            bx, by, bd = boil(t, self.seed * 31 + i)
            rot = self.rot + self.r0[i] * np.exp(-d / 0.06) + bd
            lx, ly = self.off[i] * cr, self.off[i] * sr
            exx = exy = 0.0; al_ex = 1.0
            if ex is not None and ex >= 0:
                r_ = np.random.default_rng(self.seed * 13 + i); ang = np.arctan2(ly + r_.uniform(-0.6, 0.6) * 60, lx + r_.uniform(-1, 1) * 30)
                sp_ = r_.uniform(900, 2200); u_ = ex
                exx, exy = np.cos(ang) * sp_ * u_ + r_.uniform(-80, 80) * u_, np.sin(ang) * sp_ * u_ * 0.7 - 300 * u_
                rot += r_.uniform(-260, 260) * u_; sc *= 1 + 1.8 * u_; al_ex = max(0.0, 1 - u_ / 0.28)
            Ml = aff(self.cx + lx + bx + exx, self.cy + ly + dy + by + exy, sc, -rot, main.shape[1] / 2, main.shape[0] / 2)
            M = compose_affine(Mcam, Ml)
            al = min(1.0, d / 0.025) * alpha * al_ex
            if al <= 0.01: continue
            g = 14 * np.exp(-d / 0.05)
            if g > 1:
                canvas = place(canvas, tint(main, (255, 230, 40)), compose_affine(np.float32([[1, 0, -g], [0, 1, 0]]), M), al)
                canvas = place(canvas, tint(main, (40, 40, 255)), compose_affine(np.float32([[1, 0, g], [0, 1, 0]]), M), al)
            canvas = place(canvas, extr if d > 0.05 else main, M, al)
        return canvas

