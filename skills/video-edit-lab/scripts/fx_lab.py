#!/usr/bin/env python3
"""fx_lab: v5 transitions and looks (learned from the 44-item transition/effect study, 2026-11-22; +5 transitions, +4 looks in v1.9.0).
Add-on to fx.py; render_edit.py picks these up by name through LAB_TR / LAB_LOOKS.

edl usage
  slot "in":  {"type":"<transition>", "frames":10, ...params}      e.g. {"type":"slide_push","frames":10,"dir":"left","overshoot":0.12}
  slot "look": {"<look>": {...params} | true | number}             e.g. {"tilt_shift":{"center":0.55}}, {"vhs":0.6}
Transitions: two-shot ones get the outgoing frame `pa` and the incoming frame `inc` (before the cut the incoming
first frame is held; after it the outgoing slot is read past its end, so extend that slot's window_check by `frames`).
Masks: pass the slot "mask" as usual; transitions that need the incoming/outgoing subject mask use it when present
and fall back to a luma key. Standalone: every function works on plain uint8 BGR frames (see __main__ demo).
"""
import os, sys, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fx import directional_blur, zoom_blur, kaleidoscope, gradient_map, PALETTES, hue_range_mask, hue_blobs, screen, bloom

def _u8(x): return np.clip(x, 0, 255).astype(np.uint8)
_EASE = None                                     # v1.4.0: render_edit (motion v2) may set a named curve; None = original smoothstep
def _ease(k):
    k = float(np.clip(k, 0, 1))
    return float(_EASE(k)) if _EASE is not None else k * k * (3 - 2 * k)
def _ease_back(k, s=1.7):                       # ease-in-out with overshoot (elastic bounce)
    k = float(np.clip(k, 0, 1)); s *= 1.525
    return (2 * k) ** 2 * ((s + 1) * 2 * k - s) / 2 if k < 0.5 else ((2 * k - 2) ** 2 * ((s + 1) * (2 * k - 2) + s) + 2) / 2
_GRID = {}
def _grid(h, w):
    if (h, w) not in _GRID:
        y, x = np.mgrid[0:h, 0:w].astype(np.float32); _GRID[(h, w)] = (x, y)
    return _GRID[(h, w)]
def _remap(img, mx, my): return cv2.remap(img, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
def _scale_about(img, s, cx, cy, rot=0.0):
    M = cv2.getRotationMatrix2D((float(cx), float(cy)), rot, float(s))
    return cv2.warpAffine(img, M, (img.shape[1], img.shape[0]), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
_NOISE = {}
def _noise(h, w, scale, seed=0, octaves=3):     # smooth fractal noise 0..1 (cached)
    key = (h, w, round(scale, 4), seed, octaves)
    if key not in _NOISE:
        rs = np.random.RandomState(seed); acc = np.zeros((h, w), np.float32); amp = 1.0; tot = 0
        for o in range(octaves):
            cells = max(2, int(round(1 / scale * (2 ** o))))
            g = rs.rand(cells + 1, int(cells * w / h) + 2).astype(np.float32)
            acc += amp * cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC); tot += amp; amp *= 0.5
        acc /= tot; acc = (acc - acc.min()) / (acc.max() - acc.min() + 1e-6); _NOISE[key] = acc
    return _NOISE[key]
def _luma_key(img, dark_subject=True):          # subject mask without a traced mask (Otsu on luma)
    g = cv2.GaussianBlur(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), (5, 5), 0)
    _, m = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU if dark_subject else cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)); return cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), 2)
def _main_shape(m, keep=2):                    # largest 1-2 blobs of a key (a clean silhouette, not every speck)
    b = (m > 0.5).astype(np.uint8); n, lab, st, _ = cv2.connectedComponentsWithStats(b)
    if n <= 1: return m
    big = 1 + np.argsort(st[1:, cv2.CC_STAT_AREA])[::-1][:keep]; out = np.isin(lab, big).astype(np.float32)
    return cv2.GaussianBlur(out, (0, 0), 2)
def _mix(a, b, w):
    w = np.asarray(w, np.float32)
    if w.ndim == 2: w = w[..., None]
    return a.astype(np.float32) * (1 - w) + b.astype(np.float32) * w

# ============================== TRANSITIONS ==============================
def slide_push(pa, inc, k, dir="left", overshoot=0.0, blur=True):
    """Directional motion-tile slide: the shots push along `dir` (left/right/up/down/up_left/...), no black edges."""
    h, w = pa.shape[:2]; v = {"left": (-1, 0), "right": (1, 0), "up": (0, -1), "down": (0, 1), "up_left": (-1, -1), "up_right": (1, -1),
                               "down_left": (-1, 1), "down_right": (1, 1)}[dir]
    d = np.array(v, np.float32); d /= np.linalg.norm(d)
    e = _ease_back(k, 1.7 * overshoot / 0.1) if overshoot > 0 else _ease(k)
    L = abs(d[0]) * w + abs(d[1]) * h; x, y = _grid(h, w)
    proj = (x - (w / 2)) * d[0] + (y - (h / 2)) * d[1] + L / 2          # 0..L along the push direction
    off = e * L
    A = _remap(pa, x - d[0] * off, y - d[1] * off); B = _remap(inc, x - d[0] * (off - L), y - d[1] * (off - L))
    out = np.where((proj < off)[..., None], B, A)
    if blur:
        sp = abs(_ease(min(k + 0.05, 1)) - _ease(max(k - 0.05, 0))) * L * 0.25   # blur only while it moves fast
        if sp > 3: out = directional_blur(out, min(sp, 0.035 * w), float(np.degrees(np.arctan2(d[1], d[0]))))
    return _u8(out)

def crash_zoom(pa, inc, k, peak=2.5, mode="in", center=(0.5, 0.5)):
    """S-curve crash zoom: slow start, explodes at the cut, brakes hard. mode in = punch in; out = pull out (mirror tiles)."""
    h, w = pa.shape[:2]; cx, cy = center[0] * w, center[1] * h
    if k < 0.5:
        u = (2 * k) ** 3; s = 1 + (peak - 1) * u if mode == "in" else 1 / (1 + (peak - 1) * u); img = _scale_about(pa, s, cx, cy)
    else:
        u = (1 - (2 * k - 1)) ** 3; s = 1 + (peak - 1) * u if mode == "in" else 1 / (1 + (peak - 1) * u); img = _scale_about(inc, s, cx, cy)
    amt = 0.16 * (1 - abs(2 * k - 1)) ** 2
    return _u8(zoom_blur(img, amt)) if amt > 0.01 else img

def fly_through(pa, inc, k, depth=3.0, sway=0.0):
    """3D fly-through (approximation): camera pushes past the outgoing shot into the next one with depth blur."""
    h, w = pa.shape[:2]; e = _ease(k); sx = sway * np.sin(np.pi * k) * w * 0.04
    s_in = 0.62 + 0.38 * e; back = _scale_about(inc, s_in, w / 2 + sx, h / 2)
    bl = int(1 + 10 * (1 - e)) | 1; back = cv2.GaussianBlur(back, (bl, bl), 0) if bl > 1 else back
    s_out = 1 + (depth - 1) * e ** 1.6; front = _scale_about(pa, s_out, w / 2 - sx, h / 2)
    front = zoom_blur(front, 0.08 * e); a = np.clip(1 - (e - 0.25) / 0.5, 0, 1)
    return _u8(_mix(back, front, a))

def pendulum_swing(pa, inc, k, anchor="bottom_left", deg=90):
    """Off-centre whip spin around a corner: the old shot swings out, the new one swings in."""
    h, w = pa.shape[:2]; ax, ay = {"bottom_left": (0, h), "bottom_right": (w, h), "top_left": (0, 0), "top_right": (w, 0), "center": (w / 2, h / 2)}[anchor]
    e = _ease(k); sgn = -1 if "right" in anchor else 1
    Ma = cv2.getRotationMatrix2D((ax, ay), sgn * deg * e, 1.0); Mb = cv2.getRotationMatrix2D((ax, ay), -sgn * deg * (1 - e), 1.0)
    A = cv2.warpAffine(pa, Ma, (w, h), borderMode=cv2.BORDER_CONSTANT); mA = cv2.warpAffine(np.ones((h, w), np.float32), Ma, (w, h))
    B = cv2.warpAffine(inc, Mb, (w, h), borderMode=cv2.BORDER_REFLECT_101)
    out = _mix(B, A, mA)
    sp = deg * 0.03 * (1 - abs(2 * k - 1)) ** 2
    return _u8(directional_blur(_u8(out), sp * w / 100, -45 * sgn)) if sp > 0.6 else _u8(out)

