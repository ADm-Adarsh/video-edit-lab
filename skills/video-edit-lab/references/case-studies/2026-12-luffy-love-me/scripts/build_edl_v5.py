#!/usr/bin/env python3
"""LUFFY v3 edl: every cut on the music's grid or a measured cue (cues_master.json), cut on the exact frame.
Grid (least squares on the phrase hits): G(k) = 2.8501 + k * 0.18631 s (k = 1/4 beat; beat 0.74523 s; phrase = 16).
Writes edl_v5.json + map_e5/ (music map in edit time with a cue-driven bass envelope, so every renderer layer
reacts to the same cues)."""
import json, os, sys, numpy as np
sys.path.insert(0, sys.argv[1])
from window_check import load, check
TM, FPS, ROOT = 2.50, 60, "/home/claude/luffy"
G0, ST = 2.8501, 0.18631
CU = json.load(open(f"{ROOT}/map/cues_master.json"))
CUES = [(t, s) for t, s, _ in CU["cues"]]
def g(k): return G0 + k * ST
def snap(t, tol=1.6 / 60):
    """use the measured cue if one sits within tol of t (exact onset frame), else t."""
    c = [x for x in CUES if abs(x[0] - t) <= tol and x[1] >= 0.3]
    return max(c, key=lambda x: x[1])[0] if c else t
def k(n): return round(snap(g(n)), 4)

