#!/usr/bin/env python3
"""LUFFY mix v7 = v6 + voice line 1 ends naturally: the source clip cuts the "-fy" vowel (-32 -> -77 dB in 40 ms),
so the vowel is extended with crossfaded grains + a natural decay + a short room tail, and the line moves earlier so the
finished name decays into the 2.50 hit (lead-in fade kept, dipped 3 dB under the tail).
LUFFY mix v6 (saved script; mix_v4 was built inline).
1. Recover mix_v4's music gain curve by per-window least squares (music + each voice line as regressors).
2. Rebuild: voice line 1 moved +VSH so 'Luffy' ends tight on the music hit (approved lead-in fade kept).
3. Voice line 2b ("...and become the King of Pirates!"): music ducked DUCK_DB (never muted) + presence-band
   cut on the music so the words read; then a short vacuum dip and an impact comeback on the climax hit.
Usage: python3 make_mix_v6.py  ->  ../build/mix_v7.wav (+ prints the gain table)"""
import subprocess, numpy as np, scipy.signal as sg, os
R = os.path.dirname(os.path.abspath(__file__)); SR = 48000
def load(f, ch=2):
    b = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", str(ch), "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
    return np.frombuffer(b, np.float32).reshape(-1, ch).copy()
MIX4 = load(f"{R}/../build/mix_v4.wav"); MUS = load(f"{R}/music_new.mp3"); VOI = load(f"{R}/voice.mp3")
N = len(MIX4); MOFF = 1.3285625                                  # edit = music_new time + MOFF
SEGS = {"v1": (1.30, 3.30, -0.806), "v2a": (4.78, 7.30, 19.880), "v2b": (10.22, 12.75, 25.400)}   # src a, b, offset
VSH = -0.094                                                        # v7: src 3.20 (vowel end) -> edit 2.30, tail decays into the 2.50 hit
T_V2B = (10.28 + 25.40, 12.60 + 25.40)                              # 35.68 .. 38.00 edit
T_HIT = 35.65 + 2.50                                                # climax hit (cues_master T1) in edit time
DUCK_DB, PRES_DB, VOICE_B_DB = -11.0, -6.0, 2.0
def place(sig, t0):
    out = np.zeros((N, sig.shape[1]), np.float32); s = int(round(t0 * SR))
    a, b = max(0, s), min(N, s + len(sig)); out[a:b] = sig[a - s:b - s]; return out
def vseg(name, extra=0.0):
    a, b, off = SEGS[name]; seg = VOI[int(a * SR):int(b * SR)].copy()
    f = int(0.02 * SR); seg[:f] *= np.linspace(0, 1, f)[:, None]; seg[-f:] *= np.linspace(1, 0, f)[:, None]
    return place(seg, a + off + extra)
M = place(MUS, MOFF); V = {k: vseg(k) for k in SEGS}
def v1_natural(extra):
    """voice line 1 with a finished '-fy': grains from the steady vowel (src 3.10-3.19), 0.26 s decaying sustain, room tail."""
    a, b, off = SEGS["v1"]; cut = 3.19
    body = VOI[int(a * SR):int(cut * SR)].copy()
    rng = np.random.default_rng(7); gl = int(0.040 * SR); hop = gl // 2; L = int(0.32 * SR)
    win = np.hanning(gl)[:, None].astype(np.float32); sus = np.zeros((L + gl, 2), np.float32)
    for k_ in range(0, L, hop):
        p0 = int(rng.uniform(3.10, 3.19 - 0.040) * SR); sus[k_:k_ + gl] += VOI[p0:p0 + gl] * win
    ref = np.sqrt((VOI[int(3.13 * SR):int(cut * SR)] ** 2).mean()); cur = np.sqrt((sus[gl:gl + int(0.06 * SR)] ** 2).mean())
    sus *= ref / (cur + 1e-9)                                     # level-match the sustain to the vowel's last 60 ms
    tt_ = np.arange(len(sus)) / SR
    sus *= (np.exp(-tt_ / 0.10) * np.clip(1 - tt_ / 0.32, 0, 1))[:, None].astype(np.float32)   # natural vowel decay (~-20 dB by 0.17 s)
    xf = int(0.025 * SR)                                                                           # crossfade original -> sustain
    seg = np.concatenate([body[:-xf], body[-xf:] * np.linspace(1, 0, xf)[:, None] + sus[:xf] * np.linspace(0, 1, xf)[:, None], sus[xf:]])
    f = int(0.02 * SR); seg[:f] *= np.linspace(0, 1, f)[:, None]
    ir_t = np.arange(int(0.7 * SR)) / SR                                                           # small room: 0.7 s exp noise IR
    ir = (np.random.default_rng(3).standard_normal((len(ir_t), 2)) * np.exp(-ir_t / 0.12)[:, None]).astype(np.float32)
    ir /= np.sqrt((ir ** 2).sum(0)); wet = np.stack([sg.fftconvolve(seg[:, c], ir[:, c]) for c in range(2)], 1).astype(np.float32)
    dry = np.vstack([seg, np.zeros((len(wet) - len(seg), 2), np.float32)])
    return place(dry + 0.22 * wet, a + off + extra)
V1N = v1_natural(VSH)
if os.environ.get("V1DEBUG"):
    v=V1N.mean(1)
    for t0 in np.arange(1.9, 2.75, 0.025): print(f"{t0:.3f}:{20*np.log10(np.sqrt((v[int(t0*SR):int((t0+.025)*SR)]**2).mean())+1e-9):.0f}", end=" ")
    raise SystemExit
