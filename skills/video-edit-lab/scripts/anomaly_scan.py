#!/usr/bin/env python3
"""Anomaly scan (delivery gate): finds the things that make an edit "feel off" that sync numbers miss.
  - big frame jumps NOT within 4 f of a cue or a cut (unmotivated changes)
  - freezes (>= 4 near-identical frames) inside the body
  - 1-frame luma spikes not on a cue (stray flashes)
  - black frames / holes outside planned gaps
  - mirrored edges (BORDER_REFLECT leaking from vertical whips/pushes or zoom-outs): an edge strip that matches the
    flipped strip next to it
  - (v1.9.0) strobe / flash-risk windows: >= 10 big changes/s or >= 3 luma flips/s for >= 2 s (photosensitivity)
Usage: python3 -I anomaly_scan.py edit.mp4 --cues map/cues_master.json [--edl edl.json] [--from 8.4 --to 50] [--gaps 4.6-5.3,7.8-8.3]
Prints each finding with a time; look at every one (frames t-1, t, t+1, t+3) before delivering.
(LUFFY v9: found mirrored kaleidoscope whips at 18.78/31.45/39.52 and beat-only exposure pops shipped for 8 versions.)"""
import sys, json, argparse, numpy as np, cv2
ap = argparse.ArgumentParser(); ap.add_argument("video"); ap.add_argument("--cues", required=True); ap.add_argument("--edl")
ap.add_argument("--from", dest="t0", type=float, default=0.0); ap.add_argument("--to", dest="t1", type=float, default=1e9)
ap.add_argument("--gaps", default=""); a = ap.parse_args()
def _video_fps(path, default=60.0):                 # v1.9.0: read the real frame rate (was hard-coded 60; 25/30 fps refs got wrong times)
    import subprocess as _sp
    try:
        r = _sp.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate", "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip()
        n, d = (r.split("/") + ["1"])[:2]; v = float(n) / float(d); return v if 1 < v < 241 else default
    except Exception: return default
FPS = _video_fps(a.video)
cu = json.load(open(a.cues)); ev = [c[0] for c in cu["cues"]] + [c[0] for c in cu.get("tail", [])]
if a.edl: ev += [s["t"] for s in json.load(open(a.edl)).get("slots", [])]
ev = np.array(sorted(ev)); gaps = [tuple(map(float, g.split("-"))) for g in a.gaps.split(",") if g]
near = lambda t, tol: len(ev) and np.min(np.abs(ev - t)) <= tol
ingap = lambda t: any(g0 - 0.05 <= t <= g1 + 0.05 for g0, g1 in gaps)
cap = cv2.VideoCapture(a.video); P = None; d, lum, mirror = [], [], []
while True:
    ok, f = cap.read()
    if not ok: break
    g = cv2.resize(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (192, 108)).astype(np.float32)
    d.append(0 if P is None else float(np.abs(g - P).mean())); lum.append(float(g.mean())); P = g
    sm = cv2.resize(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (480, 270)).astype(np.float32); s = 24; sc = []
    lap = np.abs(cv2.Laplacian(sm, cv2.CV_32F))
    for sl, nx in (((slice(0, s), slice(None)), (slice(s, 2 * s), slice(None))), ((slice(-s, None), slice(None)), (slice(-2 * s, -s), slice(None))),
                   ((slice(None), slice(0, s)), (slice(None), slice(s, 2 * s))), ((slice(None), slice(-s, None)), (slice(None), slice(-2 * s, -s)))):
        st, nb = sm[sl], sm[nx]
        if lap[sl].mean() < 6 or st.std() < 15: continue                     # needs real detail, not a smooth blur
        fl = nb[::-1] if st.shape[0] == s else nb[:, ::-1]
        r_flip = np.corrcoef(st.ravel(), fl.ravel())[0, 1]; r_same = np.corrcoef(st.ravel(), nb.ravel())[0, 1]
        sc.append(float(r_flip - max(r_same, 0)) if r_flip > 0.9 else 0.0)   # mirrored = flipped match clearly beats plain match
    mirror.append(max(sc) if sc else 0.0)
d, lum, mirror = map(np.array, (d, lum, mirror)); N = len(d); T = np.arange(N) / FPS
body = (T >= a.t0) & (T < a.t1); found = 0
def rep(kind, t, info): 
    global found; found += 1; print(f"{kind:14s} {t:7.3f}s  {info}")
for n in np.nonzero(body & (d > 28))[0]:
    if not near(T[n], 4 / FPS) and not ingap(T[n]): rep("jump-off-cue", T[n], f"diff {d[n]:.0f}")
run = 0
for n in range(1, N):
    run = run + 1 if d[n] < 0.15 else 0
    if run == 4 and body[n] and not ingap(T[n]): rep("freeze", T[n] - 0.05, ">= 4 identical frames")
for n in range(1, N - 1):
    if body[n] and abs(lum[n] - lum[n - 1]) > 45 and abs(lum[n] - lum[n + 1]) > 45 and not near(T[n], 3 / FPS): rep("flash-off-cue", T[n], f"luma {lum[n-1]:.0f}->{lum[n]:.0f}->{lum[n+1]:.0f}")
for n in np.nonzero(body & (lum < 6))[0]:
    if not ingap(T[n]) and (n == 0 or lum[n - 1] >= 6): rep("black", T[n], "black frame outside a planned gap")
run = 0
for n in range(N):
    run = run + 1 if (body[n] and mirror[n] > 0.25) else 0
    if run == 3: rep("mirrored-edge", T[n] - 2 / FPS, f"edge strip mirrors its neighbour (margin {mirror[n]:.2f})")
# v1.9.0 strobe / flash risk (R6 roulette 15 swaps/s for 5.6 s, R8 colour flicker): reported as merged windows.
#   strobe     >= 10 big frame changes per second for >= 2 s
#   flash-risk >= 3 big luma flips (|dL| > 25, alternating) per second for >= 2 s (WCAG general-flash guide; anime hype edits often exceed it)
def _windows(mask_s, kind, info):
    i = 0
    while i < len(mask_s):
        if mask_s[i]:
            j = i
            while j + 1 < len(mask_s) and mask_s[j + 1]: j += 1
            if (j - i + 1) * 0.5 >= 2.0: rep(kind, i * 0.5, f"{info} for {(j - i + 1) * 0.5:.1f} s (to {(j + 1) * 0.5:.1f}s); keep fast flicker <= 2 s per stretch")
            i = j + 1
        else: i += 1
_big = d > 28; _dl = np.diff(lum, prepend=lum[:1]); _flip = (np.abs(_dl) > 25) & (np.sign(_dl) != np.sign(np.roll(_dl, 1)))
_nw = int(N / FPS * 2); _st, _fr = [], []
for w in range(_nw):
    a0, a1 = int(w * 0.5 * FPS), int(min(N, (w * 0.5 + 1.0) * FPS)); inb = body[a0:a1].any() if a1 > a0 else False
    _st.append(bool(inb and _big[a0:a1].sum() / max(1e-3, (a1 - a0) / FPS) >= 10)); _fr.append(bool(inb and _flip[a0:a1].sum() / max(1e-3, (a1 - a0) / FPS) >= 3))
_windows(_st, "strobe", ">= 10 big frame changes/s"); _windows(_fr, "flash-risk", ">= 3 luma flips/s")
print(f"-- {found} findings in {a.t0:.1f}-{min(a.t1, N / FPS):.1f}s; check each with frames t-1, t, t+1, t+3")
