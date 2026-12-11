#!/usr/bin/env python3
"""Music features -> intentional effect slots. Finds what the music DOES (not just where it hits) and proposes ONE
matching visual treatment per feature, so effects are planned from the song instead of sprinkled on the timeline.
  riser      high band (4-11 kHz) climbs >= 8 dB over 0.6-2.5 s into a T1/T2 hit  -> BUILD (speed lines, push, edges close, exposure lift), release on the hit
  dropout    sub (20-120 Hz) falls >= 7 dB for >= 0.25 s inside a loud section    -> HOLD / print / desaturate; re-land in colour
  sub-slam   sub jumps >= 20 dB within 0.15 s after a dropout or silence             -> SHOCKWAVE (signature; rare)
  silence    total < -45 dB for >= 5 frames                                         -> black / voice-line slot
  sustain    soft tail notes (cues_master --tail-from) after the last hit           -> one continuous shot, one element per note
  hold       (v1.9.0) a sung/lead note held on one pitch >= 0.7 s mid-song          -> one answer for the note (hold, glow hold, font roulette), no grid cuts
  repeat     (v1.9.0) a short vocal figure repeated for >= 2 s (chroma self-similarity) -> one recurring device on a fixed clock (R6 font roulette)
  density    strong + micro hits per 3 s                                            -> pace target (cuts/events must rise with it)
Candidates only: confirm each by ear before building (chopped intros can read as risers).
Usage: python3 -I music_features.py music.wav --cues map/cues_master.json --out map/music_features.json [--offset 2.5]
(LUFFY 2026-12: riser 12.95-14.28, sub slams 11.32/41.12/44.10/47.08, dropouts 40-41 / 42-44 / 46-47.)"""
import json, argparse, sys, subprocess, numpy as np, scipy.signal as sg
ap = argparse.ArgumentParser(); ap.add_argument("music"); ap.add_argument("--cues", required=True); ap.add_argument("--out", required=True)
ap.add_argument("--offset", type=float, default=0.0); a = ap.parse_args(); SR = 22050
y = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", a.music, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], stdout=subprocess.PIPE).stdout, np.float32)
f, t, Z = sg.stft(y, SR, nperseg=2048, noverlap=2048 - 368); P = np.abs(Z) ** 2; t = t + a.offset; fps = 1 / (t[1] - t[0])
band = lambda lo, hi: 10 * np.log10(P[(f >= lo) & (f < hi)].sum(0) + 1e-10)
sm = lambda x, k=9: np.convolve(x, np.ones(k) / k, "same")
sub, high, tot = sm(band(20, 120)), sm(band(4000, 11000)), sm(10 * np.log10(P.sum(0) + 1e-10))
at = lambda x, tt: float(x[np.argmin(np.abs(t - tt))])
cu = json.load(open(a.cues)); hits = [(c[0], c[2]) for c in cu["cues"] if c[2] <= 2]
co = float(cu.get("offset") or 0.0)
if abs(co - a.offset) > 1e-3:
    print(f"WARNING: cues file offset {co} != --offset {a.offset}: cue times and audio times are in different time bases; results (sub slams, density) will be wrong. Re-run with --offset {co}.", file=sys.stderr)
feat = []
for h, tr in hits:                                                   # risers into hits
    best = None
    for L in (0.6, 1.0, 1.5, 2.0, 2.5):
        dh = at(high, h - 0.08) - at(high, h - L)
        seg = (t >= h - 0.6 * L) & (t < h - 0.05)
        if seg.any() and tot[seg].min() < -40: continue                 # a jump out of silence is a return, not a build
        if dh >= 8 and all(at(high, h - L + k * L / 4) <= at(high, h - L + (k + 1) * L / 4) + 1.5 for k in range(3)): best = (L, dh)
    if best: feat.append({"type": "riser", "t0": round(h - best[0], 3), "t1": round(h, 3), "rise_db": round(best[1], 1), "treatment": "BUILD into the hit, release on it"})
rs = sorted([x for x in feat if x["type"] == "riser"], key=lambda x: x["t0"]); merged = []
for r in rs:                                                         # merge overlapping risers -> one build into the last hit
    if merged and r["t0"] <= merged[-1]["t1"]: merged[-1]["t1"] = max(merged[-1]["t1"], r["t1"]); merged[-1]["rise_db"] = max(merged[-1]["rise_db"], r["rise_db"])
    else: merged.append(dict(r))
feat = [x for x in feat if x["type"] != "riser"] + merged
loud = tot > np.percentile(tot, 20); i = 0                            # dropouts
while i < len(t):
    if loud[i] and sub[i] < np.median(sub[max(0, i - int(fps)):i + 1]) - 7:
        j = i
        while j < len(t) and sub[j] < np.median(sub[max(0, i - int(fps)):i + 1]) - 7: j += 1
        if t[j - 1] - t[i] >= 0.25: feat.append({"type": "dropout", "t0": round(float(t[i]), 3), "t1": round(float(t[j - 1]), 3), "treatment": "HOLD/print/desaturate; re-land in colour on the return"})
        i = j
    i += 1
for h, tr in hits:                                                   # sub slams
    pre = (t >= h - 0.35) & (t < h - 0.04); post = (t >= h) & (t < h + 0.15)
    if pre.any() and post.any() and sub[post].max() - sub[pre].mean() >= 20:
        feat.append({"type": "sub-slam", "t": round(h, 3), "jump_db": round(float(sub[post].max() - sub[pre].mean()), 1), "treatment": "SHOCKWAVE (signature, keep rare)"})
