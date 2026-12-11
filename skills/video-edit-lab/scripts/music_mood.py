#!/usr/bin/env python3
"""Music mood and texture read for the creative brief: what the track FEELS like, per phrase.
audio_map.py says WHEN things happen; this says WHAT KIND of sound it is, so transitions, motion
speed, colour and effect intensity are chosen for this track instead of copied from the last edit.

Usage: python3 music_mood.py track.mp3 --start S --dur D [--map map/] --out mood/
  --map  music_map.json folder: phrases = 4 bars from its downbeats (else 4 s windows)
Outputs: mood/music_mood.json + mood/music_mood.md (table to paste into the storyboard).
numpy/scipy only. Labels are CANDIDATES from numbers: confirm them by ear and with the user.

Per phrase: loudness (dB), energy 0-1, brightness (spectral centroid), sustain share (harmonic vs
percussive, median-filter HPSS), low-end share, air share (hats), onset density, vocal/mid presence,
riser slope. Whole track: key + mode estimate (Krumhansl profiles on chroma) with confidence,
energy arc, mood words, texture labels and the transition/motion family each texture suggests."""
import argparse, json, os, subprocess, numpy as np, scipy.signal as sg
from scipy.ndimage import median_filter

ap = argparse.ArgumentParser(); ap.add_argument("audio"); ap.add_argument("--start", type=float, default=0)
ap.add_argument("--dur", type=float, default=None); ap.add_argument("--map", default=None)
ap.add_argument("--out", default="mood"); a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
SR = 22050
cmd = ["ffmpeg", "-loglevel", "error", "-ss", str(a.start)] + (["-t", str(a.dur)] if a.dur else []) + ["-i", a.audio, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
y = np.frombuffer(subprocess.run(cmd, stdout=subprocess.PIPE).stdout, np.float32).copy()
if len(y) < SR: raise SystemExit("audio too short or unreadable")
D = len(y) / SR
N, HOP = 2048, 512
f, t, Z = sg.stft(y, SR, nperseg=N, noverlap=N - HOP, boundary=None)
M = np.abs(Z).astype(np.float32); P = M ** 2
# HPSS: harmonic = median along time, percussive = median along frequency
Hm = median_filter(M, size=(1, 17)); Pm = median_filter(M, size=(17, 1))
sb = (f >= 150) & (f < 8000)   # above the 808: bass is tonal and would make every track 'sustained'
harm_share = (Hm[sb] ** 2).sum(0) / ((Hm[sb] ** 2).sum(0) + (Pm[sb] ** 2).sum(0) + 1e-9)
def band(lo, hi): return P[(f >= lo) & (f < hi)].sum(0)
tot = P.sum(0) + 1e-9
low = (band(20, 130)) / tot; mid = band(300, 3000) / tot; air = band(7000, 16000) / tot; hi_ = band(3000, 16000)
sub = band(20, 60) / tot   # sub-only share (audio_measure.py bands): the 808/sub-drop weight, apart from the bass line
fb_ = (f >= 40) & (f < 16000); flat = np.exp(np.log(P[fb_] + 1e-12).mean(0)) / (P[fb_].mean(0) + 1e-12)   # 0 tone .. 1 noise
ub = f >= 150; cent =(f[ub, None] * M[ub]).sum(0) / (M[ub].sum(0) + 1e-9)   # tone brightness above the bass
rms = np.sqrt(np.convolve(y ** 2, np.ones(HOP) / HOP, 'same')[::HOP][:len(t)] + 1e-12); db = 20 * np.log10(rms + 1e-9)
flux = np.maximum(0, np.diff(np.log(M + 1e-4), axis=1)).sum(0); flux = np.r_[0, flux]
pk, _ = sg.find_peaks(flux, height=np.percentile(flux, 85), distance=int(0.07 * SR / HOP))
midflux = np.r_[0, np.maximum(0, np.diff(np.log(M[(f >= 300) & (f < 3000)] + 1e-4), axis=1)).sum(0)]
# chroma for key/mode
fr = (f >= 80) & (f < 2000); pc = np.round(12 * np.log2(f[fr] / 440.0)).astype(int) % 12
chroma = np.zeros((12, M.shape[1]), np.float32)
for k in range(12): chroma[k] = (Hm[fr][pc == k] ** 2).sum(0)
KMAJ = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
KMIN = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
NAMES = ['A', 'A#', 'B', 'C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#']   # pc 0 = A (440 Hz reference)
def key_of(ch):
    v = ch / (ch.sum() + 1e-9); sc = []
    for r in range(12):
        sc.append((np.corrcoef(v, np.roll(KMAJ, r))[0, 1], NAMES[r], 'major'))
        sc.append((np.corrcoef(v, np.roll(KMIN, r))[0, 1], NAMES[r], 'minor'))
    sc.sort(reverse=True); return sc[0], sc[0][0] - sc[1][0]
(kc, kn, km), kmargin = key_of(chroma.sum(1))
# phrases
bounds = None
if a.map and os.path.exists(os.path.join(a.map, "music_map.json")):
    mm = json.load(open(os.path.join(a.map, "music_map.json"))); dbs = mm.get("downbeats", [])
    if len(dbs) >= 2:
        b = [0.0] + [x for x in dbs[::4] if 0.5 < x < D - 0.5] + [D]; bounds = sorted(set(round(x, 3) for x in b))
if not bounds: bounds = list(np.round(np.arange(0, D, 4.0), 3)) + [round(D, 3)]
gdb = np.percentile(db, 95)
rows = []
for i in range(len(bounds) - 1):
    s, e = bounds[i], bounds[i + 1]; m = (t >= s) & (t < e)
    if m.sum() < 4: continue
    ons = ((t[pk] >= s) & (t[pk] < e)).sum() / max(e - s, 1e-3)
    seg_hi = hi_[m] / tot[m]; slope = np.polyfit(np.arange(m.sum()), np.log(seg_hi + 1e-9), 1)[0] * m.sum()   # share, so fade-ins don't count
    rows.append(dict(start=round(s, 2), end=round(e, 2), loud_db=round(float(np.percentile(db[m], 90) - gdb), 1),
        brightness_hz=int(np.median(cent[m])), sustain=round(float(np.median(harm_share[m])), 2),
        low_share=round(float(np.median(low[m])), 3), air_share=round(float(np.median(air[m])), 4),
        mid_share=round(float(np.median(mid[m] / (1 - low[m] + 1e-9))), 3), onsets_per_s=round(float(ons), 1),
        mid_onset_ratio=round(float(midflux[m].mean() / (flux[m].mean() + 1e-9)), 2), riser_slope=round(float(slope), 2),
        sub_share=round(float(np.median(sub[m])), 3), flatness=round(float(np.median(flat[m])), 4)))   # evidence only (no labels yet; thresholds come from the earshot calibration, step 3)
if not rows: raise SystemExit("no phrases")
def norm(v):
    v = np.array(v, float); lo, hi = v.min(), v.max(); return (v - lo) / (hi - lo + 1e-9)
L = norm([r['loud_db'] for r in rows]); O = norm([r['onsets_per_s'] for r in rows]); A = norm([r['air_share'] for r in rows]); Lo = norm([r['low_share'] for r in rows])
SUSm = float(np.median([r['sustain'] for r in rows]))
def arousal(dens, lowsh, air): return float(np.clip(0.45 * min(dens / 6, 1) + 0.35 * min(lowsh / 0.5, 1) + 0.2 * min(air * 40, 1), 0, 1))
def mood_words(ar, val, sus, lowsh):
    if ar >= 0.55 and val < 0: return ['aggressive', 'menacing', 'cold confidence'] if lowsh >= 0.35 else ['tense', 'urgent', 'restless']
    if ar >= 0.55: return ['euphoric', 'triumphant', 'playful']
    if val < 0: return ['melancholic', 'longing', 'intimate'] if sus >= 0.6 else ['brooding', 'mysterious', 'detached']
    return ['warm', 'nostalgic', 'dreamy'] if sus >= 0.6 else ['laid-back', 'cool', 'groovy']
VAL = (0.25 if km == 'major' else -0.25) * (1 if kmargin > 0.03 else 0.4)
for i, r in enumerate(rows):
    r['energy'] = round(float(0.45 * L[i] + 0.25 * O[i] + 0.15 * A[i] + 0.15 * Lo[i]), 2)
    tex = []
    if r['loud_db'] < -22: tex.append('near-silent')
    if r['sustain'] >= max(0.75, SUSm + 0.06): tex.append('sustained/pad')
    elif r['sustain'] <= SUSm - 0.06: tex.append('percussive')
    if r['low_share'] >= 0.45: tex.append('sub-heavy')
    elif r['low_share'] < 0.05: tex.append('no bass')
    if r['air_share'] >= 0.015: tex.append('bright hats/air')
    if r['brightness_hz'] < 1500: tex.append('dark/warm tone')
    elif r['brightness_hz'] > 3000: tex.append('bright tone')
    if r['mid_share'] >= 0.7 and r['low_share'] < 0.2: tex.append('melodic/mid-led: check for vocals by ear')
    if r['riser_slope'] > 1.0 and r['end'] - r['start'] >= 1.5: tex.append('rising (riser/build)')
    if r['onsets_per_s'] >= 4.5: tex.append('busy')   # was 7: never fired on 14 edit tracks (p90 5.2/s); 4.5 = earshot calibration 2026-12-11 (references/calibration/2026-12-mood)
    elif r['onsets_per_s'] <= 2.5: tex.append('sparse')
    r['texture'] = tex
    r['arousal'] = round(arousal(r['onsets_per_s'], r['low_share'], r['air_share']), 2)
    r['mood'] = mood_words(r['arousal'], VAL + (0.15 if r['brightness_hz'] > 2600 else -0.15 if r['brightness_hz'] < 1400 else 0), r['sustain'], r['low_share'])[:2]
    # texture -> transition / motion family (a starting point, not a rule)
    fam = []
    if 'near-silent' in tex: fam.append('black / hold / voice line')
    if ('sustained/pad' in tex or 'no bass' in tex) and r['energy'] < 0.5: fam.append('dissolve, luma reveal/hide, whiteout, slow push-in, slow-mo')
    if 'percussive' in tex and r['energy'] >= 0.5: fam.append('hard cuts on the felt pulse, punches, shakes')
    if 'sub-heavy' in tex: fam.append('zoom creep/punch with the bass, RGB rumble, drain on dropouts')
    if 'rising (riser/build)' in tex: fam.append('speed ramp up, accelerating cuts/strobes, colour drain then slam')
    if 'bright hats/air' in tex: fam.append('grain/sparkle with hats, micro motion, glints')
    if 'melodic/mid-led: check for vocals by ear' in tex: fam.append('cut on words, faces and eyes, text moves on syllables')
    if 'busy' in tex and r['energy'] >= 0.6: fam.append('whips / match cuts carrying motion, glitch only on fills')
    if 'sparse' in tex and r['energy'] < 0.4: fam.append('long holds >= 1.6 s, one move per accent')
    r['suggest'] = fam or ['hard cuts on accents; decide by ear']
E = np.array([r['energy'] for r in rows]); sus = float(np.mean([r['sustain'] for r in rows])); bright = float(np.median([r['brightness_hz'] for r in rows]))
lowsh = float(np.median([r['low_share'] for r in rows])); dens = float(np.median([r['onsets_per_s'] for r in rows]))
arous = arousal(dens, lowsh, float(np.median([r['air_share'] for r in rows])))
val = VAL + (0.15 if bright > 2600 else -0.15 if bright < 1400 else 0)
words = mood_words(arous, val, sus, lowsh)
arc = []
for r in rows: arc.append('#' * int(round(r['energy'] * 10)))
peak = rows[int(E.argmax())]; low_r = rows[int(E.argmin())]
tempo = dict(bpm=mm.get("bpm"), feel=mm.get("feel")) if a.map and os.path.exists(os.path.join(a.map, "music_map.json")) else None
out = dict(duration=round(D, 2), tempo=tempo, key=f"{kn} {km}", key_corr=round(float(kc), 2), key_margin=round(float(kmargin), 3),
    key_note="margin < 0.03 = mode uncertain (modal, atonal or 808-only): trust your ear", arousal=round(arous, 2), valence_proxy=round(val, 2),
    mood_candidates=words, mean_sustain=round(sus, 2), median_brightness_hz=int(bright), median_low_share=round(lowsh, 3),
    median_onsets_per_s=round(dens, 1), peak_phrase=[peak['start'], peak['end']], calmest_phrase=[low_r['start'], low_r['end']],
    phrases=rows, note="Candidates from numbers. Confirm the mood and the vocal sections by ear; write the final vibe sentence yourself.")
json.dump(out, open(os.path.join(a.out, "music_mood.json"), "w"), indent=1)
md = [f"# Music mood read ({os.path.basename(a.audio)}, {D:.1f} s)", "",
      f"- Key/mode estimate: **{kn} {km}** (corr {kc:.2f}, margin {kmargin:.3f}{' - uncertain' if kmargin < 0.03 else ''})",
      f"- Arousal {arous:.2f} | valence proxy {val:+.2f} | sustain {sus:.2f} | brightness {int(bright)} Hz | low-end share {lowsh:.2f} | {dens:.1f} onsets/s",
      f"- Mood candidates: {', '.join(words)} (confirm by ear)" + (f" | {tempo['bpm']} BPM, feel {tempo['feel']}" if tempo else ""), f"- Peak phrase {peak['start']}-{peak['end']} s | calmest {low_r['start']}-{low_r['end']} s", "",
      "| Phrase (s) | Energy | Arc | Mood | Texture | Suggested transition / motion family |", "|---|---|---|---|---|---|"]
for r, ar in zip(rows, arc):
    md.append(f"| {r['start']}-{r['end']} | {r['energy']:.2f} | `{ar:<10}` | {', '.join(r['mood'])} | {', '.join(r['texture']) or '-'} | {'; '.join(r['suggest'])} |")
open(os.path.join(a.out, "music_mood.md"), "w").write("\n".join(md) + "\n")
print("\n".join(md))
