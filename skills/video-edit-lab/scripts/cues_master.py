#!/usr/bin/env python3
"""Master cue list: ONE cue source for every layer (cuts, flashes, react passes, type).
Perceptual broadband log-spectral flux at 60 fps (frame-exact), tiered by strength; optional soft-tail pass (200-3000 Hz)
for sustained synth/pad outros whose notes are too soft for the broadband pass.
Usage: python3 -I cues_master.py music.wav --out map/cues_master.json [--offset 2.5] [--tail-from 47.9] [--t1 1.6 --t2 0.55]
  --offset  added to every time (music time -> edit time when the music starts after an intro)
Output: {"fps":60, "cues":[[t, strength, tier]], "tail":[[t, strength]]}; tier 1 = signature hits, 2 = beats/accents, 3 = micro.
(LUFFY 2026-11: replaced low-band envelopes that were 4-9 f late; on-onset 37% -> 70%.)"""
import sys, json, argparse, subprocess, numpy as np, scipy.signal as sg
ap = argparse.ArgumentParser(); ap.add_argument("music"); ap.add_argument("--out", required=True)
ap.add_argument("--offset", type=float, default=0.0); ap.add_argument("--tail-from", type=float, default=None)
ap.add_argument("--t1", type=float, default=1.6); ap.add_argument("--t2", type=float, default=0.55)
a = ap.parse_args(); FPS, SR = 60, 24000
y = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", a.music, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], stdout=subprocess.PIPE).stdout, np.float32)
hop = SR // FPS
def flux(lo=0, hi=12000):
    f_, t_, Z = sg.stft(y, SR, nperseg=1024, noverlap=1024 - hop, boundary=None, padded=False)
    k = (f_ >= lo) & (f_ < hi); S = np.log1p(30 * np.abs(Z[k]))
    fl = np.concatenate([[0], np.maximum(0, np.diff(S, axis=1)).sum(0)]); tc = (np.arange(len(fl)) * hop + 512) / SR
    N = int(len(y) / SR * FPS); A = np.interp(np.arange(N) / FPS, tc, fl, left=0, right=0)
    return np.maximum(0, A - np.convolve(A, np.ones(15) / 15, "same"))
A = flux(); A /= np.percentile(A[A > 0], 97)
pk, _ = sg.find_peaks(A, height=0.18, distance=5)
tier = lambda s: 1 if s >= a.t1 else 2 if s >= a.t2 else 3
cues = [[round(p / FPS + a.offset, 4), round(float(A[p]), 3), tier(float(A[p]))] for p in pk]
tail = []
if a.tail_from is not None:
    B = flux(200, 3000); m = np.arange(len(B)) / FPS >= a.tail_from
    if m.any() and (B[m] > 0).any():
        B = B / np.percentile(B[m][B[m] > 0], 95); pb, _ = sg.find_peaks(np.where(m, B, 0), height=0.25, distance=8)
        tail = [[round(p / FPS + a.offset, 4), round(float(B[p]), 3)] for p in pb]
json.dump({"fps": FPS, "offset": a.offset, "cues": cues, "tail": tail}, open(a.out, "w"))
c = np.array([x[2] for x in cues])
print(f"cues {len(cues)} | T1 {(c == 1).sum()} T2 {(c == 2).sum()} T3 {(c == 3).sum()} | tail notes {len(tail)} -> {a.out}")