q = tot < -45; i = 0                                                 # silences
while i < len(t):
    if q[i]:
        j = i
        while j < len(t) and q[j]: j += 1
        if (j - i) / fps * 60 >= 5: feat.append({"type": "silence", "t0": round(float(t[i]), 3), "t1": round(float(t[j - 1]), 3), "treatment": "black or a voice-line slot"})
        i = j
    i += 1
# v1.9.0 held notes: a sung/lead note that holds one pitch >= 0.7 s mid-song (R6 reference: the edit answered a
# 5 s held word with font roulette + memory flicker instead of drum-grid cuts). Dominant 150-1000 Hz partial,
# stable within ~0.8 semitone, tonal (peak >> band mean) and not quiet. Candidates only: confirm by ear.
_bm = (f >= 150) & (f < 1000); _Pb = P[_bm]; _fb = f[_bm]; _pk = _Pb.argmax(0)
_pitch = sg.medfilt(12 * np.log2(np.maximum(_fb[_pk], 1.0) / 440.0), 5)
_ton = 10 * np.log10(_Pb.max(0) + 1e-10) - 10 * np.log10(_Pb.mean(0) + 1e-10)
_mid = sm(band(200, 3000)); _ok = (_ton > 12) & (_mid > np.percentile(_mid, 35)); i = 0; _holds = []
while i < len(t):
    if not _ok[i]: i += 1; continue
    j = i; ref = _pitch[i]; miss = 0
    while j + 1 < len(t):
        if _ok[j + 1] and abs(_pitch[j + 1] - ref) <= 0.8: j += 1; miss = 0; ref = 0.9 * ref + 0.1 * _pitch[j]
        elif miss < 3: j += 1; miss += 1
        else: break
    j -= miss
    if t[j] - t[i] >= 0.7: _holds.append((float(t[i]), float(t[j]), float(np.median(_pitch[i:j + 1]))))
    i = j + 1
for h0, h1, pt in _holds:
    feat.append({"type": "hold", "t0": round(h0, 3), "t1": round(h1, 3), "dur": round(h1 - h0, 2), "note": ["A", "A#", "B", "C", "C#", "D", "D#", "E", "F", "F#", "G", "G#"][int(round(pt)) % 12],
                 "treatment": "ONE answer for the whole note: hold the shot / glow hold / font roulette or memory flicker on a fixed clock; no drum-grid cuts through it"})
# v1.9.0 repeats: the vocal/lead repeats a short figure (one word sung again and again) for >= 2 s. Chroma (150-2000 Hz)
# self-similarity at lags 0.25-1.2 s over 2 s windows, z-scored within the track; z >= 1 for >= 2 s = candidate.
_bm2 = (f >= 150) & (f < 2000); _pc = np.round(12 * np.log2(np.maximum(f[_bm2], 1.0) / 440.0)) % 12
_C = np.stack([P[_bm2][_pc == q].sum(0) for q in range(12)]); _C = np.log1p(_C / (_C.mean() + 1e-12))
_C = np.apply_along_axis(lambda r: np.convolve(r, np.ones(5) / 5, "same"), 1, _C); _C = _C / (np.linalg.norm(_C, axis=0) + 1e-9)
_W = int(2.0 * fps); _lg = range(int(0.25 * fps), int(1.2 * fps)); _rc = []
for i in range(0, max(0, _C.shape[1] - _W - _lg[-1] - 1), max(1, int(fps / 4))):
    _a = _C[:, i:i + _W]; _rc.append((float(t[i] + 1.0), max(float((_a * _C[:, i + l:i + l + _W]).sum(0).mean()) for l in _lg)))
if len(_rc) > 8:
    _r = np.array(_rc); _z = (_r[:, 1] - np.median(_r[:, 1])) / (_r[:, 1].std() + 1e-9); i = 0
    while i < len(_z):
        if _z[i] >= 1.0:
            j = i
            while j + 1 < len(_z) and _z[j + 1] >= 0.8: j += 1
            if _r[j, 0] - _r[i, 0] >= 1.5:
                feat.append({"type": "repeat", "t0": round(float(_r[i, 0]) - 0.5, 2), "t1": round(float(_r[j, 0]) + 0.5, 2), "score": round(float(_z[i:j + 1].mean()), 2),
                             "treatment": "a repeated vocal figure: one recurring device for the whole stretch (font roulette, memory flicker, colour box on a fixed clock); confirm by ear"})
            i = j + 1
        else: i += 1
if cu.get("tail"): feat.append({"type": "sustain", "notes": [n[0] for n in cu["tail"]], "treatment": "one continuous shot, one element per note, no cuts"})
dur = len(y) / SR; dens = []
for w0 in np.arange(a.offset, a.offset + dur - 1, 3.0):
    n12 = sum(1 for c in cu["cues"] if w0 <= c[0] < w0 + 3 and c[2] <= 2); n3 = sum(1 for c in cu["cues"] if w0 <= c[0] < w0 + 3 and c[2] == 3)
    dens.append([round(float(w0), 2), n12, n3])
slams = sorted([x for x in feat if x["type"] == "sub-slam"], key=lambda x: -x["jump_db"])
json.dump({"features": feat, "density": dens, "top_slams": [x["t"] for x in slams[:6]]}, open(a.out, "w"), indent=1)
for x in feat:
    if x["type"] != "sustain": print({k: v for k, v in x.items()})
print("top sub slams (shockwave candidates):", [x["t"] for x in slams[:6]], "->", a.out)