SL = [
 # ---- chop 3 (chop 1-2 + both flickers + fades are in the intro file, ending at music 5.833)
 (5.8333, "A", 4.70, {"cam": {"y": [-40, 30], "z": [1.06, 1.02], "ease": "sine_drift"}}),   # A3 hat tip (T1)
 (6.8333, "A", 31.76, {}),                                                                 # A18 wet grin (cue)
 (7.3500, "A", 30.51, {}),                                                                 # A17 smirk (cue)
 (8.3800, "black", 0, {}),                                                                 # silence -> black (fade from 8.033 in react pass)
 # ---- build
 (8.8167, "A", 7.65, {}),                                                                  # A7 scream (T1)
 (9.6667, "A", 13.17, {}),                                                                 # A10 bandaged (T2)
 (10.6667, "A", 11.71, {}),                                                                # A9 haki arm (T2)
 (11.1167, "A", 3.86, {"cam": {"z": [1.0, 1.10], "ease": "riser_in"}}),                    # A2 fist shards (T2, riser)
 (11.4500, "A", 124.02, {"cam": {"z": [1.06, 1.16]}}),                                     # A69 hand (turnaround)
 # ---- hook A: one cut per beat, 8th fills before phrases
 (k(48), "M", 5.55, {}),        # M4 G4 jump fist   PHRASE 11.78
 (k(52), "M", 33.05, {}),       # M19 grin stretched (A54 moved to the Kaido moment)
 (k(56), "M", 8.03, {}),        # M5 G4 punch
 (k(60), "M", 26.55, {}),       # M15 kid-art punch
 (k(62), "A", 102.95, {}),      # A61 fire punch (8th fill)
 (k(64), "A", 97.30, {}),       # A60 hat tip: sky swaps (comp_v4)   PHRASE 14.77
 (k(72), "A", 81.50, {}),       # A52 window punch
 (k(76), "A", 2.70, {}),        # A1 haki fist
 (k(78), "A", 95.92, {}),       # A59 red hawk (8th fill)
 (k(80), "M", 28.05, {"speed": [[0, 0.85], [1, 0.85]]}),   # M16 flying cutout + bg swaps (comp_v4)  PHRASE 17.76
 (k(88), "M", 29.55, {}),       # M17 grin thumb
 (k(92), "M", 39.55, {}),       # M23 wanted poster
 (k(94), "A", 41.68, {}),       # A22 smile at sea (8th fill)
 (k(96), "A", 111.15, {}),      # A65 wipe mouth    PHRASE 20.74
 (k(100), "A", 43.95, {}),      # A24 young Luffy, ship
 # ---- voice 2a (cuts on its syllables, which sit on the grid)
 (k(104), "B", 27.25, {"chapter": {"name": "red_chapter", "amount": 0.7}}),   # B13 Kaido   "I am the one"
 (k(108), "A", 88.47, {}),                                                    # A54 cutout vs Kaido (comp_v4)  "beat"
 # ---- swell
 (k(112), "B", 35.70, {"cam": {"z": [1.0, 1.10], "ease": "sine_drift"}}),     # B17 legs walking   PHRASE 23.72
 (k(120), "B", 20.90, {"cam": {"z": [1.02, 1.08]}}),                          # B9 walking flames (T2 25.20)
 (k(124), "B", 17.25, {}),                                                    # B7 coat turn (T2 25.97)
 (k(126), "A", 66.20, {}),                                                    # A48 Supernovas (roll 26.33)
 (k(127), "A", 58.40, {}),                                                    # A44 red figure (roll 26.52)
 # ---- hook B
 (k(128), "B", 1.05, {}),       # B1 fire dragon    PHRASE 26.70
 (k(132), "A", 64.35, {}),      # A46 hat shadow
 (k(136), "A", 104.22, {"speed": [[0, 0.8], [1, 0.8]]}),     # A62 serious close
 (k(140), "A", 91.86, {}),      # A56 fire eye (roll 28.95)
 (k(141), "A", 92.50, {}),      # A57 fire fist (29.12)
 (k(142), "A", 105.00, {}),     # A63 red hawk glow (29.32)
 (k(143), "A", 113.80, {}),     # A66 fire comet (29.50)
 (k(144), "A", 122.68, {}),     # A68 arms crossed  PHRASE 29.68
 (k(148), "A", 93.45, {}),      # A58 red kimono
 (k(152), "B", 29.85, {}),      # B15 fire stare
 (k(155), "A", 127.74, {"speed": [[0, 0.8], [1, 0.8]]}),   # A100 conqueror lightning (T2 31.73)
 (k(158), "B", 10.75, {}),      # B5 hat in fire (32.30)
 (k(159), "M", 38.05, {}),      # M22 hat close (32.48)
 (k(160), "A", 19.00, {}),      # A12 Luffy, head down  PHRASE 32.66
 # ---- voice 2b: the awakening
 (33.2167, "G", 120.30, {}),  # G40 drums (T2, "and become")
 (33.9667, "G", 125.50, {}),  # G41 the smile (T2)
 (34.5167, "G", 129.05, {"cam": {"z": [1.0, 1.16], "ease": "riser_in"}}),     # G42 rising (T2)
 # ---- climax
 (35.6500, "G", 3.25, {"look": {"shockwave": True}}),     # G1 Gear 5 grin   T1
 (36.6333, "G", 35.70, {}),                                # G12 laugh (T2)
 (37.0167, "G", 6.70, {}),                                 # G2 jump (T2)
 (k(188), "G", 26.75, {}),                                 # G9 laugh (beat 37.88)
 (38.0000, "G", 72.07, {"eyes": {"auto": "red", "color": [40, 40, 255], "radius": 22}}),   # G24 eyes  T1
 (39.6167, "G", 74.45, {}),                                # G25 vs Lucci (T2)
 (39.8667, "G", 86.80, {}),                                # G29 pink (T2)
 (k(200), "G", 9.60, {}),                                  # G3 flying (beat 40.11)
 (41.0000, "G", 62.42, {}),                                # G21 fist: roll prints -> colour on 41.60
 (k(212), "M", 11.55, {}),                                 # M7 manga clouds (beat 42.35)
 (43.2333, "G", 170.60, {}),                               # G56 lightning (T2)
 (43.9667, "G", 167.63, {}),                               # G55 grin: roll prints -> colour on 44.58
 (45.3333, "G", 140.35, {}),                               # G46 laughing walk  T1
 (46.0667, "G", 96.20, {}),                                # G33 laughing  T1
 (46.8167, "G", 42.60, {}),                                # G14 giant grin  T1
 # ---- final hit + cinematic synth
 (47.5667, "G", 137.24, {"speed": [[0, 0.49], [1, 0.49]], "out": {"type": "luma_hide", "frames": 40}}),   # G45 under the moon: ONE shot to the end (comp_v4 moon window)
]
SL.sort(key=lambda s: s[0])
MUS_END = 53.50
LAND = [5.8333, 8.8167, 11.7833, k(64), k(80), k(96), 23.7167, k(128), k(144), k(160), 35.65, 38.6167, 41.60, 44.5833, 45.3333, 46.0667, 46.8167, 47.5667]
ROLLS = [[11.1167, 11.45], [26.3333, 26.5167], [28.95, 29.1167, 29.3167, 29.5], [32.30, 32.4833]]   # climax rolls -> comp print reveal

segs = {s: load(f"{ROOT}/seg", s) for s in "AMBG"}
srcs = {s: f"{ROOT}/work/{s}.mp4" for s in "AMBG"}
slots = [{"t": 0.0, "src": "black", "t0": 0, "exact": True}]
bad = 0
for i, (t, s, t0, e) in enumerate(SL):
    t1 = SL[i + 1][0] if i + 1 < len(SL) else MUS_END
    D = t1 - t; sl = {"t": round(t + TM, 4), "src": s, "t0": t0, "exact": True}; sl.update(e)
    if s != "black":
        sp = e.get("speed", [[0, 1], [1, 1]])[0][1]; pre = 0.04
        J, CC = segs[s]
        c = [x for x in J['clips'] if x['s'] <= t0 + 0.02 < x['e']]
        if c and t0 < c[0]['s'] + 0.05 + pre + 0.02: t0 = round(c[0]['s'] + 0.05 + pre + 0.02, 3); sl["t0"] = t0
        ok, msg = check(J, CC, t0 - pre, D * sp + pre + 0.03, margin=0.05, cmin=0.35, lmax=60)
        if not ok:
            bad += 1; print(f"BAD {t:6.3f}->{t1:6.3f} D={D:4.2f} {s} {t0:7.2f} {msg}")
    slots.append(sl)
