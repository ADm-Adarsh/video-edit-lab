#!/usr/bin/env python3
"""text_place.py - Video Edit Lab (v1.4.0): where text goes on a shot (and what colour), measured instead of guessed.

Scores candidate boxes (rule-of-thirds points, top/bottom bands, side columns for vertical kanji) across every sampled
frame of the hold, so the text stays readable while the footage moves:
  cost = detail (edges) + motion (frame change) + subject overlap (mask: the character; skip with --behind) + face/eye zone
Returns the best pos [x,y] (edl lyrics/text "pos"), the text colour that contrasts (light/dark) and the runner-up.
  python3 -I text_place.py clip.mp4 --t0 12.3 --t1 13.9 --word ITADORI --height 0.16 [--mask mask_seq.npy | m.png] [--behind] [--vertical]
  python3 -I text_place.py still.png --word YUTA --height 0.2
Rules it encodes (learnings 6): never over eyes/mouth; width <= 85% of the frame; translations in front, behind-mask only for
titles that stay readable when partly covered; dark text + shadow on light frames.
"""
import argparse, json, os, subprocess, numpy as np, cv2
from PIL import ImageFont

def frames(path, t0=None, t1=None, n=6, w=480, h=270):
    if path.lower().endswith((".png", ".jpg", ".jpeg")): return [cv2.resize(cv2.imread(path), (w, h))]
    ts = np.linspace(t0, t1, n) if t1 and t1 > t0 else [t0 or 0]; out = []
    for t in ts:
        r = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", f"{t:.3f}", "-i", path, "-frames:v", "1", "-vf", f"scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
        if len(r) == w * h * 3: out.append(np.frombuffer(r, np.uint8).reshape(h, w, 3))
    return out

def text_box(word, height, w, h, font, vertical=False):
    f = ImageFont.truetype(font, max(int(height * h), 8)); bb = f.getbbox(word if not vertical else word[0])
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    if vertical: return tw * 1.1 / w, min(th * 1.15 * len(word) / h, 0.9)
    return min(tw * 1.08 / w, 0.85), th * 1.25 / h

def place(fr, word, height=0.16, mask=None, behind=False, vertical=False, font="/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"):
    h, w = fr[0].shape[:2]; bw, bh = text_box(word, height, w, h, font, vertical)
    g = [cv2.cvtColor(x, cv2.COLOR_BGR2GRAY).astype(np.float32) for x in fr]
    detail = np.mean([cv2.GaussianBlur(cv2.Canny(x.astype(np.uint8), 60, 140).astype(np.float32) / 255, (0, 0), 6) for x in g], 0)
    motion = np.mean([np.abs(g[i] - g[i - 1]) for i in range(1, len(g))], 0) / 40 if len(g) > 1 else np.zeros_like(g[0])
    lum = np.mean(g, 0) / 255
    subj = np.zeros((h, w), np.float32)
    if mask is not None:
        m = mask.astype(np.float32); m = m / 255 if m.max() > 1 else m; subj = cv2.resize(m if m.ndim == 2 else m.mean(2), (w, h))
    face = np.zeros((h, w), np.float32)                                    # face/eye zone ~ top quarter of the subject's bbox
    if subj.max() > 0.5:
        ys, xs = np.where(subj > 0.5); y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max(); fh = int((y1 - y0) * 0.28)
        face[y0:y0 + fh, x0:x1] = 1
    cands = []
    xs_ = [0.5, 1 / 3, 2 / 3] if not vertical else [0.08, 0.92]; ys_ = [0.15, 1 / 3, 0.5, 2 / 3, 0.85] if not vertical else [0.5]
    for cx in xs_:
        for cy in ys_:
            x0, x1 = int((cx - bw / 2) * w), int((cx + bw / 2) * w); y0, y1 = int((cy - bh / 2) * h), int((cy + bh / 2) * h)
            if x0 < int(0.03 * w) or x1 > int(0.97 * w) or y0 < int(0.06 * h) or y1 > int(0.94 * h): continue
            sl = np.s_[y0:y1, x0:x1]
            cost = detail[sl].mean() * 1.0 + motion[sl].mean() * 0.6 + (0 if behind else subj[sl].mean() * 2.0) + face[sl].mean() * 4.0 + abs(cx - 0.5) * 0.05
            L = float(lum[sl].mean()); cands.append((float(cost), cx, cy, L))
    if not cands: return {"error": f"'{word}' at height {height} does not fit: lower the height (width {bw:.2f})"}
    cands.sort(); c, cx, cy, L = cands[0]
    col = "dark text + light shadow" if L > 0.62 else "white text + outline + shadow" if L > 0.25 else "white text + glow"
    return {"pos": [round(cx, 3), round(cy, 3)], "height": height, "width_frac": round(float(bw), 3), "cost": round(c, 3), "bg_luma": round(L, 2),
            "colour": col, "runner_up": [round(cands[1][1], 3), round(cands[1][2], 3)] if len(cands) > 1 else None,
            "behind": behind, "note": ("busy frame, no clean area: smaller height, behind-mask (titles only) or a calmer shot. " if c > 0.35 else "")
                                      + ("behind-mask only if the word stays readable partly covered" if behind else "")}

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("--t0", type=float); ap.add_argument("--t1", type=float)
    ap.add_argument("--word", required=True); ap.add_argument("--height", type=float, default=0.16); ap.add_argument("--mask")
    ap.add_argument("--behind", action="store_true"); ap.add_argument("--vertical", action="store_true"); ap.add_argument("--font", default="/usr/share/fonts/opentype/inter/InterDisplay-Black.otf")
    A = ap.parse_args(); fr = frames(A.src, A.t0, A.t1)
    m = None
    if A.mask: m = np.load(A.mask) if A.mask.endswith(".npy") else cv2.imread(A.mask, 0); m = m[len(m) // 2] if m.ndim == 3 and A.mask.endswith(".npy") else m
    print(json.dumps(place(fr, A.word, A.height, m, A.behind, A.vertical, A.font)))