# ---- 1. recover gains (mono, 20 ms windows)
w = int(0.02 * SR); nw = N // w
mono = lambda x: x[:nw * w].mean(1).reshape(nw, w)
y, m_ = mono(MIX4), mono(M); vs = {k: mono(v) for k, v in V.items()}
gm = np.zeros(nw); gv = {k: [] for k in V}
for i in range(nw):
    cols = [m_[i]] + [vs[k][i] for k in V if np.abs(vs[k][i]).max() > 1e-4]
    keys = ["m"] + [k for k in V if np.abs(vs[k][i]).max() > 1e-4]
    A = np.stack(cols, 1)
    if np.abs(A[:, 0]).max() < 1e-5 and len(cols) == 1: continue
    sol = np.linalg.lstsq(A, y[i], rcond=None)[0]
    for k_, s_ in zip(keys, sol):
        if k_ == "m": gm[i] = s_
        else: gv[k_].append(s_)
gvm = {k: float(np.median(v)) for k, v in gv.items()}
silent = np.abs(m_).max(1) < 1e-4
gm = np.where(silent, 0, gm); gm = sg.medfilt(gm, 5)
print("voice gains", {k: round(v, 3) for k, v in gvm.items()})
# ---- 2/3. new music gain curve
t = (np.arange(nw) + 0.5) * w / SR
g = gm.copy(); base = float(np.median(gm[(t > 10) & (t < 24)]))
def ramp(x, a, b): return np.clip((x - a) / (b - a), 0, 1)
duck = 10 ** (DUCK_DB / 20)
inn = ramp(t, T_V2B[0] - 0.18, T_V2B[0] - 0.02)                       # duck in just before the first word
target = np.minimum(g, base * duck)
g = g * (1 - inn) + target * inn
tail = ramp(t, 2.12, 2.22) * (1 - ramp(t, 2.44, 2.50))                       # v7: lead-in dips 3 dB under the '-fy' tail
g = g * (1 - tail * (1 - 10 ** (-3 / 20)))
vac0 = T_HIT - 0.12                                                   # vacuum: ~7 frames sucked back before the hit
vac = ramp(t, vac0, T_HIT - 0.01) ** 2
g = np.where((t >= vac0) & (t < T_HIT), g * (1 - vac) + base * 10 ** (-16 / 20) * vac, g)
after = t >= T_HIT                                                    # comeback: full + 3 dB bump decaying over 0.5 s
g = np.where(after, base * (1 + (10 ** (3 / 20) - 1) * np.exp(-(t - T_HIT) / 0.5)), g)
g = np.where(t >= T_HIT + 3.0, gm, g)                                  # back to the v4 curve once the bump is gone
# smooth to sample rate (keep the hit edge sharp: 2 ms ramp)
gs = np.interp(np.arange(N) / SR, t, g).astype(np.float32)
k = int(0.002 * SR); edge = int(T_HIT * SR)
gs[:edge] = np.convolve(gs[:edge], np.ones(k) / k, "same")
# presence-band cut on the music under voice 2b (2-4.5 kHz), fades in/out with the duck
f, tt, Z = sg.stft(M.T, SR, nperseg=2048, noverlap=1536)
band = ((f > 2000) & (f < 4500)).astype(np.float32)[:, None]
amt = np.interp(tt, t, inn * (t < T_HIT - 0.12))
Z = Z * (1 - band * (1 - 10 ** (PRES_DB / 20)) * amt[None, :])[None]
Mf = sg.istft(Z, SR, nperseg=2048, noverlap=1536)[1].T[:N].astype(np.float32)
if len(Mf) < N: Mf = np.vstack([Mf, np.zeros((N - len(Mf), 2), np.float32)])
out = Mf * gs[:, None]
out += V1N * gvm["v1"] + V["v2a"] * gvm["v2a"] + V["v2b"] * gvm["v2b"] * 10 ** (VOICE_B_DB / 20)
# peak control: gain-riding limiter at -1 dBFS
pk = np.abs(out).max(1); ceil = 10 ** (-1 / 20)
need = np.maximum(1, pk / ceil)
import scipy.ndimage as nd
env = nd.maximum_filter1d(need, 480)                                # 10 ms hold (look-ahead + release)
env = np.maximum(np.convolve(env, np.ones(240) / 240, "same"), need)
out = out / env[:, None]
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", f"{R}/../build/mix_v7.wav"],
               input=out.astype(np.float32).tobytes(), check=True)
def db(x, a, b): s = x[int(a * SR):int(b * SR)]; return round(20 * np.log10(np.sqrt((s ** 2).mean()) + 1e-9), 1)
for a, b, lab in [(2.2, 2.3, "vowel steady"), (2.3, 2.4, "tail 1"), (2.4, 2.5, "tail 2"), (2.5, 2.6, "hit"), (1.4, 2.4, "voice1 + lead-in"), (2.5, 4.5, "chop 1"), (33.5, 35.6, "before 2b"), (35.7, 37.95, "under 2b"),
                  (38.03, 38.14, "vacuum"), (38.15, 38.6, "comeback"), (39, 41, "climax")]:
    print(f"{lab:18s} v4 {db(MIX4, a, b):6.1f} dB   v6 {db(out, a, b):6.1f} dB   music-only v6 {db(Mf * gs[:, None], a, b):6.1f}")
print("peak v6", round(float(np.abs(out).max()), 3))
