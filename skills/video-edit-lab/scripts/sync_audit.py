#!/usr/bin/env python3
"""A/V sync audit: visual event strength vs audio onset strength, both at 60 fps.
Usage: python3 -I sync_audit.py video.mp4 mix.wav out_prefix [t_from] [t_to]
Delivery gate: % visual events on an audio onset (+-2 f), early/late counts, strong hits with no visual, global lag.
Targets (LUFFY): >= 65% on-onset in the body, lag 0 or +1 f, missed strong hits only on voice syllables."""
import sys, subprocess, numpy as np, cv2, scipy.signal as sg, json
if len(sys.argv) < 4 or sys.argv[1] in ("-h", "--help"): print(__doc__); sys.exit(0)
vid, aud, out = sys.argv[1], sys.argv[2], sys.argv[3]; T0 = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0
T1 = float(sys.argv[5]) if len(sys.argv) > 5 else 1e9

def _video_fps(path, default=60.0):                 # v1.9.0: read the real frame rate (was hard-coded 60; 25/30 fps refs got wrong times)
    import subprocess as _sp
    try:
        r = _sp.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate", "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip()
        n, d = (r.split("/") + ["1"])[:2]; v = float(n) / float(d); return v if 1 < v < 241 else default
    except Exception: return default
FPS = _video_fps(vid)
# ---- visual: frame-to-frame change (abruptness) on a small greyscale + luma
p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", vid, "-vf", "scale=160:90", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
D = []; Lm = []; prev = None
while True:
    b = p.stdout.read(160 * 90 * 3)
    if len(b) < 160 * 90 * 3: break
    f = np.frombuffer(b, np.uint8).reshape(90, 160, 3).astype(np.float32)
    Lm.append(f.mean()); D.append(0 if prev is None else np.abs(f - prev).mean()); prev = f
D = np.array(D); Lm = np.array(Lm); N = len(D)
V = np.maximum(0, D - np.convolve(D, np.ones(9) / 9, "same"))        # spikes above local level = visual "events"
# ---- audio: perceptual onset strength (log-mel-ish flux) at 60 fps
SR = 24000
y = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", aud, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], stdout=subprocess.PIPE).stdout, np.float32)
hop = int(SR // FPS); nf = len(y) // hop
f_, t_, Z = sg.stft(y, SR, nperseg=1024, noverlap=1024 - hop, boundary=None, padded=False)
S = np.log1p(30 * np.abs(Z)); flux = np.maximum(0, np.diff(S, axis=1)).sum(0); flux = np.concatenate([[0], flux])
# stft frame k centre = (k*hop + 512)/SR -> shift to frame grid
tc = (np.arange(len(flux)) * hop + 512) / SR
A = np.interp(np.arange(N) / FPS, tc, flux, left=0, right=0)
A = np.maximum(0, A - np.convolve(A, np.ones(15) / 15, "same"))
m = (np.arange(N) / FPS >= T0) & (np.arange(N) / FPS < T1)
def xc(lag):
    a = A[m]; v = np.roll(V, -lag)[m]; return float(np.corrcoef(a, v)[0, 1])
lags = range(-12, 13); cc = [xc(l) for l in lags]; best = list(lags)[int(np.argmax(cc))]
print("global offset (frames, + = picture late):", best, "| corr by lag:", " ".join(f"{l}:{c:.3f}" for l, c in zip(lags, cc)))
# ---- event matching
vp, _ = sg.find_peaks(V, height=np.percentile(V[m], 92), distance=4)
ap, apr = sg.find_peaks(A, height=np.percentile(A[m], 85), distance=6)
vp = vp[((vp / FPS) >= T0) & ((vp / FPS) < T1)]; ap_s = ap[((ap / FPS) >= T0) & ((ap / FPS) < T1 + 0.2)]
astr = A[ap_s] / np.percentile(A[ap_s], 90)
rows = []
for v in vp:
    d = ap_s - v; j = int(np.argmin(np.abs(d)))
    rows.append((v / FPS, int(d[j]), float(astr[j]), float(V[v])))
near = [r for r in rows if abs(r[1]) <= 2]; off = [r for r in rows if abs(r[1]) > 2]
print(f"visual events {len(rows)}: on an audio onset (+-2 f) {len(near)} ({100*len(near)/max(1,len(rows)):.0f}%), off-beat {len(off)}")
late = [r for r in rows if 2 < -r[1] <= 8]; early = [r for r in rows if 2 < r[1] <= 8]   # d = onset - picture: d<0 -> picture after the sound
print(f"  picture EARLY by 3-8 f: {len(early)} | LATE by 3-8 f: {len(late)} | no onset within 8 f: {sum(1 for r in rows if abs(r[1]) > 8)}")
big = [a for a, s in zip(ap_s, astr) if s >= 0.9]
missed = [a / FPS for a in big if np.min(np.abs(vp - a)) > 3]
print(f"strong audio hits {len(big)}: with no visual event within 3 f: {len(missed)}")
json.dump({"offset": best, "events": rows, "missed": missed, "audio_peaks": [[float(a / FPS), float(s)] for a, s in zip(ap_s, astr)]}, open(out + "_audit.json", "w"))
# per-second table of off-beat events
import collections
bins = collections.Counter(int(r[0]) for r in off); hb = collections.Counter(int(x) for x in missed)
print("off-beat visual events per second (edit s):", dict(sorted(bins.items())))
print("missed strong hits per second:", dict(sorted(hb.items())))
