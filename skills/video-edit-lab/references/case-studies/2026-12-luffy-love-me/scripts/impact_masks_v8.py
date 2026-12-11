#!/usr/bin/env python3
"""v8 impact masks (no AI): per-shot colour keys on the clean frames after each hit's flash (hit+8 .. hit+40),
hole fill, largest components, soft edge. Writes build/v8/imasks/<hit>.npz (alpha uint8, frames f0 .. f0+N-1)."""
import cv2, numpy as np
SRC = "/home/claude/luffy/render6/comp.mp4"; OUT = "/home/claude/luffy/build/v8/imasks"
D0, D1 = 8, 40
def k_navy(hsv):     # 32.18: arms crossed vs dark navy sky -> fg = not (blue & dark/saturated) and not near-black sky
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    bg = ((h > 95) & (h < 135) & (s > 70)) | (v < 35)
    return (~bg).astype(np.uint8)
def k_g4(hsv):       # 14.28: Gear 4 (dark red / black) vs sky, clouds, sand, wall
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    Hh, Ww = h.shape; yy, xx = np.mgrid[0:Hh, 0:Ww]
    dark = (v < 70) & ~((yy > 0.66 * Hh) & (xx > 0.56 * Ww)) & (yy < 0.9 * Hh)       # not the shadowed rock / ground
    fg = (((h < 10) | (h > 165)) & (s > 90)) | dark
    return fg.astype(np.uint8)
def k_g5(hsv):       # 47.83: Gear 5 (white / cream, red skin, purple) vs dark clouds + saturated fire
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    Hh, Ww = h.shape; yy, xx = np.mgrid[0:Hh, 0:Ww]
    skin = (((h < 8) | (h > 168)) & (s > 110) & (v > 130)) & (xx > 0.30 * Ww) & (xx < 0.70 * Ww)   # red skin only on the body
    pants = (h > 128) & (h < 165) & (s > 60) & (v > 60) & (yy > 0.75 * Hh)                     # purple only on the trousers
    fg = ((s < 75) & (v > 150)) | skin | pants
    return fg.astype(np.uint8)
HITS = {14.283: (k_g4, 25, 0.10), 32.183: (k_navy, 31, 0.15), 47.833: (k_g5, 31, 0.10)}
def fill_holes(m):
    inv = (1 - m).astype(np.uint8) * 255; h, w = m.shape; mm = np.zeros((h + 2, w + 2), np.uint8)
    for x in range(0, w, 40):
        for y in (0, h - 1):
            if inv[y, x] == 255: cv2.floodFill(inv, mm, (x, y), 0)
    for y in range(0, h, 40):
        for x in (0, w - 1):
            if inv[y, x] == 255: cv2.floodFill(inv, mm, (x, y), 0)
    return np.maximum(m, (inv > 0).astype(np.uint8))
def keep_big(m, frac):
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    if n <= 1: return m
    big = st[1:, 4].max(); return np.isin(lab, [i for i in range(1, n) if st[i, 4] >= frac * big]).astype(np.uint8)
if __name__ == "__main__":
    cap = cv2.VideoCapture(SRC)
    for hit, (key, cl, frac) in HITS.items():
        f0 = int(round(hit * 60)) + D0; A = []
        for d in range(D1 - D0):
            cap.set(1, f0 + d); fr = cv2.resize(cap.read()[1], (960, 540), interpolation=cv2.INTER_AREA)
            m = key(cv2.cvtColor(cv2.GaussianBlur(fr, (5, 5), 0), cv2.COLOR_BGR2HSV))
            m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
            m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (cl, cl)))
            m = keep_big(fill_holes(m), frac)
            A.append((cv2.GaussianBlur(cv2.resize(m.astype(np.float32), (1920, 1080)), (0, 0), 2.5) * 255).astype(np.uint8))
        A = np.stack(A); np.savez_compressed(f"{OUT}/{hit}.npz", a=A, f0=f0); print(hit, A.shape, round(A.mean() / 255, 3))
