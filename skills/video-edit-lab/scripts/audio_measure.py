#!/usr/bin/env python3
"""Objective audio measurements (no models): what a loudness meter, a spectrum analyser and an oscilloscope say.
A read-only check: it never changes audio. Findings are flags to review, not hard blocks (learnings 9).

Usage:
  python3 audio_measure.py FILE [FILE ...] [--start S] [--end E] [--light] [--check deliver|sfx|music]
                           [--kind impact|whoosh|riser|glitch] [--lufs-target -14] [--tp-max -1] [--out DIR] [--json]
  python3 audio_measure.py --synth-sfx [--out DIR]     # measure fx.py's 4 built-in synth SFX (no files needed)

  --check deliver  final mix / render: integrated LUFS vs target (default -14 +-2, a common streaming level),
                   true peak <= -1 dBTP (AAC encoding can clip inter-sample peaks), clipped samples, DC, abrupt end
                   (last 100 ms vs the loudest 400 ms: an afade out should land under -30 dB)
  --check sfx      one SFX file: attack/decay/peak position for its --kind (impact/glitch: attack <= 10 ms;
                   riser: peak in the last 20%; whoosh: peak near the middle) + cheap-synth signal flags
  --check music    texture evidence for music_mood: band energy, flatness, brightness, noise floor, LUFS, LRA
  (no --check)     all measurements, no verdicts
Input: any file ffmpeg reads (wav/mp3/m4a/mp4). Output: one summary line per file (+ check lines);
--out DIR writes DIR/audio_measure.json; --json prints the JSON.
Import: from audio_measure import measure, signal_features, synth_flags, load
numpy/scipy only (+ ffmpeg to decode). Speed: ~1-3 s for a 60 s track (--light skips onsets).

Fields: duration, peak_dbfs, true_peak_dbtp (4x oversampled), rms_dbfs, lufs (BS.1770 integrated), lra_lu,
short_term_max_lufs, clipped_samples, dc, noise_floor_dbfs (10th pct of 20 ms RMS), dynamic_range_db,
digital_silence_frac, side_to_mid_db + correlation (stereo width), attack_at/peak_at (s), attack_ms (10%->90% rise
of the first event, 5 ms envelope, ~4 ms floor), decay_ms (peak -> 30 dB down, staying down 20 ms; None = sustained
or cut off), brightness_hz (median magnitude-weighted centroid of active frames), centroid_hz, rolloff95_hz,
bandwidth_hz, bands_db (energy share: sub 20-60, low 60-250, lowmid 250-1k, mid 1-4k, presence 4-8k, air 8-16k,
top 16k+), flatness (0 = pure tone .. 1 = white noise), tonal_peak_ratio_db, onsets (spectral flux, times) +
onsets_per_s, tail_db (last 100 ms vs loudest 400 ms).
Cheap-synth flags (signal evidence only, NOT a real-vs-synthetic verdict; that needs earshot's CLAP model): no noise
floor, energy in a few pure lines, dead-steady pitch, flat crest, pure-tone rule.

Derived from earshot 1.0.0 (features.py measurements, realness.py signal measurements and their trained fact
thresholds), MIT License, Copyright (c) 2026 Leon Lin: see LICENSE-earshot.txt next to this file. Changes: ffmpeg
decode instead of earshot.audio, scipy resample_poly instead of soxr, numpy spectral-flux onsets instead of librosa,
no HPSS/f0/tempo/key (audio_map.py and music_mood.py own those), delivery/SFX checks added.
"""
import argparse
import json
import math
import os
import subprocess
import sys

import numpy as np
from scipy import ndimage, signal

SR = 48000
BANDS = {'sub': (20, 60), 'low': (60, 250), 'lowmid': (250, 1000), 'mid': (1000, 4000), 'presence': (4000, 8000),
         'air': (8000, 16000), 'top': (16000, 24000)}
