#!/usr/bin/env python3
"""Pace report: does the picture keep up with the music, window by window?
Per window: cuts/s (edl), strong hits (T1/T2) and micro onsets (T3) in the music, hits answered by a visual event
(+-3 f), big-change events/s, median frame motion. Flags windows where the music is dense but the picture is slow
("feels slow mid-to-end") and windows where the picture is busy over a sparse/quiet music bed.
Usage: python3 -I pace_report.py edit.mp4 --cues map/cues_master.json [--edl edl.json] [--win 3] [--from 8.4 --to 50]
(LUFFY v11: 38-50 s ran 1.0-1.3 cuts/s under 5-7 strong + ~14 micro hits per 3 s -> flagged; v12 raised events/s 19 -> 23.)"""
import json, argparse, numpy as np, cv2
ap = argparse.ArgumentParser(); ap.add_argument("video"); ap.add_argument("--cues", required=True); ap.add_argument("--edl")
ap.add_argument("--win", type=float, default=3.0); ap.add_argument("--from", dest="t0", type=float, default=0.0); ap.add_argument("--to", dest="t1", type=float, default=1e9)
a = ap.parse_args()
def _video_fps(path, default=60.0):                 # v1.9.0: read the real frame rate (was hard-coded 60; 25/30 fps refs got wrong times)
    import subprocess as _sp
    try:
        r = _sp.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate", "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip()
        n, d = (r.split("/") + ["1"])[:2]; v = float(n) / float(d); return v if 1 < v < 241 else default
    except Exception: return default
FPS = _video_fps(a.video)
cu = json.load(open(a.cues))["cues"]; cuts = [s["t"] for s in json.load(open(a.edl))["slots"]] if a.edl else []
cap = cv2.VideoCapture(a.video); P = None; d = []
while True:
    ok, f = cap.read()
    if not ok: break
    g = cv2.resize(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (192, 108)).astype(np.float32); d.append(0 if P is None else float(np.abs(g - P).mean())); P = g
d = np.array(d); ev = np.nonzero(d > 14)[0] / FPS; end = min(a.t1, len(d) / FPS)
rows = []
for w0 in np.arange(a.t0, end - 0.5, a.win):
    w1 = min(w0 + a.win, end); L = w1 - w0
    hits = [c[0] for c in cu if w0 <= c[0] < w1 and c[2] <= 2]; t3 = sum(1 for c in cu if w0 <= c[0] < w1 and c[2] == 3)
    ans = sum(1 for h in hits if np.any(np.abs(ev - h) <= 3 / FPS))
    rows.append(dict(w0=w0, w1=w1, cuts=sum(w0 <= c < w1 for c in cuts) / L, hits=len(hits), t3=t3, ans=ans,
                     ev=sum(w0 <= e < w1 for e in ev) / L, mot=float(np.median(d[int(w0 * FPS):int(w1 * FPS)]))))
dens = np.array([(r["hits"] * 3 + r["t3"]) / (r["w1"] - r["w0"]) for r in rows]); mot = np.array([r["mot"] for r in rows])
dz = (dens - dens.mean()) / (dens.std() + 1e-6); mz = (mot - mot.mean()) / (mot.std() + 1e-6)
print(" window        cuts/s  hits  T3  answered  events/s  motion   flag")
evm = np.median([r["ev"] for r in rows]); mom = np.median(mot)
for r, a_, b_ in zip(rows, dz, mz):
    slow = (a_ > 0.5 and b_ < -0.3) or (a_ > 0 and r["ev"] < 0.9 * evm and r["mot"] < mom)
    flag = "SLOW: music dense, picture calm" if slow else "BUSY: picture busy, music sparse" if a_ < -0.8 and b_ > 0.8 else ""
    print(f" {r['w0']:5.1f}-{r['w1']:5.1f}  {r['cuts']:5.2f}  {r['hits']:4d} {r['t3']:3d}   {r['ans']:2d}/{r['hits']:<3d}    {r['ev']:6.2f}  {r['mot']:6.2f}   {flag}")
print("Rule: the picture's rate must rise with the music's density and never fall in the climax; every strong hit gets an answer.")