def pre_reveal(pa, inc, k, mask_in=None, split=0.5, slide=0.18, rim=None):
    """Rotoscope pre-reveal: the incoming character arrives first (snare), its background drops in at `split` (kick)."""
    if k >= split or mask_in is None: return inc if k >= split else pa
    h, w = pa.shape[:2]; u = _ease(k / split); dx = (1 - u) * slide * w
    M = np.float32([[1, 0, dx], [0, 1, 0]])
    ch = cv2.warpAffine(inc, M, (w, h), borderMode=cv2.BORDER_REFLECT_101); m = cv2.warpAffine(mask_in.astype(np.float32), M, (w, h)) * u
    out = _mix(pa, ch, m)
    if rim is not None:
        edge = cv2.GaussianBlur(np.clip(cv2.dilate(m, np.ones((9, 9), np.uint8)) - m, 0, 1), (0, 0), 6)
        out = screen(out, edge[..., None] * np.float32(rim) * 1.6)
    return _u8(out)

def silhouette_fill(pa, inc, k, mask_out=None, color=(0, 0, 0), bg=(245, 245, 245)):
    """Silhouette / shadow fill: the outgoing subject turns solid, fills with the next shot, then the shape expands."""
    h, w = pa.shape[:2]; m = mask_out if mask_out is not None else _main_shape(_luma_key(pa))
    flat = np.zeros_like(pa, np.float32) + np.float32(bg); sil = np.zeros_like(pa, np.float32) + np.float32(color)
    if k < 0.35:
        a = _ease(k / 0.35); graph = _mix(flat, sil, m); return _u8(_mix(pa, graph, a))
    ys, xs = np.nonzero(m > 0.5); cx, cy = (xs.mean(), ys.mean()) if len(xs) else (w / 2, h / 2)
    s = 1 + 9 * _ease(max(0, (k - 0.6) / 0.4)) ** 2
    mm = cv2.warpAffine(m.astype(np.float32), cv2.getRotationMatrix2D((cx, cy), 0, s), (w, h))
    return _u8(_mix(flat, inc, mm))

def eye_dive(pa, inc, k, center=None, hue=None, max_zoom=14.0, r0=0.012):
    """Eye / pupil dive: zoom into the eye, the pupil opens onto the next scene. center = [x,y] (0-1) or hue = iris colour."""
    h, w = pa.shape[:2]
    if center is None and hue:
        pts = hue_blobs(pa, hue, 1, 30); center = (pts[0][0] / w, pts[0][1] / h) if pts else (0.5, 0.5)
    cx, cy = (center or (0.5, 0.5))[0] * w, (center or (0.5, 0.5))[1] * h
    e = _ease(k); s = max_zoom ** e; A = _scale_about(pa, s, cx, cy)
    x, y = _grid(h, w); r = np.hypot(x - cx, y - cy); R = r0 * w * s * (1 + 6 * max(0, e - 0.5))
    hole = np.clip((R - r) / (0.25 * R + 2), 0, 1)
    B = _scale_about(inc, 1.35 - 0.35 * e, cx, cy)
    out = _mix(A, B, hole); return _u8(zoom_blur(_u8(out), 0.05 * (1 - abs(2 * k - 1)))) if 0.15 < k < 0.85 else _u8(out)

def path_wipe(pa, inc, k, p0=(0.2, 0.9), p1=(0.8, 0.1), color=(255, 230, 180), width=6, soft=2.0):
    """Action-line / weapon wipe: a slash line (p0->p1, along the blade/limb) sweeps across with an energy streak."""
    h, w = pa.shape[:2]; x, y = _grid(h, w); a = np.array([p0[0] * w, p0[1] * h]); b = np.array([p1[0] * w, p1[1] * h])
    t_ = (b - a) / (np.linalg.norm(b - a) + 1e-6); nrm = np.array([-t_[1], t_[0]])
    dist = (x - a[0]) * nrm[0] + (y - a[1]) * nrm[1]
    corners = [(0, 0), (w, 0), (0, h), (w, h)]; ds = [(cx - a[0]) * nrm[0] + (cy - a[1]) * nrm[1] for cx, cy in corners]
    lo, hi = min(ds), max(ds); edge = lo + (hi - lo) * _ease(k)
    m = np.clip((edge - dist) / soft, 0, 1); out = _mix(pa, inc, m)
    streak = np.exp(-((dist - edge) / (width * w / 1920)) ** 2) * (1 - abs(2 * k - 1)) ** 0.5
    glowm = cv2.GaussianBlur(streak, (0, 0), 8 * w / 1920) * 1.5 + streak
    return _u8(screen(out, glowm[..., None] * np.float32(color)))

def ghost_trail(pa, inc, k, mask_out=None, copies=4, offset=(0.05, 0.0), tints=((255, 255, 80), (255, 80, 255)), state=None):
    """Freeze-frame echo / ghost trail: the last pose freezes and leaves fading copies as the next shot enters."""
    if state is not None:
        if "frz" not in state: state["frz"] = pa.copy(); state["m"] = mask_out
        frz, m = state["frz"], state["m"]
    else: frz, m = pa, mask_out
    if m is None: m = np.full(pa.shape[:2], 0.45, np.float32); tints = None     # no mask: whole-frame ghosts, untinted
    h, w = pa.shape[:2]; e = _ease(k); out = inc.astype(np.float32)
    for i in range(copies, 0, -1):
        dx, dy = offset[0] * w * i * e, offset[1] * h * i * e; M = np.float32([[1, 0, dx], [0, 1, dy]])
        g = cv2.warpAffine(frz, M, (w, h), borderMode=cv2.BORDER_REFLECT_101).astype(np.float32); gm = cv2.warpAffine(m.astype(np.float32), M, (w, h))
        if tints: g = g * 0.5 + np.float32(tints[i % len(tints)]) * 0.5
        out = _mix(out, g, gm * (1 - e) * (1 - i / (copies + 1)))
    out = _mix(out, frz, m * max(0, 1 - 1.6 * e)); return _u8(out)

def page_curl(pa, inc, k, corner="bottom_right", back=(235, 235, 240)):
    """Page curl: the old shot peels away from a corner like a manga page (flat fold approximation with shading)."""
    h, w = pa.shape[:2]; x, y = _grid(h, w)
    c = {"bottom_right": (w, h), "bottom_left": (0, h), "top_right": (w, 0), "top_left": (0, 0)}[corner]; o = (w - c[0], h - c[1])
    d = np.array([o[0] - c[0], o[1] - c[1]], np.float32); Ld = np.linalg.norm(d); d /= Ld
    s = (x - c[0]) * d[0] + (y - c[1]) * d[1]; f = _ease(k) * Ld * 0.62
    out = np.where((s < f)[..., None], inc, pa).astype(np.float32)
    fw = 0.45 * f; flap = (s >= f) & (s < f + fw)                    # back of the page curling over the remaining picture
    mx = x - 2 * (s - f) * d[0]; my = y - 2 * (s - f) * d[1]
    bk = _remap(pa, mx, my).astype(np.float32) * 0.45 + np.float32(back) * 0.55
    shade = np.clip(1 - (s - f) / (fw + 1e-3), 0, 1)[..., None]
    out = np.where(flap[..., None], bk * (0.75 + 0.25 * shade), out)
    sh = np.exp(-((s - f - fw) / (22 * w / 1920)) ** 2) * (s > f + fw) * 0.5
    return _u8(out * (1 - sh[..., None]))