# earshot realness_model.json 'facts': past each value, `precision` of earshot's training clips were of that side
FACTS = [
    ('spec_floor_db', 'synth', '<=', -128.123, 0.901),
    ('log_flatness', 'synth', '<=', -6.6345, 0.919),
    ('peakiness_db', 'synth', '>=', 93.2532, 0.904),
    ('quiet_flat', 'synth', '<=', -4.9503, 0.901),
    ('pitch_wobble', 'synth', '<=', -0.765, 0.913),
    ('crest_db', 'synth', '<=', 7.6265, 0.91),
    ('crest_db', 'real', '>=', 29.1703, 0.904),
]
KIND_RULES = {  # what each fx.py SFX kind should look like (placement in mix_sfx: riser ends on the landing,
    'impact': dict(attack_max=10.0, peak_pos=(0.0, 0.25), decay=True),   # whoosh centred on the event)
    'glitch': dict(attack_max=None, peak_pos=None, decay=False),  # stepped noise: a 5 ms attack is not meaningful
    'riser': dict(attack_max=None, peak_pos=(0.8, 1.0), decay=False),
    'whoosh': dict(attack_max=None, peak_pos=(0.3, 0.7), decay=False),
}


# ------------------------------------------------------------------------------------------------ io
def load(path, start=None, end=None):
    """(n, 2) float32 at 48 kHz via ffmpeg; mono sources are duplicated at full level (ffmpeg's own mono->stereo
    upmix is 3 dB down, which would read every mono file 3 LU quiet)"""
    if not os.path.isfile(path):
        raise FileNotFoundError(path)
    q = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a:0', '-show_entries', 'stream=channels',
                        '-of', 'csv=p=0', path], capture_output=True, text=True)
    mono = q.stdout.strip().split(',')[0] == '1'
    cmd = ['ffmpeg', '-v', 'error', '-nostdin']
    if start:
        cmd += ['-ss', str(start)]
    cmd += ['-i', path]
    if end is not None:
        cmd += ['-t', str(end - (start or 0.0))]
    cmd += ['-vn', '-ac', '1' if mono else '2', '-ar', str(SR), '-f', 'f32le', '-']
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode != 0:
        raise RuntimeError(f'ffmpeg could not read {path}: ' + p.stderr.decode('utf-8', 'replace').strip()[:300])
    x = np.frombuffer(p.stdout, np.float32)
    if mono:
        return np.stack([x, x], axis=1)
    return x[: len(x) // 2 * 2].reshape(-1, 2).copy()


def db(v, floor=1e-12):
    return float(20 * np.log10(max(float(v), floor)))


def _stereo(x):
    x = np.asarray(x, np.float32)
    return np.stack([x, x], axis=1) if x.ndim == 1 else x


# ------------------------------------------------------------------------------------------------ measurements
def frame_rms(m, win):
    n = len(m) // win
    if n == 0:
        return np.array([math.sqrt(float(np.mean(m.astype(np.float64) ** 2)) + 1e-20)])
    f = m[: n * win].reshape(n, win).astype(np.float64)
    return np.sqrt(np.mean(f ** 2, axis=1) + 1e-20)


def smooth_env(m, win_ms):
    """RMS envelope, one value per ms, each over a centred win_ms window"""
    m = np.asarray(m, np.float64)
    n, h, w2 = len(m), SR // 1000, max(1, int(win_ms * SR / 2000))
    c = np.concatenate([[0.0], np.cumsum(m * m)])
    mid = np.arange(0, n, h) + h // 2
    a, b = np.clip(mid - w2, 0, n), np.clip(mid + w2, 0, n)
    return np.sqrt((c[b] - c[a]) / np.maximum(b - a, 1) + 1e-20)


def envelope_times(m):
    """attack_at / peak_at (s), attack_ms (first event 10%->90%, 5 ms env), decay_ms (peak -> -30 dB for 20 ms)"""
    e5, e10 = smooth_env(m, 5), smooth_env(m, 10)
    i0 = int(np.argmax(e5 >= e5.max() * 0.1))
    loc = e5[i0: i0 + 300]
    ip = int(np.argmax(e10))
    after = e10[ip:]
    ahead = ndimage.maximum_filter1d(after, size=21, origin=-10, mode='nearest')
    below = np.nonzero(ahead < e10[ip] * 10 ** (-30 / 20))[0]
    return {'attack_at': round(i0 / 1000, 3), 'peak_at': round(ip / 1000, 3),
            'attack_ms': float(int(np.argmax(loc >= 0.9 * loc.max()))) if len(loc) else None,
            'decay_ms': float(below[0]) if len(below) else None}


def true_peak_dbtp(x, chunk=SR * 10, pad=256):
    """4x oversampled peak, in 10 s chunks (padded) so long files stay light on memory"""
    x = _stereo(x)
    best = 0.0
    for s in range(0, len(x), chunk):
        a, b = max(0, s - pad), min(len(x), s + chunk + pad)
        y = signal.resample_poly(x[a:b], 4, 1, axis=0)
        lo, hi = (s - a) * 4, (min(len(x), s + chunk) - a) * 4
        best = max(best, float(np.abs(y[lo:hi]).max()) if hi > lo else 0.0)
    return db(best)


def _kw(x):
    """BS.1770 K-weighting at 48 kHz"""
    b1, a1 = [1.53512485958697, -2.69169618940638, 1.19839281085285], [1.0, -1.69065929318241, 0.73248077421585]
    b2, a2 = [1.0, -2.0, 1.0], [1.0, -1.99004745483398, 0.99007225036621]
    return signal.lfilter(b2, a2, signal.lfilter(b1, a1, x, axis=0), axis=0)


def loudness_curve(x, win=0.4, hop=0.1):
    """(t_mid, LUFS) of sliding blocks: win 0.4 = momentary, 3.0 = short-term"""
    y = _kw(_stereo(x).astype(np.float64))
    p = np.cumsum(np.concatenate([np.zeros((1, 2)), y ** 2]), axis=0)
    w, h = int(win * SR), int(hop * SR)
    if len(y) < w:
        ms = (p[-1] - p[0]) / max(1, len(y))
        return np.array([len(y) / SR / 2]), np.array([-0.691 + 10 * np.log10(ms.sum() + 1e-20)])
    st = np.arange(0, len(y) - w + 1, h)
    ms = (p[st + w] - p[st]) / w
    return (st + w / 2) / SR, -0.691 + 10 * np.log10(ms.sum(axis=1) + 1e-20)


def integrated_lufs(x):
    t, L = loudness_curve(x, 0.4, 0.1)
    L = L[L > -70]
    if not len(L):
        return -70.0
    rel = 10 * np.log10(np.mean(10 ** (L / 10))) - 10
    L2 = L[L > rel]
    return float(10 * np.log10(np.mean(10 ** (L2 / 10)))) if len(L2) else float(rel + 10)


def lra(x):
    t, S = loudness_curve(x, 3.0, 0.1)
    S = S[S > -70]
    if len(S) < 5:
        return None
    rel = 10 * np.log10(np.mean(10 ** (S / 10))) - 20
    S = S[S > rel]
    return float(np.percentile(S, 95) - np.percentile(S, 10)) if len(S) > 4 else None


def onsets(m, delta=0.07):
    """spectral-flux onsets (s): log-magnitude flux at 48 kHz (2048/512), peaks over a moving median + delta of the
    normalised curve, >= 50 ms apart"""
    m = np.asarray(m, np.float32)
    if len(m) < 4096:
        return []
    f, t, Z = signal.stft(m, SR, nperseg=2048, noverlap=2048 - 512, boundary=None)
    L = np.log1p(100 * np.abs(Z))
    flux = np.r_[0, np.maximum(0, np.diff(L, axis=1)).sum(axis=0)]
    flux = flux / (flux.max() + 1e-12)
    base = ndimage.median_filter(flux, size=15, mode='nearest')
    pk, _ = signal.find_peaks(flux, height=base + delta, distance=max(1, int(0.05 * SR / 512)))
    return [round(float(t[i] - 512 / SR), 3) for i in pk]


def brightness_hz(m):
    """median magnitude-weighted spectral centroid over frames within 30 dB of the loudest"""
    m = np.asarray(m, np.float32)
    if len(m) < 1024:
        return None
    f, t, Z = signal.stft(m, SR, nperseg=1024, noverlap=768, boundary=None)
    A = np.abs(Z)
    e = A.sum(axis=0)
    act = e >= e.max() * 10 ** (-30 / 20)
    if not act.any():
        return None
    c = (f[:, None] * A[:, act]).sum(axis=0) / (A[:, act].sum(axis=0) + 1e-20)
    return int(np.median(c))


def measure(src, start=None, end=None, light=False):
    """measurements of a file path or a 48 kHz array (n,) / (n, 2); light=True skips onsets"""
    if start is not None and start < 0:
        raise ValueError(f'start must be >= 0 s (got {start:g})')
    if end is not None and end <= (start or 0.0):
        raise ValueError(f'end ({end:g} s) must be greater than start ({start or 0.0:g} s)')
    x = load(src, start, end) if isinstance(src, str) else _stereo(src)
    m = x.mean(axis=1)
    n = len(m)
    r = {'duration': round(n / SR, 3)}
    if n < int(0.005 * SR):
        r['error'] = 'too short to measure (or unreadable)'
        return r
    pk = float(np.abs(x).max())
    r['peak_dbfs'] = round(db(pk), 1)
    r['true_peak_dbtp'] = round(true_peak_dbtp(x), 1)
    r['rms_dbfs'] = round(db(math.sqrt(float(np.mean(x.astype(np.float64) ** 2)))), 1)
    if n >= int(0.4 * SR):
        r['lufs'] = round(integrated_lufs(x), 1)
        if n >= 3 * SR:
            r['short_term_max_lufs'] = round(float(loudness_curve(x, 3.0, 0.5)[1].max()), 1)
        v = lra(x) if n >= 6 * SR else None
        if v is not None:
            r['lra_lu'] = round(v, 1)
    r['clipped_samples'] = int(np.sum(np.abs(x) >= 0.999))
    r['dc'] = round(float(np.mean(m)), 5)
    r20 = frame_rms(m, int(0.02 * SR))
    r['noise_floor_dbfs'] = round(db(np.percentile(r20, 10)), 1)
    r['dynamic_range_db'] = round(db(r20.max()) - r['noise_floor_dbfs'], 1)
    r['digital_silence_frac'] = round(float(np.mean(np.all(np.abs(x) < 1e-6, axis=1))), 4)
    mid, side = (x[:, 0] + x[:, 1]) / 2, (x[:, 0] - x[:, 1]) / 2
    sm = float(np.sqrt(np.mean(side ** 2)))
    r['side_to_mid_db'] = round(db(sm) - db(np.sqrt(np.mean(mid ** 2)) + 1e-12), 1) if sm > 1e-7 else None
    if np.std(x[:, 0]) > 1e-9 and np.std(x[:, 1]) > 1e-9:
        r['correlation'] = round(float(np.corrcoef(x[:, 0], x[:, 1])[0, 1]), 3)
    r.update(envelope_times(m))
    seg = m.astype(np.float64)
    nfft = 1 << int(min(16, max(10, math.ceil(math.log2(max(1024, min(len(seg), 65536)))))))
    f, P = signal.welch(seg, SR, nperseg=min(nfft, len(seg)))
    P = P + 1e-30
    tot = float(P.sum())
    r['centroid_hz'] = int(float((f * P).sum() / tot))
    c = np.cumsum(P) / tot
    r['rolloff95_hz'] = int(f[min(len(f) - 1, int(np.searchsorted(c, 0.95)))])
    r['bands_db'] = {k: round(10 * math.log10(float(P[(f >= a) & (f < b)].sum()) / tot + 1e-12), 1)
                     for k, (a, b) in BANDS.items()}
    edges = 20 * 2 ** (np.arange(0, 31) / 3)
    lv = np.array([10 * math.log10(float(P[(f >= a) & (f < b)].mean())) if np.any((f >= a) & (f < b)) else -300
                   for a, b in zip(edges[:-1], edges[1:])])
    ok = np.where(lv >= lv.max() - 60)[0]
    r['bandwidth_hz'] = int(edges[ok[-1] + 1]) if len(ok) else None
    r['flatness'] = round(float(np.exp(np.mean(np.log(P))) / np.mean(P)), 4)
    r['brightness_hz'] = brightness_hz(m)
    r['tonal_peak_ratio_db'] = round(10 * math.log10(float(P.max() / np.median(P))), 1)
    e400 = frame_rms(m, int(0.4 * SR)).max() if n >= int(0.4 * SR) else r20.max()
    tail = m[-int(0.1 * SR):]
    r['tail_db'] = round(db(math.sqrt(float(np.mean(tail.astype(np.float64) ** 2)))) - db(e400), 1)
    if not light:
        on = onsets(m)
        r['onsets'] = on[:200]
        r['onset_count'] = len(on)
        r['onsets_per_s'] = round(len(on) / (n / SR), 2)
    return r


# ------------------------------------------------------------------------------------------------ cheap-synth signs
def _frames(y, n, hop=None):
    hop = hop or n
    k = 1 + (len(y) - n) // hop if len(y) >= n else 0
    if k <= 0:
        return np.pad(y, (0, n - len(y)))[None, :]
    idx = np.arange(n)[None, :] + hop * np.arange(k)[:, None]
    return y[idx]


def signal_features(x):
    """earshot realness signal measurements of a clip (None when silent / too short); run on a 32 kHz copy
    normalised to peak 1, so source rate, codec cut-off and level don't matter"""
    m = np.asarray(_stereo(x).mean(axis=1) if np.ndim(x) == 2 else x, np.float64)
    if len(m) < int(0.02 * SR) or np.abs(m).max() < 1e-7:
        return None
    if db(math.sqrt(float(np.mean(m ** 2)))) <= -60:
        return None
    f = {'silence_frac': float(np.mean(np.abs(m) < 1e-6))}
    y = signal.resample_poly(m, 2, 3)  # 48 kHz -> 32 kHz
    y /= np.abs(y).max() + 1e-12
    sr = 32000
    rr = np.sqrt(np.mean(_frames(y, 640) ** 2, axis=1) + 1e-30)
    rdb = 20 * np.log10(rr)
    f['floor_db'] = float(max(-140.0, np.percentile(rdb, 10) - rdb.max()))
    fr, P = signal.welch(y, sr, nperseg=min(2048, len(y)))
    band = (fr >= 40) & (fr <= 15000)
    Pb = P[band] + 1e-30
    f['log_flatness'] = float(np.log10(np.exp(np.mean(np.log(Pb))) / np.mean(Pb)))
    f['peakiness_db'] = 10 * math.log10(max(float(Pb.max() / np.median(Pb)), 1e-30))
    k = max(1, int(0.01 * len(Pb)))
    f['line_share'] = float(np.sort(Pb)[-k:].sum() / Pb.sum())
    win = np.hanning(1024)
    S = np.abs(np.fft.rfft(_frames(y, 1024, 256) * win, axis=1)) ** 2 + 1e-30
    fb = np.fft.rfftfreq(1024, 1 / sr)
    sb = (fb >= 40) & (fb <= 15000)
    S = S[:, sb]
    e = 10 * np.log10(S.sum(axis=1))
    loud = e > e.max() - 30
    L = 10 * np.log10(S[loud])
    f['spec_floor_db'] = float(np.median(np.percentile(L, 10, axis=1) - L.max(axis=1)))
    act = e > e.max() - 50
    quiet = act & (e <= np.percentile(e[act], 25)) if act.sum() >= 8 else act
    qs = S[quiet].mean(axis=0) if quiet.any() else S.mean(axis=0)
    f['quiet_flat'] = float(np.log10(np.exp(np.mean(np.log(qs))) / np.mean(qs)))
    i = np.clip(S.argmax(axis=1), 2, S.shape[1] - 3)
    rows = np.arange(len(S))
    share = sum(S[rows, i + o] for o in (-2, -1, 0, 1, 2)) / S.sum(axis=1)
    tonal = act & (share > 0.5)
    f['tonal_frames'] = float(tonal.sum() / max(1, act.sum()))
    f['pitch_wobble'] = float('nan')
    trip = tonal[:-2] & tonal[1:-1] & tonal[2:]
    if trip.sum() >= 4:
        a, b, c = (np.log(S[rows, i + o]) for o in (-1, 0, 1))
        cents = 1200 * np.log2(np.maximum(fb[sb][i] + 0.5 * (a - c) / (a - 2 * b + c - 1e-12) * (fb[1] - fb[0]), 20))
        d2 = np.abs(cents[2:] - 2 * cents[1:-1] + cents[:-2])[trip]
        f['pitch_wobble'] = float(np.log10(np.median(d2) + 0.01))
    ya = y[np.abs(y) > 0]
    f['crest_db'] = float(20 * np.log10(1.0 / (np.sqrt(np.mean(ya ** 2)) + 1e-12))) if len(ya) else 0.0
    return f


def pure_tone(f):
    """a pure, dead-steady tone (test tone / bare oscillator)"""
    w = f.get('pitch_wobble', float('nan'))
    return (f.get('tonal_frames', 0) >= 0.95 and f.get('line_share', 0) >= 0.9 and f.get('crest_db', 99) <= 4.5
            and (not np.isfinite(w) or w <= -1.0))


_WORDS = {
    'spec_floor_db': 'no mic/room noise between partials',
    'log_flatness': 'spectrum is a few pure lines over near-silence',
    'peakiness_db': 'one spectral line towers over the rest',
    'quiet_flat': 'quiet parts are tonal tails, not room noise',
    'pitch_wobble': 'pitch dead steady like an oscillator',
    'crest_db': 'flat level (low crest): oscillator-like',
}


def synth_flags(f):
    """[(side, precision, text)] signal facts that fire; side 'synth' = cheap-synth sign, 'real' = natural transient"""
    if f is None:
        return []
    out = []
    if pure_tone(f):
        out.append(('synth', 0.99, 'pure dead-steady tone (test tone / bare oscillator)'))
    for feat, side, op, val, prec in FACTS:
        v = f.get(feat, float('nan'))
        if np.isfinite(v) and (v <= val if op == '<=' else v >= val):
            txt = 'sharp natural transients (high crest)' if side == 'real' else _WORDS[feat]
            out.append((side, prec, f'{txt} [{feat} {v:.1f}]'))
    return out


# ------------------------------------------------------------------------------------------------ checks
def check_deliver(r, lufs_target=-14.0, lufs_tol=2.0, tp_max=-1.0):
    out = []
    L = r.get('lufs')
    if L is None:
        out.append(('WARN', 'too short for integrated LUFS'))
    elif abs(L - lufs_target) > lufs_tol:
        out.append(('WARN', f'{L} LUFS is {L - lufs_target:+.1f} LU from {lufs_target:g} '
                            f'({"platform will turn it down" if L > lufs_target else "will play quieter than other reels"})'))
    else:
        out.append(('OK', f'{L} LUFS (target {lufs_target:g} +-{lufs_tol:g})'))
    tp = r.get('true_peak_dbtp')
    out.append(('WARN' if tp is not None and tp > tp_max else 'OK',
                f'true peak {tp} dBTP (max {tp_max:g}; above it AAC can clip)'))
    out.append(('WARN' if r.get('clipped_samples') else 'OK', f'{r.get("clipped_samples", 0)} clipped samples'))
    if abs(r.get('dc', 0)) > 0.005:
        out.append(('WARN', f'DC offset {r["dc"]}'))
    td = r.get('tail_db')
    if td is not None:
        out.append(('WARN' if td > -30 else 'OK', f'last 100 ms at {td} dB vs loudest 400 ms '
                                                  f'({"abrupt end: check the afade out" if td > -30 else "faded out"})'))
    return out


def check_sfx(r, f, kind=None):
    out = []
    rule = KIND_RULES.get(kind or '', {})
    a, d, dur, pa = r.get('attack_ms'), r.get('decay_ms'), r.get('duration') or 0, r.get('peak_at')
    if kind == 'impact' and pa is not None and pa > 0.05:  # a designed hit with a swell-in: placed by its peak (bank)
        out.append(('WARN' if pa > 0.7 else 'OK', f'pre-swelled hit: peak {pa:.3f} s after the start; place its peak '
                                                  f'on the cue (mix_sfx bank mode does)' + (', long run-in' if pa > 0.7 else '')))
        rule = {k: v for k, v in rule.items() if k not in ('attack_max', 'peak_pos')}
    if rule.get('attack_max') is not None and a is not None:
        out.append(('WARN' if a > rule['attack_max'] else 'OK',
                    f'attack {a:g} ms (an {kind} should land in <= {rule["attack_max"]:g} ms)'))
    if rule.get('peak_pos') and pa is not None and dur:
        lo, hi = rule['peak_pos']
        pos = pa / dur
        out.append(('WARN' if not (lo <= pos <= hi) else 'OK',
                    f'peak at {pa:.3f} s = {pos:.0%} of the sound ({kind}: peak at {lo:.0%}-{hi:.0%})'))
    if rule.get('decay'):
        out.append(('WARN' if d is None else 'OK',
                    'no -30 dB decay inside the file (cut off or sustained)' if d is None else f'decays 30 dB in {d:g} ms'))
    if not any(rule.values()):
        out.append(('INFO', f'attack {a} ms, decay {d} ms, peak at {pa} s' +
                    ('' if rule else ' (pass --kind for a verdict)')))
    fl = synth_flags(f)
    syn = [t for s, _, t in fl if s == 'synth']
    real = [t for s, _, t in fl if s == 'real']
    if syn:
        out.append(('FLAG', f'{len(syn)} cheap-synth sign(s): ' + '; '.join(syn) +
                    ' (signal evidence only; earshot realness gives the model verdict)'))
    elif f is not None:
        out.append(('OK', 'no cheap-synth signal signs' + (f'; {real[0]}' if real else '')))
    return out


def check_music(r):
    b = r.get('bands_db') or {}
    return [('INFO', f'bands {" ".join(f"{k} {v}" for k, v in b.items())} dB; flatness {r.get("flatness")}; '
                     f'brightness {r.get("brightness_hz")} Hz; noise floor {r.get("noise_floor_dbfs")} dBFS; '
                     f'{r.get("lufs")} LUFS' + (f', LRA {r["lra_lu"]} LU' if r.get('lra_lu') is not None else '') +
                     (f'; {r["onsets_per_s"]} onsets/s' if 'onsets_per_s' in r else ''))]


# ------------------------------------------------------------------------------------------------ text / cli
def summary(r, name):
    if r.get('error'):
        return f'{name}: {r["error"]}'
    if r.get('peak_dbfs', 0) < -70:
        return f'{name}: {r["duration"]:.3f} s, near-silent (peak {r["peak_dbfs"]:.0f} dBFS): nothing to measure'
    parts = [f'{name}: {r["duration"]:.3f} s, peak {r["peak_dbfs"]} dBFS (true peak {r["true_peak_dbtp"]} dBTP)']
    if r.get('lufs') is not None:
        parts.append(f'{r["lufs"]} LUFS' + (f', LRA {r["lra_lu"]} LU' if r.get('lra_lu') is not None else ''))
    env = f'attack {r["attack_ms"]:g} ms' if r.get('attack_ms') is not None else ''
    env += (', ' if env else '') + (f'decay {r["decay_ms"]:g} ms' if r.get('decay_ms') is not None else
                                    'no -30 dB decay (sustained or cut off)')
    parts.append(f'noise floor {r["noise_floor_dbfs"]} dBFS, {env}, brightness {r.get("brightness_hz")} Hz, '
                 f'flatness {r.get("flatness")}')
    if r.get('clipped_samples'):
        parts.append(f'{r["clipped_samples"]} clipped samples')
    return '; '.join(parts) + '.'


def _synth_sfx():
    """fx.py's 4 built-in synth SFX rendered in memory: [(name, kind, array)]. Only the sfx_* functions are taken
    from fx.py (parsed, not imported), so this runs without OpenCV and always measures the current fx.py code"""
    import ast
    src_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fx.py')
    with open(src_path, encoding='utf-8') as fh:
        tree = ast.parse(fh.read(), src_path)
    names = ('sfx_whoosh', 'sfx_impact', 'sfx_riser', 'sfx_glitch')
    mod = ast.Module(body=[n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names], type_ignores=[])
    ns = {'np': np}
    exec(compile(mod, src_path, 'exec'), ns)  # noqa: S102  (our own kit file, function defs only)
    return [(n, n[4:], ns[n](sr=SR)) for n in names]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('files', nargs='*')
    ap.add_argument('--start', type=float)
    ap.add_argument('--end', type=float)
    ap.add_argument('--light', action='store_true', help='skip onsets')
    ap.add_argument('--check', choices=['deliver', 'sfx', 'music'])
    ap.add_argument('--kind', choices=sorted(KIND_RULES), help='SFX kind for --check sfx')
    ap.add_argument('--lufs-target', type=float, default=-14.0)
    ap.add_argument('--lufs-tol', type=float, default=2.0)
    ap.add_argument('--tp-max', type=float, default=-1.0)
    ap.add_argument('--synth-sfx', action='store_true', help="measure fx.py's built-in synth SFX (implies --check sfx)")
    ap.add_argument('--out', help='folder for audio_measure.json')
    ap.add_argument('--json', action='store_true', help='print JSON instead of text')
    a = ap.parse_args()
    if not a.files and not a.synth_sfx:
        ap.error('give at least one file, or --synth-sfx')
    items = [(os.path.basename(p), a.kind, p) for p in a.files]
    if a.synth_sfx:
        items += _synth_sfx()
    res, lines, bad = [], [], 0
    for name, kind, src in items:
        try:
            r = measure(src, a.start, a.end, light=a.light) if isinstance(src, str) else measure(src, light=a.light)
        except Exception as e:  # noqa: BLE001  (one bad file must not stop the batch)
            r = {'error': f'{type(e).__name__}: {str(e)[:200]}'}
            bad += 1
        r['file'] = src if isinstance(src, str) else name
        chk = []
        if not r.get('error'):
            mode = 'sfx' if not isinstance(src, str) else a.check
            if mode == 'deliver':
                chk = check_deliver(r, a.lufs_target, a.lufs_tol, a.tp_max)
            elif mode == 'sfx':
                x = load(src, a.start, a.end) if isinstance(src, str) else _stereo(src)
                sf = signal_features(x)
                r['signal'] = {k: (round(v, 3) if np.isfinite(v) else None) for k, v in (sf or {}).items()}
                chk = check_sfx(r, sf, kind)
            elif mode == 'music':
                chk = check_music(r)
        r['checks'] = [{'level': lv, 'text': t} for lv, t in chk]
        r['summary'] = summary(r, name)
        res.append(r)
        lines.append(r['summary'])
        lines += [f'  [{lv}] {t}' for lv, t in chk]
    if a.out:
        os.makedirs(a.out, exist_ok=True)
        with open(os.path.join(a.out, 'audio_measure.json'), 'w', encoding='utf-8') as fh:
            json.dump(res if len(res) > 1 else res[0], fh, indent=1)
    print(json.dumps(res if len(res) > 1 else res[0], indent=1) if a.json else '\n'.join(lines))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