print("slots", len(slots), "| window violations:", bad)
gains = [(8.333, 8.8167 + TM, 0.6), (8.8167 + TM, 11.7833 + TM, 0.85), (22.226 + TM, 23.7167 + TM, 0.5), (23.7167 + TM, 26.33 + TM, 0.7),
         (33.2167 + TM, 35.65 + TM, 0.5), (47.5667 + TM + 0.9, 60, 0.4)]
E = {"fps": 60, "size": [1920, 1080], "duration": round(MUS_END + TM, 3), "sources": srcs,
     "intro": {"file": f"{ROOT}/build/v5/intro.mp4", "frames": 500},
     "phrases": [round(x + TM + 1 / 60, 4) for x in LAND], "break": round(MUS_END + TM + 5, 3),
     "sections": [{"from": a, "to": b, "gain": gg} for a, b, gg in gains], "slots": slots,
     "cues": {"accents": [round(t + TM, 4) for t, s in CUES if s >= 0.55 and t > 8.8], "melody_turns": [], "extra_landings": [],
              "disable": ["shakes", "flares"]},
     "bursts": [{"t": 11.7833 + TM + 1 / 60, "dur": 0.9, "kind": "cross", "center": [0.5, 0.45], "color": [60, 190, 255]},
                {"t": 35.65 + TM + 1 / 60, "dur": 1.1, "kind": "cross", "center": [0.5, 0.42], "color": [200, 235, 255]},
                {"t": 38.6167 + TM + 1 / 60, "dur": 0.32, "kind": "radial", "center": [0.5, 0.42], "color": [40, 40, 230]},
                {"t": 44.5833 + TM + 1 / 60, "dur": 0.32, "kind": "radial", "center": [0.5, 0.4], "color": [40, 40, 230]},
                {"t": 41.60 + TM + 1 / 60, "dur": 0.35, "kind": "radial", "center": [0.5, 0.45], "color": [60, 190, 255]},
                {"t": 47.5667 + TM + 1 / 60, "dur": 1.3, "kind": "cross", "center": [0.5, 0.3], "color": [200, 235, 255]}],
     "texture": {"grain": 0.4, "dust": False, "bloom": 0.3, "vignette": 1.0},
     "sfx": False, "motion": "v2", "motion_family": "euphoric"}
json.dump(E, open(f"{ROOT}/work/edl_v5.json", "w"), indent=1)
# ---- map in edit time; bass envelope rebuilt from the cues so springs/attacks/vignette follow the same cues
m = json.load(open(f"{ROOT}/map/music_map.json")); sh = lambda v: round(v + TM, 4)
m2 = dict(m); m2.update(duration=E["duration"], beat=ST * 4, bar=ST * 16, downbeat=sh(G0), feel="backbeat", candidate_drop=sh(35.65))
m2["beats"] = [sh(g(n)) for n in range(-15 * 4, 300, 4) if 0 <= g(n) < MUS_END]
m2["downbeats"] = [sh(g(n)) for n in range(-16, 300, 16) if 0 <= g(n) < MUS_END]
m2["turnaround_rolls"] = [{"start": sh(r[0] + 1 / 60), "kicks": [sh(x + 1 / 60) for x in r], "turnaround": True} for r in ROLLS]
for key in ("kick_rolls", "snare_roll_beats", "hat_rolls"): m2[key] = []
m2["kicks"] = [sh(t) for t, s in CUES]; m2["snares"] = []; m2["bass_notes"] = []
m2["melody_onsets"] = [sh(t) for t, s in CUES if s >= 0.35]
os.makedirs(f"{ROOT}/map_e5", exist_ok=True); json.dump(m2, open(f"{ROOT}/map_e5/music_map.json", "w"))
ev = np.load(f"{ROOT}/map/envelopes.npz"); dt = ev["t"][1] - ev["t"][0]; npre = int(round(TM / dt))
tt = np.concatenate([np.arange(npre) * dt, ev["t"] + TM]); out = {"t": tt}
for key in ev.files:
    if key != "t": out[key] = np.concatenate([np.zeros(npre), ev[key]])
cue_env = np.zeros_like(tt)
for t, s in CUES:
    if t < 5.8: continue
    amp = 1.1 if s >= 1.6 else 0.75 if s >= 0.55 else 0.0
    if amp: cue_env = np.maximum(cue_env, amp * np.exp(-np.clip(tt - (t + TM), 0, None) / 0.12) * (tt >= t + TM))
out["sub"] = cue_env; out["b808"] = cue_env * 0.9
np.savez(f"{ROOT}/map_e5/envelopes.npz", **out)
json.dump({"G0": G0, "ST": ST, "LAND": LAND, "ROLLS": ROLLS, "cuts": [s[0] for s in SL]}, open(f"{ROOT}/map/v5_plan.json", "w"))
print("duration", E["duration"])