def bulge(img, amount=0.6, center=(0.5, 0.5)):
    """Fisheye bulge (amount > 0) or pinch (amount < 0)."""
    h, w = img.shape[:2]; x, y = _grid(h, w); cx, cy = center[0] * w, center[1] * h; R = np.hypot(w, h) / 2
    dx, dy = (x - cx) / R, (y - cy) / R; r = np.hypot(dx, dy) + 1e-6; rr = r ** (1 + amount) if amount >= 0 else r ** (1 / (1 - amount))
    f = rr / r; return _remap(img, cx + dx * f * R, cy + dy * f * R)
def bulge_cut(pa, inc, k, amount=1.2, center=(0.5, 0.5)):
    """Optics bulge on the cut: lens balloons into the hit, then relaxes on the new shot."""
    a = amount * (1 - abs(2 * k - 1)) ** 1.5; return bulge(pa if k < 0.5 else inc, a, center)

def _warp_field(h, w, scale, seed, t):
    n1 = _noise(h // 4, w // 4, scale, seed); n2 = _noise(h // 4, w // 4, scale, seed + 7)
    ph = 2 * np.pi * t; fx_ = np.sin(n1 * 6.283 + ph); fy_ = np.cos(n2 * 6.283 + ph)
    return cv2.resize(fx_, (w, h)), cv2.resize(fy_, (w, h))
def liquid_morph(pa, inc, k, amp=40, scale=0.12, jagged=False, seed=3):
    """Turbulence / liquid wave warp: the picture melts and re-forms as the next shot. jagged = electric/rage."""
    h, w = pa.shape[:2]; x, y = _grid(h, w); a = amp * w / 1920 * np.sin(np.pi * k)
    fx_, fy_ = _warp_field(h, w, scale / (3 if jagged else 1), seed, k * (3 if jagged else 1))
    if jagged: fx_, fy_ = np.sign(fx_) * np.abs(fx_) ** 0.3, np.sign(fy_) * np.abs(fy_) ** 0.3
    A = _remap(pa, x + a * fx_, y + a * fy_); B = _remap(inc, x - a * fx_, y - a * fy_)
    return _u8(_mix(A, B, _ease((k - 0.3) / 0.4)))

def twirl(img, angle, radius=0.6, center=(0.5, 0.5)):
    h, w = img.shape[:2]; x, y = _grid(h, w); cx, cy = center[0] * w, center[1] * h; R = radius * np.hypot(w, h) / 2
    dx, dy = x - cx, y - cy; r = np.hypot(dx, dy); f = np.clip(1 - r / R, 0, 1) ** 2; th = np.radians(angle) * f
    c, s = np.cos(th), np.sin(th); return _remap(img, cx + dx * c - dy * s, cy + dx * s + dy * c)
def twirl_tr(pa, inc, k, deg=180, radius=0.7):
    """Twirl / vortex: the frame winds into a spiral and unwinds as the next shot."""
    if k < 0.5: return twirl(pa, deg * _ease(2 * k), radius)
    return twirl(inc, -deg * (1 - _ease(2 * k - 1)), radius)

def kaleido_cut(pa, inc, k, segments=6, spin=60):
    """Kaleidoscope fracture over the cut (4-8 frames)."""
    src = pa if k < 0.5 else inc; a = 1 - abs(2 * k - 1)
    return _u8(_mix(src, kaleidoscope(src, segments, rot=spin * k), min(1, 1.6 * a)))

def slit_stretch(pa, inc, k, axis="h"):
    """Slit-scan streak stretch: the frame stretches into colour streaks from the centre line, then snaps open as the next shot."""
    src = pa if k < 0.5 else inc; h, w = src.shape[:2]; u = _ease(2 * k) if k < 0.5 else 1 - _ease(2 * k - 1)
    x, y = _grid(h, w)
    if axis == "h":
        half = (1 - u) * w / 2 + 1; mx = np.clip(x, w / 2 - half, w / 2 + half); return _remap(src, mx, y)
    half = (1 - u) * h / 2 + 1; my = np.clip(y, h / 2 - half, h / 2 + half); return _remap(src, x, my)

def datamosh(pa, inc, k, state=None, release=0.65):
    """Datamosh / P-frame bleed: the old frame's pixels are dragged by the new shot's motion. Needs a moving incoming clip; starts on the cut."""
    if state is None: return inc
    h, w = inc.shape[:2]; g = cv2.cvtColor(cv2.resize(inc, (w // 3, h // 3)), cv2.COLOR_BGR2GRAY)
    if "base" not in state: state.update(base=pa.copy(), prev=g, dis=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST)); return pa
    fl = state["dis"].calc(state["prev"], g, None); state["prev"] = g
    fl = cv2.resize(fl, (w, h)) * 3; x, y = _grid(h, w)
    state["base"] = _remap(state["base"], x - fl[..., 0], y - fl[..., 1])
    return _u8(_mix(state["base"], inc, _ease((k - release) / (1 - release))))

def pixel_sort(img, thresh=0.55, axis="v", reverse=False, amount=1.0, scale=0.5):
    """Pixel sort / data tear: bright runs are sorted into streaks (vectorised, run at `scale`)."""
    h, w = img.shape[:2]; sm = cv2.resize(img, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
    if axis == "v": sm = np.ascontiguousarray(sm.transpose(1, 0, 2))
    L = cv2.cvtColor(sm, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255; m = L > thresh
    st = m.copy(); st[:, 1:] &= ~m[:, :-1]; seg = np.cumsum(st.ravel()).reshape(m.shape)
    flat = sm.reshape(-1, 3); idx = np.flatnonzero(m.ravel()); key = L.ravel()[idx] * (-1 if reverse else 1)
    order = np.lexsort((key, seg.ravel()[idx])); out = flat.copy(); out[idx] = flat[idx][order]; out = out.reshape(sm.shape)
    mm = m.astype(np.float32)
    if axis == "v": out = out.transpose(1, 0, 2); mm = mm.T
    up = cv2.resize(out, (w, h), interpolation=cv2.INTER_NEAREST); mu = cv2.resize(mm, (w, h), interpolation=cv2.INTER_NEAREST) * amount
    return _u8(_mix(img, up, mu))
def pixel_sort_tr(pa, inc, k, axis="v", reverse=False):
    """Pixel-sort transition: the threshold drops into the cut and rises out of it."""
    a = 1 - abs(2 * k - 1); return pixel_sort(pa if k < 0.5 else inc, 1 - 0.75 * a, axis, reverse)

def vhs(img, t=0.0, strength=0.6, seed=0):
    """CRT/VHS tracking: chroma bleed, line jitter, a rolling tracking band, snow, soft scanlines."""
    h, w = img.shape[:2]; rs = np.random.RandomState(int(t * 30) + seed); f = img.astype(np.float32)
    sh = int(4 * strength * w / 1920) + 1; f[..., 2] = np.roll(f[..., 2], sh, 1); f[..., 0] = np.roll(f[..., 0], -sh, 1)
    band_y = int((t * 0.35 % 1.2 - 0.1) * h); bh = int(0.06 * h)
    rows = np.arange(h); jit = (rs.rand(h) < 0.02 * strength) * rs.randint(-20, 20, h) * w / 1920
    inb = (rows > band_y) & (rows < band_y + bh); jit = jit + inb * rs.randint(-30, 30, h) * strength * w / 1920
    x, y = _grid(h, w); f = _remap(f, x - jit[:, None].astype(np.float32), y)
    f[inb] = f[inb] * 0.75 + rs.rand(inb.sum(), w, 1) * 120 * strength
    f += (rs.rand(h, w, 1) - 0.5) * 30 * strength; f[::3] *= 1 - 0.18 * strength
    return _u8(cv2.GaussianBlur(f, (3, 1), 0))
def vhs_roll(pa, inc, k, strength=1.0):
    """VHS tracking roll: the picture rolls vertically through a tape glitch into the next shot."""
    src = pa if k < 0.5 else inc; a = 1 - abs(2 * k - 1); h = src.shape[0]
    rolled = np.roll(src, int((k if k < 0.5 else k - 1) * h * 0.9), 0); return vhs(rolled, k * 3, strength * (0.4 + 0.6 * a))

def halation_burn(pa, inc, k, color=(40, 120, 255), peak=3.0):
    """Halation / exposure burn: light blooms with a red-orange halo until it washes out, then settles on the new shot."""
    src = pa if k < 0.5 else inc; a = (1 - abs(2 * k - 1)) ** 1.5; f = src.astype(np.float32) * (1 + (peak - 1) * a)
    hi = np.clip(f.mean(2) - 150, 0, None)[..., None] / 105; halo = cv2.GaussianBlur(hi * np.float32(color), (0, 0), 25 * src.shape[1] / 1920)
    f = screen(np.clip(f, 0, 255), halo * (0.6 + 1.4 * a)); return _u8(bloom(_u8(f), 0.5 + 1.0 * a))

def luma_fade(pa, inc, k, mode="shadows", soft=0.12):
    """Luma fade: the outgoing shot dissolves by brightness. shadows = darks vanish first (hopeful); highlights = brights first (somber)."""
    L = cv2.cvtColor(pa, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
    if mode == "highlights": L = 1 - L
    th = -soft + (1 + 2 * soft) * _ease(k); m = np.clip((th - L) / soft + 0.5, 0, 1); return _u8(_mix(pa, inc, m))

def shatter(pa, inc, k, cells=26, seed=5, spread=0.5):
    """Glass shatter: the frame breaks into shards that fly out and fall, revealing the next shot."""
    h, w = pa.shape[:2]; rs = np.random.RandomState(seed); pts = rs.rand(cells, 2) * [w, h]
    sh, sw = h // 6, w // 6; yy, xx = np.mgrid[0:sh, 0:sw]; d = (xx[..., None] * 6 - pts[:, 0]) ** 2 + (yy[..., None] * 6 - pts[:, 1]) ** 2
    lab = cv2.resize(np.argmin(d, 2).astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST)
    e = _ease(k) ** 1.3; out = inc.astype(np.float32); cxy = np.array([w / 2, h / 2])
    for i in range(cells):
        m = (lab == i).astype(np.float32)
        if e > 0:
            v = (pts[i] - cxy) / np.linalg.norm([w, h]) * spread * w; dx, dy = v * e * 2 + [0, 0.8 * h * e ** 2]; rot = (rs.rand() - 0.5) * 140 * e
            M = cv2.getRotationMatrix2D((float(pts[i][0]), float(pts[i][1])), rot, 1 - 0.3 * e); M[:, 2] += [dx, dy]
            piece = cv2.warpAffine(pa, M, (w, h)); m = cv2.warpAffine(m, M, (w, h))
        else: piece = pa
        out = _mix(out, piece, m * (1 - max(0, e - 0.75) / 0.25))
    edges = cv2.Canny(lab, 0, 1) if e < 0.15 else None
    if edges is not None: out = screen(out, cv2.GaussianBlur(edges.astype(np.float32), (0, 0), 1.5)[..., None] * (1 - e / 0.15) * 1.5)
    return _u8(out)

def pixelate_tr(pa, inc, k, max_block=64):
    """Mosaic: blocks grow into the cut and resolve out of it."""
    src = pa if k < 0.5 else inc; h, w = src.shape[:2]; b = int(1 + (max_block * w / 1920) * np.sin(np.pi * k))
    if b <= 1: return src
    sm = cv2.resize(src, (max(1, w // b), max(1, h // b)), interpolation=cv2.INTER_AREA); return cv2.resize(sm, (w, h), interpolation=cv2.INTER_NEAREST)

def matte_wipe(pa, inc, k, mode="noise", angle=0.0, soft=0.08, scale=0.08, color=None, seed=11):
    """Matte wipe: noise (ink bleed / smoke reveal), linear (gradient wipe at `angle`) or radial (from the centre). color = glowing edge."""
    h, w = pa.shape[:2]
    if mode == "noise": M = _noise(h, w, scale, seed)
    elif mode == "radial": x, y = _grid(h, w); M = np.hypot(x - w / 2, y - h / 2) / (np.hypot(w, h) / 2)
    else:
        x, y = _grid(h, w); a = np.radians(angle); M = ((x - w / 2) * np.cos(a) + (y - h / 2) * np.sin(a)); M = (M - M.min()) / (M.max() - M.min())
    th = -soft + (1 + 2 * soft) * _ease(k); m = np.clip((th - M) / soft + 0.5, 0, 1); out = _mix(pa, inc, m)
    if color is not None: out = screen(out, (np.exp(-((M - th) / (soft * 0.5)) ** 2))[..., None] * np.float32(color) * 1.3)
    return _u8(out)

# ================================ LOOKS ==================================
def rack_focus(img, t, mask=None, dur=0.6, start=12.0, end=0.0, target="fg"):
    """Rack focus: blur pulls from `start` to `end` px over `dur` s; with a mask the subject stays sharp (target fg) or the background does (bg)."""
    s = (start + (end - start) * _ease(t / max(dur, 1e-3))) * img.shape[1] / 1920
    if s < 0.4: return img
    bl = cv2.GaussianBlur(img, (0, 0), s)
    if mask is None: return bl
    m = mask if target == "fg" else 1 - mask; return _u8(_mix(bl, img, m))

def depth_parallax(img, t, mask=None, amp=0.012, speed=0.5):
    """2.5D relief (approximation, no depth AI): subject mask + lower-is-nearer gradient as depth, gentle camera drift."""
    h, w = img.shape[:2]; x, y = _grid(h, w); depth = 0.4 * (y / h)
    if mask is not None: depth = depth + 0.6 * cv2.GaussianBlur(mask.astype(np.float32), (0, 0), 6)
    dx = amp * w * np.sin(2 * np.pi * speed * t); dy = 0.5 * amp * h * np.cos(2 * np.pi * speed * t)
    return _remap(img, x - dx * depth, y - dy * depth)

def tilt_shift(img, t=0.0, center=0.5, band=0.16, blur=10.0, sat=1.3):
    """Tilt-shift miniature: sharp horizontal band, blurred top/bottom, boosted saturation."""
    h, w = img.shape[:2]; y = np.arange(h, dtype=np.float32)[:, None] / h; m = np.clip((np.abs(y - center) - band / 2) / 0.18, 0, 1)
    bl = cv2.GaussianBlur(img, (0, 0), blur * w / 1920); out = _mix(img, bl, m)
    hsv = cv2.cvtColor(_u8(out), cv2.COLOR_BGR2HSV).astype(np.float32); hsv[..., 1] = np.clip(hsv[..., 1] * sat, 0, 255)
    return cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)

def prism_edges(img, t=0.0, inner=0.5, segments=6, spin=15.0):
    """Prism edge refraction: kaleidoscopic outer ring, clear centre (subject stays readable)."""
    h, w = img.shape[:2]; x, y = _grid(h, w); r = np.hypot((x - w / 2) / (w / 2), (y - h / 2) / (h / 2))
    m = np.clip((r - inner) / 0.25, 0, 1); k_ = kaleidoscope(img, segments, rot=spin * t); return _u8(_mix(img, k_, m))

def cel_bands(img, t=0.0, levels=5, palette=None):
    """Posterize / cel banding: flat tone bands; palette = a PALETTES name for a graphic gradient-map look."""
    q = np.floor(img.astype(np.float32) / 256 * levels) * (255 / max(levels - 1, 1)); q = _u8(q)
    return gradient_map(q, PALETTES[palette]) if palette else q

def paint_smear(img, t=0.0, amount=0.6):
    """Oil / paint smear: edge-preserving stylisation (painterly), mixed by `amount`."""
    h, w = img.shape[:2]; sm = cv2.resize(img, (w // 2, h // 2)); st = cv2.stylization(sm, sigma_s=40 + 60 * amount, sigma_r=0.35 + 0.2 * amount)
    return _u8(_mix(img, cv2.resize(st, (w, h)), min(1, amount * 1.2)))

def heat_haze(img, t, region=(0.0, 1.0), amp=5.0, speed=1.2, mask=None):
    """Heat haze: rising shimmer. region = (y0, y1) band (0-1) or a mask (above fire)."""
    h, w = img.shape[:2]; x, y = _grid(h, w); n = _noise(h // 4, w // 4, 0.05, 21)
    sc = int(t * speed * h / 4) % (h // 4); n = np.roll(n, -sc, 0); d = cv2.resize(np.sin(n * 12.57 + t * 6), (w, h)) * amp * w / 1920
    if mask is not None: d = d * cv2.GaussianBlur(mask.astype(np.float32), (0, 0), 12)
    else:
        yy = y / h; d = d * np.clip(np.minimum(yy - region[0], region[1] - yy) / 0.05, 0, 1)
    return _remap(img, x + d, y + 0.5 * d)

def shockwave(img, t, t_hit=0.0, center=(0.5, 0.5), speed=1.4, width=0.05, amp=22.0, flash=True):
    """Shockwave ripple from an impact point: expanding displacement ring + 2-frame exposure flash."""
    dt = t - t_hit
    if dt < 0 or dt > 0.9: return img
    h, w = img.shape[:2]; x, y = _grid(h, w); cx, cy = center[0] * w, center[1] * h; D = np.hypot(w, h)
    dx, dy = x - cx, y - cy; r = np.hypot(dx, dy) + 1e-3; R = speed * dt * D; wd = width * D
    off = amp * w / 1920 * np.exp(-((r - R) / wd) ** 2) * np.exp(-dt / 0.35)
    out = _remap(img, x - dx / r * off, y - dy / r * off)
    if flash and dt < 2 / 60: out = _u8(out.astype(np.float32) * 1.45)
    return out

def caustics(img, t, strength=0.35, color=(255, 235, 140), scale=1.0):
    """Caustics / underwater shimmer: animated refracted-light web, added in a cool tint."""
    h, w = img.shape[:2]; sh, sw = h // 4, w // 4; y, x = np.mgrid[0:sh, 0:sw].astype(np.float32) / (sw / 22 / scale)
    v = np.zeros((sh, sw), np.float32)
    for i, (a, b) in enumerate([(1.0, 0.7), (-0.8, 1.1), (0.4, -1.3)]):
        v += np.sin(x * a * 2.1 + y * b * 1.7 + t * (1.1 + 0.3 * i) + np.sin(y * 1.3 + t * 0.7) * 1.5)
    c = np.clip(1 - np.abs(v) / 1.2, 0, 1) ** 3; c = cv2.resize(c, (w, h), interpolation=cv2.INTER_CUBIC)
    return _u8(img.astype(np.float32) + c[..., None] * np.float32(color) * strength)

def smoke(img, t, color=(25, 25, 25), density=0.5, mode="multiply", speed=0.06, seed=31):
    """Smoke / ink drift overlay: procedural fractal smoke (multiply = black ink, screen = glowing coloured smoke)."""
    h, w = img.shape[:2]; n1 = _noise(h // 4, w // 4, 0.25, seed, 4); n2 = _noise(h // 4, w // 4, 0.12, seed + 1, 3)
    o = int(t * speed * w / 4) % (w // 4); n = 0.6 * np.roll(n1, o, 1) + 0.4 * np.roll(n2, -o // 2, 1)
    m = cv2.resize(np.clip((n - 0.45) / 0.35, 0, 1), (w, h), interpolation=cv2.INTER_CUBIC) * density
    if mode == "screen": return _u8(screen(img, m[..., None] * np.float32(color)))
    return _u8(_mix(img, np.zeros_like(img, np.float32) + np.float32(color), m))

_ATLAS = {}
def ascii_art(img, t=0.0, cell=12, chars=" .:-=+*#%@", color=None, mix=1.0):
    """ASCII / terminal look: each cell becomes a character by brightness (color = mono tint, else source colour)."""
    h, w = img.shape[:2]; cs = max(6, int(cell * w / 1920)); key = (cs, chars)
    if key not in _ATLAS:
        at = np.zeros((len(chars), cs, cs), np.float32)
        for i, ch in enumerate(chars):
            g = np.zeros((cs, cs), np.uint8); cv2.putText(g, ch, (1, cs - 2), cv2.FONT_HERSHEY_SIMPLEX, cs / 24, 255, 2 if cs >= 10 else 1, cv2.LINE_AA); at[i] = g / 255
        _ATLAS[key] = at
    at = _ATLAS[key]; gh, gw = h // cs, w // cs; sm = cv2.resize(img, (gw, gh), interpolation=cv2.INTER_AREA)
    L = cv2.cvtColor(sm, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255; idx = np.clip((L * (len(chars) - 1)).round().astype(int), 0, len(chars) - 1)
    tiles = at[idx].transpose(0, 2, 1, 3).reshape(gh * cs, gw * cs); tiles = cv2.resize(tiles, (w, h), interpolation=cv2.INTER_NEAREST)
    col = np.zeros_like(img, np.float32) + np.float32(color) if color is not None else np.clip(cv2.resize(sm, (w, h), interpolation=cv2.INTER_NEAREST).astype(np.float32) * 2.2 + 40, 0, 255)
    return _u8(_mix(img, tiles[..., None] * col + img.astype(np.float32) * 0.12, mix))

def hud(img, t, style="rec", color=(80, 255, 120)):
    """HUD / viewfinder: corner brackets + REC dot (rec/camcorder) or a scope crosshair. Graphic overlay only; use when asked."""
    out = img.copy(); h, w = img.shape[:2]; c = tuple(int(v) for v in color); m = int(0.05 * w); L = int(0.06 * w); th = max(2, int(3 * w / 1920))
    for (x0, y0, sx, sy) in [(m, m, 1, 1), (w - m, m, -1, 1), (m, h - m, 1, -1), (w - m, h - m, -1, -1)]:
        cv2.line(out, (x0, y0), (x0 + sx * L, y0), c, th, cv2.LINE_AA); cv2.line(out, (x0, y0), (x0, y0 + sy * L), c, th, cv2.LINE_AA)
    if style in ("rec", "camcorder"):
        if int(t * 2) % 2 == 0: cv2.circle(out, (m + int(0.03 * w), m + int(0.045 * w)), int(0.009 * w), (40, 40, 255), -1, cv2.LINE_AA)
        if style == "camcorder":
            tc = f"{int(t // 60):02d}:{int(t % 60):02d}:{int((t * 30) % 30):02d}"; cv2.putText(out, tc, (w - m - int(0.16 * w), h - m - int(0.02 * w)), cv2.FONT_HERSHEY_SIMPLEX, w / 1400, c, th, cv2.LINE_AA)
    if style == "scope":
        cx, cy = w // 2, h // 2; r = int(0.12 * h); cv2.circle(out, (cx, cy), r, c, th, cv2.LINE_AA)
        for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)]: cv2.line(out, (cx + dx * r // 3, cy + dy * r // 3), (cx + dx * int(r * 1.4), cy + dy * int(r * 1.4)), c, th, cv2.LINE_AA)
    return _u8(screen(img, cv2.GaussianBlur(out.astype(np.float32) - img.astype(np.float32), (0, 0), 3) * 0.6 + (out.astype(np.float32) - img.astype(np.float32))))

def time_displace(img, t, state=None, frames=8, map="luma"):
    """Time displacement: bright areas show the present, dark areas lag behind (or a noise map): liquid-time smear."""
    if state is None: return img
    q = state.setdefault("q", []); q.append(img)
    if len(q) > frames: q.pop(0)
    if len(q) < 2: return img
    h, w = img.shape[:2]
    M = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255 if map == "luma" else _noise(h, w, 0.2, 41)
    idx = np.clip(((1 - cv2.GaussianBlur(M, (0, 0), 4)) * (len(q) - 1)).round().astype(int), 0, len(q) - 1)
    stack = np.stack(q[::-1]); return np.take_along_axis(stack, idx[None, ..., None].repeat(3, 3), 0)[0]

def crt_grille(img, t=0.0, strength=0.35, curvature=0.06, flicker=0.03):
    """CRT phosphor grille: RGB sub-pixel triads, scanlines, tube curvature, glow, 60 Hz flicker."""
    h, w = img.shape[:2]; f = bulge(img, curvature).astype(np.float32); p = max(3, int(3 * w / 1920))
    tri = np.zeros((1, w, 3), np.float32) + 1 - strength
    for c, ch in enumerate([2, 1, 0]): tri[0, c * p // 3::p, ch] = 1 + strength
    f = f * tri; f[::max(2, p)] *= 1 - 0.6 * strength; f *= 1 - flicker * (0.5 + 0.5 * np.sin(t * 2 * np.pi * 7.5))
    return _u8(bloom(_u8(f), 0.5))

def droste(img, t=0.0, scale=0.7, n=5, rot=6.0, spin=12.0):
    """Infinity mirror / Droste: nested copies shrinking into the centre, each slightly rotated."""
    h, w = img.shape[:2]; out = img.copy()
    for i in range(1, n + 1):
        s = scale ** i; small = _scale_about(img, s, w / 2, h / 2, rot * i + spin * t)
        M = cv2.getRotationMatrix2D((w / 2, h / 2), rot * i + spin * t, s); m = cv2.warpAffine(np.ones((h, w), np.float32), M, (w, h))
        out = _u8(_mix(out, small, m))
    return out

def color_isolate(img, t=0.0, hue="red", amount=1.0):
    """Selective colour pop (Sin City): black and white except one hue family."""
    g = cv2.cvtColor(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR); m = hue_range_mask(img, hue)
    return _u8(_mix(img, _mix(g, img, m), amount))

def film_frame(img, t=0.0, style="16mm", jitter=True):
    """Film border (Super 8 / 16 mm): rounded gate, sprocket holes, gate weave. Adds borders: only when asked (no-black-bars rule)."""
    h, w = img.shape[:2]; rs = np.random.RandomState(int(t * 12)); f = img.copy()
    if jitter: f = cv2.warpAffine(f, np.float32([[1, 0, rs.randint(-2, 3)], [0, 1, rs.randint(-2, 3)]]), (w, h), borderMode=cv2.BORDER_REFLECT_101)
    m = np.zeros((h, w), np.uint8); gx, gy = int(0.07 * w), int(0.04 * h); r = int(0.03 * h)
    cv2.rectangle(m, (gx + r, gy), (w - gx - r, h - gy), 255, -1); cv2.rectangle(m, (gx, gy + r), (w - gx, h - gy - r), 255, -1)
    for cx in (gx + r, w - gx - r):
        for cy in (gy + r, h - gy - r): cv2.circle(m, (cx, cy), r, 255, -1)
    m = cv2.GaussianBlur(m, (0, 0), 2).astype(np.float32) / 255; base = np.zeros_like(img, np.float32) + np.float32((18, 22, 26))
    out = _mix(base, f, m)
    hh = int(0.05 * h); hw = int(0.022 * w); off = int((t * 24 * 0.3) % 1 * hh * 2) if jitter else 0
    for y0 in range(-hh * 2 + off, h, hh * 2):
        for x0 in (int(0.022 * w), w - int(0.044 * w)): cv2.rectangle(out, (x0, y0), (x0 + hw, y0 + hh), (200, 205, 210), -1)
    return _u8(out)

def manga_layout(imgs, n_open=None, border=10, bg=(255, 255, 255), layout="diag4"):
    """Split-screen manga panels (standalone helper): up to 4 frames in diagonal panels; n_open = panels shown so far (one per beat)."""
    h, w = imgs[0].shape[:2]; out = np.zeros_like(imgs[0], np.float32) + np.float32(bg); n_open = len(imgs) if n_open is None else n_open
    sk = int(0.08 * w)
    polys = {"diag4": [[(0, 0), (w // 2 + sk, 0), (w // 2 - sk, h // 2), (0, h // 2)], [(w // 2 + sk, 0), (w, 0), (w, h // 2), (w // 2 - sk, h // 2)],
                        [(0, h // 2), (w // 2 - sk, h // 2), (w // 2 - 2 * sk, h), (0, h)], [(w // 2 - sk, h // 2), (w, h // 2), (w, h), (w // 2 - 2 * sk, h)]]}[layout]
    for i, (im, pg) in enumerate(zip(imgs, polys)):
        if i >= n_open: break
        m = np.zeros((h, w), np.uint8); cv2.fillPoly(m, [np.int32(pg)], 255); m = cv2.erode(m, np.ones((border, border), np.uint8))
        out = _mix(out, im, m.astype(np.float32) / 255)
    return _u8(out)

# ================================ REGISTRY ================================
# name: (function, two_shot, needs)  needs: "mask_in" / "mask_out" (subject masks), "state" (per-transition memory), "at_cut" (starts on the cut frame)
# ============== v1.9.0: reference-learned transitions + looks (EDIT Reels breakdown, 2026-12-11) ==============
# Opt-in by name only; nothing here runs unless an edl asks for it. Fast paths: uint8 + cv2, blurs at quarter size.
def _rounded_rect_mask(h, w, x0, y0, x1, y1, r):
    m = np.zeros((h, w), np.uint8); x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1); r = int(max(0, min(r, (x1 - x0) // 2, (y1 - y0) // 2)))
    if x1 <= x0 or y1 <= y0: return m
    cv2.rectangle(m, (x0 + r, y0), (x1 - r, y1), 255, -1, cv2.LINE_AA); cv2.rectangle(m, (x0, y0 + r), (x1, y1 - r), 255, -1, cv2.LINE_AA)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)):
        if r > 0: cv2.circle(m, (cx, cy), r, 255, -1, cv2.LINE_AA)
    return m
def flash_in(pa, inc, k, hold=0.2, decay=1.0, blur=0.0, angle=0.0, color=(255, 255, 255)):
    """Flash-in (R1 Solo Leveling): outgoing burns up to white, a short pure-white hold on the cut, then the incoming
    shot fades up FROM white with an exposure boost (and optional motion blur along `angle`) that decays.
    hold = fraction of the transition held white; decay = 1 normal, >1 longer white tail; blur = 0..1 (x ~120 px)."""
    a0, a1 = 0.5 - hold / 2, 0.5 + hold / 2; col = np.full_like(pa, 0); col[:] = color
    if k < a0:
        w = (k / max(a0, 1e-3)) ** 3; return cv2.addWeighted(pa, 1.0 - float(w), col, float(w), 0.0)
    if k <= a1: return col
    u = (k - a1) / max(1e-3, 1 - a1); w = float((1 - u) ** (2.2 / max(decay, 0.2)))
    img = cv2.convertScaleAbs(inc, alpha=1.0 + 0.8 * w)
    if blur > 0 and w > 0.05: img = directional_blur(img, max(1, int(120 * blur * w * img.shape[1] / 1920)), angle)
    return cv2.addWeighted(img, 1.0 - w, col, w, 0.0)
_WIN = {}
def _window_masks(h, w, shape, n, radius, seed):
    key = (h, w, shape, n, radius, seed)
    if key in _WIN: return _WIN[key]
    ms = []
    if shape == "box":
        ms = [_rounded_rect_mask(h, w, w * 0.22, h * 0.2, w * 0.78, h * 0.8, radius)]
    elif shape in ("band_h", "band_v"):
        m = np.zeros((h, w), np.uint8)
        if shape == "band_h": m[int(h / 3):int(2 * h / 3)] = 255
        else: m[:, int(w / 3):int(2 * w / 3)] = 255
        ms = [m]
    elif shape == "strips":
        for i in range(n):
            m = np.zeros((h, w), np.uint8); m[:, int(i * w / n):int((i + 1) * w / n)] = 255; ms.append(m)
        order = [n // 2] + [x for p in zip(range(n // 2 - 1, -1, -1), range(n // 2 + 1, n)) for x in p]; order += [i for i in range(n) if i not in order]; ms = [ms[i] for i in order]
    elif shape == "diag":
        bw = w / max(n, 1) * 1.15
        for i in range(n):
            m = np.zeros((h, w), np.uint8); cx = (i + 0.5) * w / n; s = 1 if i % 2 else -1
            pts = np.int32([[cx - bw / 2 - s * h * 0.35, 0], [cx + bw / 2 - s * h * 0.35, 0], [cx + bw / 2 + s * h * 0.35, h], [cx - bw / 2 + s * h * 0.35, h]])
            cv2.fillConvexPoly(m, pts, 255, cv2.LINE_AA); ms.append(m)
    else:                                                                    # "chevron" / "mosaic": angled panels tiling the frame
        rs = np.random.RandomState(seed); xs = np.linspace(0, w, n + 1); tilt = h * 0.42
        for i in range(n):
            m = np.zeros((h, w), np.uint8); sl = tilt * (1 if i % 2 == 0 else -1) * (0.7 + 0.6 * rs.rand())
            pts = np.int32([[xs[i] - sl / 2, 0], [xs[i + 1] - sl / 2, 0], [xs[i + 1] + sl / 2, h], [xs[i] + sl / 2, h]])
            cv2.fillConvexPoly(m, pts, 255, cv2.LINE_AA); ms.append(m)
        order = list(range(n)); rs.shuffle(order); ms = [ms[i] for i in order]
    _WIN[key] = ms; return ms
def window_reveal(pa, inc, k, shape="mosaic", n=5, gap=6, border=(0, 0, 0), radius=28, resolve=0.85, expand=True, seed=2):
    """Shape windows (R2 Black Clover, R7, R8): the incoming shot shows through windows that open one by one over the
    outgoing frame, then resolves full-frame. shape: box | band_h | band_v | strips | diag | mosaic (chevron panels).
    Time it so each window lands on a 16th/8th (frames ~= n * step * 1.2). band shapes expand to full when expand=True."""
    h, w = pa.shape[:2]; ms = _window_masks(h, w, shape, max(1, int(n)), int(radius * w / 1920), seed)
    if k >= resolve: return inc
    if shape in ("band_h", "band_v", "box"):
        m = ms[0]
        if expand and k > 0.5:
            g = _ease((k - 0.5) / max(1e-3, resolve - 0.5))
            if shape == "band_h": m = np.zeros_like(m); hh = int(h / 6 + g * h / 3); m[max(0, h // 2 - hh):min(h, h // 2 + hh)] = 255
            elif shape == "band_v": m = np.zeros_like(m); ww = int(w / 6 + g * w / 3); m[:, max(0, w // 2 - ww):min(w, w // 2 + ww)] = 255
            else: m = _rounded_rect_mask(h, w, w * 0.22 * (1 - g), h * 0.2 * (1 - g), w - w * 0.22 * (1 - g), h - h * 0.2 * (1 - g), radius * (1 - g))
        elif k < 0.5 * 0.6: return pa
    else:
        c = min(len(ms), int(k / resolve * len(ms)) + 1); m = ms[0].copy()
        for x in ms[1:c]: m = cv2.max(m, x)
    if gap > 0:
        inner = cv2.erode(m, np.ones((int(gap) * 2 + 1, int(gap) * 2 + 1), np.uint8)); edge = cv2.subtract(m, inner)
    else: inner, edge = m, None
    out = pa.copy(); a = (inner.astype(np.float32) / 255)[..., None]
    out = (out.astype(np.float32) * (1 - a) + inc.astype(np.float32) * a)
    if edge is not None: e = (edge.astype(np.float32) / 255)[..., None]; out = out * (1 - e) + np.float32(border) * e
    return _u8(out)
def defocus_whip(pa, inc, k, peak=45.0, cross=0.3):
    """Gaussian defocus whip (R4 Killua): the shot melts into a soft blur, the cut hides at the peak, the next shot
    focuses in. peak = blur sigma in px at 1080p; cross = width of the crossfade around the cut (0..1)."""
    h, w = pa.shape[:2]; s = float(np.sin(np.pi * np.clip(k, 0, 1)) ** 1.5) * peak * h / 1080
    wgt = float(np.clip((k - (0.5 - cross / 2)) / max(cross, 1e-3), 0, 1)); wgt = wgt * wgt * (3 - 2 * wgt)
    img = cv2.addWeighted(pa, 1 - wgt, inc, wgt, 0.0)
    if s < 0.6: return img
    q = cv2.resize(img, (w // 4, h // 4), interpolation=cv2.INTER_AREA); q = cv2.GaussianBlur(q, (0, 0), max(0.3, s / 4))
    return cv2.resize(q, (w, h), interpolation=cv2.INTER_LINEAR)
def silhouette_flash(pa, inc, k, mask_out=None, color=(255, 255, 255), hold=0.3):
    """Silhouette whiteout (R7 Dress-Up Darling): the outgoing subject fills solid (white by default) for a few frames
    over its own background, then the incoming shot appears with the silhouette fading off it. Best with a slot mask."""
    m = mask_out if mask_out is not None else _main_shape(_luma_key(pa)); m = np.clip(m.astype(np.float32), 0, 1)[..., None]
    col = np.float32(color); a0, a1 = 0.5 - hold / 2, 0.5 + hold / 2
    if k < a0:
        w = (k / max(a0, 1e-3)) ** 2; return _u8(pa.astype(np.float32) * (1 - m * w) + col * m * w)
    if k <= a1: return _u8(pa.astype(np.float32) * (1 - m) + col * m)
    w = (1 - (k - a1) / max(1e-3, 1 - a1)) ** 2; return _u8(inc.astype(np.float32) * (1 - m * w) + col * m * w)
def inset_box(pa, inc, k, box=(0.52, 0.18, 0.92, 0.6), border=6, color=(0, 0, 0), slide=0.03, radius=10, expand=True):
    """Framed inset (R1 collage pops, R8): the incoming shot pops in a bordered box over the outgoing frame, drifts, then
    (expand=True) grows to full frame. box = x0,y0,x1,y1 fractions; border px at 1080p."""
    h, w = pa.shape[:2]; x0, y0, x1, y1 = box; g = _ease((k - 0.6) / 0.4) if (expand and k > 0.6) else 0.0
    if k < 0.12: return pa
    dx = slide * min(k, 0.6) / 0.6
    X0, Y0, X1, Y1 = [(1 - g) * v + g * f for v, f in ((x0 + dx, 0), (y0, 0), (x1 + dx, 1), (y1, 1))]
    bx = int(border * h / 1080 * (1 - g)); r = int(radius * h / 1080 * (1 - g))
    outer = _rounded_rect_mask(h, w, X0 * w - bx, Y0 * h - bx, X1 * w + bx, Y1 * h + bx, r + bx); inner = _rounded_rect_mask(h, w, X0 * w, Y0 * h, X1 * w, Y1 * h, r)
    bw, bh_ = max(2, int((X1 - X0) * w)), max(2, int((Y1 - Y0) * h)); fit = cv2.resize(inc, (bw, bh_), interpolation=cv2.INTER_AREA)
    lay = inc.copy() if g >= 0.999 else pa.copy()
    if g < 0.999:
        xa, ya = int(X0 * w), int(Y0 * h); xb, yb = min(w, xa + bw), min(h, ya + bh_)
        if xb > xa and yb > ya: lay[max(0, ya):yb, max(0, xa):xb] = fit[max(0, -ya):yb - ya, max(0, -xa):xb - xa]
    o = (outer.astype(np.float32) / 255)[..., None]; i_ = (inner.astype(np.float32) / 255)[..., None]
    out = pa.astype(np.float32) * (1 - o) + np.float32(color) * (o - i_) + lay.astype(np.float32) * i_
    return _u8(out)
# ---- looks
def high_key(img, t=0.0, amount=1.0, white=0.6, desat=0.8, tint=None):
    """High-key pose look (R3): highlights crushed to white, colour drained, line art kept. white = input level that
    becomes pure white (lower = brighter); desat 0..1; tint = optional (b,g,r) multiplied into the shadows."""
    lut = np.clip(np.arange(256, dtype=np.float32) / (255 * max(white, 0.05)) * 255, 0, 255).astype(np.uint8)
    o = cv2.LUT(img, lut); g = cv2.cvtColor(cv2.cvtColor(o, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR); o = cv2.addWeighted(o, 1 - desat, g, desat, 0)
    if tint is not None: o = _u8(o.astype(np.float32) * (0.5 + 0.5 * np.float32(tint) / 255))
    return o if amount >= 0.999 else cv2.addWeighted(img, 1 - amount, o, amount, 0)
_BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) / 16
def dither(img, t=0.0, amount=1.0, cell=2, contrast=1.15, ink=(20, 20, 20), paper=(235, 235, 235)):
    """Ordered (Bayer) dither / photocopy look (R4): grey, contrast, 4x4 threshold pattern of `cell` px (scaled to 1080p).
    amount < 1 mixes the original back (animate 1 -> 0 over ~6 frames for the dither-to-colour reveal)."""
    h, w = img.shape[:2]; c = max(1, int(round(cell * h / 1080))); g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
    g = np.clip((g - 0.5) * contrast + 0.5, 0, 1); th = np.tile(np.kron(_BAYER, np.ones((c, c), np.float32)), (h // (4 * c) + 1, w // (4 * c) + 1))[:h, :w]
    b = (g > th).astype(np.float32)[..., None]; o = _u8(np.float32(ink) * (1 - b) + np.float32(paper) * b)
    return o if amount >= 0.999 else cv2.addWeighted(img, 1 - amount, o, amount, 0)
def color_box(img, t=0.0, rects=((0.3, 0.25, 0.7, 0.62),), desat=1.0, invert=False, border=0, border_color=(0, 0, 0)):
    """Colour box (R8): the frame goes grey and one or more rectangles (x0,y0,x1,y1 fractions) keep their colour;
    invert=True greys the boxes instead. Toggle per onset for the colour-flicker sync."""
    h, w = img.shape[:2]; g = cv2.cvtColor(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR); grey = cv2.addWeighted(img, 1 - desat, g, desat, 0)
    m = np.zeros((h, w), np.uint8)
    for r in rects: cv2.rectangle(m, (int(r[0] * w), int(r[1] * h)), (int(r[2] * w), int(r[3] * h)), 255, -1)
    if invert: m = 255 - m
    out = np.where(m[..., None] > 0, img, grey)
    if border > 0:
        for r in rects: cv2.rectangle(out, (int(r[0] * w), int(r[1] * h)), (int(r[2] * w), int(r[3] * h)), tuple(int(x) for x in border_color), max(1, int(border * h / 1080)), cv2.LINE_AA)
    return out
_SF = {}
def screen_frame(img, t=0.0, inset=0.02, radius=0.035, color=(0, 0, 0)):
    """Rounded screen frame (R3, R8): a rounded-corner matte around the picture, like a phone or monitor screen."""
    h, w = img.shape[:2]; key = (h, w, round(inset, 4), round(radius, 4))
    if key not in _SF: _SF[key] = (_rounded_rect_mask(h, w, inset * w, inset * h, w - inset * w, h - inset * h, radius * h).astype(np.float32) / 255)[..., None]
    a = _SF[key]; return _u8(img.astype(np.float32) * a + np.float32(color) * (1 - a))

LAB_TR = {
    "slide_push": (slide_push, True, ()), "crash_zoom": (crash_zoom, True, ()), "fly_through": (fly_through, True, ()),
    "pendulum_swing": (pendulum_swing, True, ()), "pre_reveal": (pre_reveal, True, ("mask_in",)), "silhouette_fill": (silhouette_fill, True, ("mask_out",)),
    "eye_dive": (eye_dive, True, ()), "path_wipe": (path_wipe, True, ()), "ghost_trail": (ghost_trail, True, ("mask_out", "state")),
    "page_curl": (page_curl, True, ()), "bulge_cut": (bulge_cut, True, ()), "liquid_morph": (liquid_morph, True, ()), "twirl": (twirl_tr, True, ()),
    "kaleido_cut": (kaleido_cut, True, ()), "slit_stretch": (slit_stretch, True, ()), "datamosh": (datamosh, True, ("state", "at_cut")),
    "pixel_sort": (pixel_sort_tr, True, ()), "vhs_roll": (vhs_roll, True, ()), "halation_burn": (halation_burn, True, ()), "luma_fade": (luma_fade, True, ()),
    "shatter": (shatter, True, ()), "pixelate": (pixelate_tr, True, ()), "matte_wipe": (matte_wipe, True, ()),
    # v1.9.0 (EDIT Reels breakdown)
    "flash_in": (flash_in, True, ()), "window_reveal": (window_reveal, True, ()), "defocus_whip": (defocus_whip, True, ()),
    "silhouette_flash": (silhouette_flash, True, ("mask_out",)), "inset_box": (inset_box, True, ()),
}
# name: (function, needs)  needs: "mask", "state"
LAB_LOOKS = {
    "rack_focus": (rack_focus, ("mask",)), "depth_parallax": (depth_parallax, ("mask",)), "tilt_shift": (tilt_shift, ()), "prism_edges": (prism_edges, ()),
    "cel_bands": (cel_bands, ()), "paint_smear": (paint_smear, ()), "heat_haze": (heat_haze, ()), "shockwave": (shockwave, ()), "caustics": (caustics, ()),
    "smoke": (smoke, ()), "ascii": (ascii_art, ()), "hud": (hud, ()), "time_displace": (time_displace, ("state",)), "crt": (crt_grille, ()),
    "droste": (droste, ()), "color_isolate": (color_isolate, ()), "film_frame": (film_frame, ()), "vhs": (vhs, ()), "pixel_sort": (pixel_sort, ()),
    "bulge": (bulge, ()),
    # v1.9.0 (EDIT Reels breakdown)
    "high_key": (high_key, ()), "dither": (dither, ()), "color_box": (color_box, ()), "screen_frame": (screen_frame, ()),
}
def lab_params(v):
    """edl value -> kwargs: true/{} -> defaults, number -> first numeric parameter, dict -> as given."""
    if isinstance(v, dict): return {k: (tuple(x) if isinstance(x, list) else x) for k, x in v.items() if k not in ("type", "frames")}
    return {}
def apply_look(name, img, t, mask=None, state=None, value=True):
    fn, needs = LAB_LOOKS[name]; kw = lab_params(value)
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        first = {"vhs": "strength", "tilt_shift": "center", "cel_bands": "levels", "paint_smear": "amount", "bulge": "amount", "crt": "strength",
                 "smoke": "density", "caustics": "strength", "droste": "scale", "pixel_sort": "thresh", "prism_edges": "inner", "color_isolate": "amount",
                 "high_key": "amount", "dither": "amount", "color_box": "desat", "screen_frame": "inset"}.get(name)
        if first: kw[first] = value
    if "mask" in needs: kw["mask"] = mask
    if "state" in needs: kw["state"] = state
    if name in ("bulge", "pixel_sort"): return fn(img, **kw)
    return fn(img, t, **kw)

if __name__ == "__main__":                       # demo: python3 -I fx_lab.py a.png b.png out_dir/
    import sys, os
    if len(sys.argv) < 4 or sys.argv[1] in ("-h", "--help"): print(__doc__ + "\nDemo: python3 -I fx_lab.py a.png b.png out_dir/"); sys.exit(0)
    a = cv2.imread(sys.argv[1]); b = cv2.resize(cv2.imread(sys.argv[2]), (a.shape[1], a.shape[0])); od = sys.argv[3]; os.makedirs(od, exist_ok=True)
    for nm, (fn, two, needs) in LAB_TR.items():
        kw = {"state": {}} if "state" in needs else {}
        row = [fn(a, b, k, **({"state": kw["state"]} if kw else {})) for k in (0.25, 0.45, 0.55, 0.8)]
        cv2.imwrite(os.path.join(od, f"tr_{nm}.jpg"), cv2.resize(np.hstack(row), None, fx=0.25, fy=0.25))
    for nm in LAB_LOOKS:
        cv2.imwrite(os.path.join(od, f"look_{nm}.jpg"), cv2.resize(np.hstack([a, apply_look(nm, a, 0.3, state={})]), None, fx=0.25, fy=0.25))
    print("ok", len(LAB_TR), "transitions,", len(LAB_LOOKS), "looks")
