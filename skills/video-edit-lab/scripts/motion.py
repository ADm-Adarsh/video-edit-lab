#!/usr/bin/env python3
"""motion.py - Video Edit Lab motion engine (v1.4.0): speed/value graphs for the camera, transitions and time remaps.

Why: transitions read flat when every move uses one symmetric curve, the camera resets at each cut and nothing winds up
into the cut. Here a cut is ONE speed spike across two clips (suction out of A -> peak on the cut -> snap-and-glide into B),
with the exit and entry velocities matched frame-exactly, curves shaped by the music's attack/decay, blur from real speed.

Library (import motion):
  curve(spec)                   -> f(u) 0..1 (name in presets/curves.json, [x1,y1,x2,y2] bezier, or "smooth" = old smoothstep)
  audio_shape(env_t, env_v, t)  -> {"attack_s","decay_s","in":handles,"fi":settle frames} from a 1 ms-ish envelope
  Rig(NF, fps, W, H)            -> per-frame camera tracks: drift(), move(), bridge(), hit(); matrix(n); apply(img, n); speed()
  ramp(D, src_fps, avail_s, hit_u)  -> eased 3-phase velocity knots for an edl slot "speed" (None for < 48 fps sources)
  plan(edl, env, family)        -> Graph Definitions per cut (written into edl slots as "bridge"; you only override)
CLI:
  python3 -I motion.py plan edl.json --map map/ [--profile style_profile.json] --out edl_motion.json
  python3 -I motion.py check render.mp4 --edl edl.json [--out dir]   # motion report: stillness, pre-cut wind-up, peak-on-cut, speed graph
  python3 -I motion.py curves out.png                                   # plot every preset curve (value + speed)
edl keys used by render_edit.py when top-level "motion":"v2":
  slot "bridge":{"kind":"push|zoom|whip|swing|spin|punch|none","dir":[1,0],"fo":7,"fi":9,"amp":0.22,"out":"suction","in":"razor_snap","yaw":9}
  slot "cam":{"z":[1.06,1.10],"r":[0,0],"x":[0,0],"y":[0,0],"yaw":[0,0],"pitch":[0,0],"ease":"sine_drift","wob":3}
  slot "hits":[[t, amp, "recoil"]] ; slot "ramp":{"hit":t,"fast":3.5,"lock":0.32,"end":0.85,"chain":false}
"""
import json, os, sys, numpy as np, cv2

HERE = os.path.dirname(os.path.abspath(__file__))
_P = json.load(open(os.path.join(HERE, "..", "presets", "curves.json")))
CURVES, AC, BLUR, FAM = _P["curves"], _P["audio_coupling"], _P["blur"], _P["families"]

# ---------------------------------------------------------------- curves
def bezier(x1, y1, x2, y2):
    """CSS/AE cubic-bezier as a vectorised value function u(0..1) -> v."""
    def bx(t): return 3 * x1 * t * (1 - t) ** 2 + 3 * x2 * t ** 2 * (1 - t) + t ** 3
    def by(t): return 3 * y1 * t * (1 - t) ** 2 + 3 * y2 * t ** 2 * (1 - t) + t ** 3
    def f(u):
        u = np.clip(np.asarray(u, np.float64), 0, 1); lo = np.zeros_like(u); hi = np.ones_like(u)
        for _ in range(40):                                   # bisection: robust for steep handles
            mid = (lo + hi) / 2; m = bx(mid) < u; lo = np.where(m, mid, lo); hi = np.where(m, hi, mid)
        r = by((lo + hi) / 2); return float(r) if r.ndim == 0 else r
    return f

def curve(spec):
    if callable(spec): return spec
    if spec in (None, "smooth"): return lambda u: (lambda k: k * k * (3 - 2 * k))(np.clip(u, 0, 1))
    h = CURVES[spec] if isinstance(spec, str) else spec
    return bezier(*h)

def frame_vel(f, F, end):
    """per-frame step of f at the start (end=False) or end (end=True) of an F-frame move: used to match velocities."""
    return float(f(1.0) - f(1 - 1 / F)) if end else float(f(1 / F) - f(0.0))

# ---------------------------------------------------------------- audio coupling
def audio_shape(et, ev, t, fps=60):
    """attack = local min (<=150 ms before) -> peak (<=120 ms after); decay = peak -> -12 dB (<=1.5 s). Returns curve + settle."""
    et = np.asarray(et); ev = np.asarray(ev)
    i0 = np.searchsorted(et, t - 0.15); i1 = np.searchsorted(et, t + 0.12)
    if i1 - i0 < 3: return {"attack_s": None, "decay_s": None, "in": AC["soft_curve"], "fi": 12}
    ip = i0 + int(np.argmax(ev[i0:i1])); im = i0 + int(np.argmin(ev[i0:ip + 1])); pk = ev[ip]
    attack = float(et[ip] - et[im])
    j = np.searchsorted(et, et[ip] + 1.5); tail = np.where(ev[ip:j] < pk * 0.25)[0]
    decay = float(et[ip + tail[0]] - et[ip]) if len(tail) else 1.5
    a = float(np.clip((AC["soft_attack_s"] - attack) / (AC["soft_attack_s"] - AC["sharp_attack_s"]), 0, 1))
    hs, hf = np.array(CURVES[AC["sharp_curve"]]), np.array(CURVES[AC["soft_curve"]])
    hand = (hf + (hs - hf) * a).round(3).tolist()
    if decay > 0.6 and a < 0.3: hand = CURVES[AC["swell_curve"]]
    fi = int(np.clip(decay * fps * AC["settle_per_decay_s"], AC["settle_frames_min"], AC["settle_frames_max"]))
    return {"attack_s": round(attack, 4), "decay_s": round(decay, 3), "in": hand, "fi": fi}

# ---------------------------------------------------------------- camera rig
class Rig:
    """Additive per-frame camera tracks. Z = zoom (multiplicative, stored as log), R roll deg, X/Y px at 1080p, YAW/PITCH deg."""
    KEYS = ("Z", "R", "X", "Y", "YAW", "PITCH")
    def __init__(s, NF, fps=60, W=1920, H=1080):
        s.NF, s.fps, s.W, s.H, s.SC = NF, fps, W, H, W / 1920.0
        s.t = {k: np.zeros(NF) for k in s.KEYS}; s.cx = np.full(NF, 0.5); s.cy = np.full(NF, 0.5); s.cuts = []
    def _add(s, k, n0, vals):
        n0 = int(n0); a = max(n0, 0); b = min(n0 + len(vals), s.NF)
        if b > a: s.t[k][a:b] += np.asarray(vals)[a - n0:b - n0]
    def drift(s, n0, n1, zoom=0.03, px=3.0, seed=0, ease="sine_drift", rot=0.12):
        """never fully still: eased push over the slot + slow two-frequency wobble (cap from learnings: <= ~4%)."""
        L = max(int(n1 - n0), 1); u = np.arange(L) / max(L - 1, 1); e = curve(ease)(u); tau = np.arange(L) / s.fps
        s._add("Z", n0, np.log1p(min(zoom, 0.04)) * e)
        s._add("X", n0, px * np.sin(tau * 1.7 + seed * 0.37)); s._add("Y", n0, px * 0.7 * np.sin(tau * 1.3 + 1.1 + seed * 0.21))
        s._add("R", n0, rot * np.sin(tau * 1.1 + seed))
    def move(s, n0, n1, cam):
        """keyframed slot move (YUTA-style cam dict) on a named curve."""
        L = max(int(n1 - n0), 1); u = np.arange(L) / max(L - 1, 1); e = curve(cam.get("ease", "sine_drift"))(u)
        for key, k in (("z", "Z"), ("r", "R"), ("x", "X"), ("y", "Y"), ("yaw", "YAW"), ("pitch", "PITCH")):
            if key in cam:
                a, b = cam[key]; v = a + (b - a) * e
                s._add(k, n0, np.log(np.maximum(v, 1e-3)) if k == "Z" else v)
        if "cx" in cam: s.cx[int(n0):int(n1)] = cam["cx"]
        if "cy" in cam: s.cy[int(n0):int(n1)] = cam["cy"]
    def bridge(s, n_cut, kind="push", dir=(1, 0), fo=7, fi=9, amp=0.22, out="suction", inn="snap_glide", yaw=8.0):
        """ONE speed spike across the cut. Outgoing: 0 -> +A on `out` (suction); incoming: -B -> 0 on `inn` (snap-glide),
        B chosen so the last outgoing step equals the first incoming step (velocity match). Returns the Graph Definition."""
        if kind in (None, "none"): return None
        fo, fi = max(int(fo), 2), max(int(fi), 2); fO, fI = curve(out), curve(inn)
        uo = (np.arange(fo) + 1) / fo; ui = np.arange(fi) / fi
        vo, vi = frame_vel(fO, fo, True), frame_vel(fI, fi, False)
        ratio = float(np.clip(vo / max(vi, 1e-6), 0.25, 4.0))         # incoming amplitude per unit outgoing amplitude
        dx, dy = np.array(dir, float) / (np.hypot(*dir) or 1)
        po, pi = fO(uo), -(1 - fI(ui)) * ratio                        # outgoing 0..1, incoming -ratio..0 (same direction of travel)
        A = amp
        if kind in ("push", "whip"):
            px = A * s.W / s.SC * (2.2 if kind == "whip" else 1.0)
            for k_, comp in (("X", dx), ("Y", dy)):
                s._add(k_, n_cut - fo, px * comp * po); s._add(k_, n_cut, px * comp * pi)
            yw = yaw * (1.6 if kind == "whip" else 1.0)
            s._add("YAW", n_cut - fo, yw * dx * po); s._add("YAW", n_cut, yw * dx * pi)
            s._add("PITCH", n_cut - fo, -yw * 0.6 * dy * po); s._add("PITCH", n_cut, -yw * 0.6 * dy * pi)
        elif kind == "zoom":                                          # zoom-through: push in on A, B arrives from wider (mirrored edges, >= 0.75)
            z = np.log1p(A * 1.6); pi = np.maximum(pi, np.log(0.75) / z)
            s._add("Z", n_cut - fo, z * po); s._add("Z", n_cut, z * pi)
        elif kind == "punch":                                         # zoom in on A, B lands zoomed in and glides back out (drop release)
            z = np.log1p(A * 1.6)
            s._add("Z", n_cut - fo, z * po); s._add("Z", n_cut, z * (1 - fI(ui)))
        elif kind == "swing":                                         # perspective swing (yaw) carried across the cut
            s._add("YAW", n_cut - fo, yaw * 2.2 * dx * po); s._add("YAW", n_cut, yaw * 2.2 * dx * pi)
            s._add("X", n_cut - fo, 0.08 * s.W / s.SC * dx * po); s._add("X", n_cut, 0.08 * s.W / s.SC * dx * pi)
        elif kind == "spin":
            deg = 70 * A / 0.22 * (1 if dx >= 0 else -1)
            s._add("R", n_cut - fo, deg * po); s._add("R", n_cut, deg * pi)
            s._add("Z", n_cut - fo, np.log1p(0.12) * np.sin(np.pi * po)); s._add("Z", n_cut, np.log1p(0.12) * np.sin(np.pi * -pi / ratio))
        g = {"cut_frame": int(n_cut), "kind": kind, "dir": [round(float(dx), 2), round(float(dy), 2)], "out": out, "in": inn, "fo": fo, "fi": fi,
             "amp": amp, "velocity_match": round(ratio, 3)}
        s.cuts.append(g); return g
    def hit(s, n, amp=0.07, shape="recoil", frames=14, kind="Z"):
        """in-slot impact: value rises on `shape` (recoil overshoots past target and snaps back) then releases."""
        L = int(frames); u = np.arange(L) / max(L - 1, 1)
        v = curve(shape)(np.minimum(u / 0.3, 1)) * (1 - curve("sine_drift")(np.clip((u - 0.3) / 0.7, 0, 1)))
        s._add(kind, n, (np.log1p(amp) if kind == "Z" else amp) * v)
    def bass(s, bass_env, gain=None):
        """continuous sub-bass breathing: Scale += 0.04 * E_bass^2 (on top of the base curves)."""
        g = AC["bass_scale_gain"] if gain is None else gain; e = np.clip(np.asarray(bass_env)[:s.NF], 0, 1.2)
        s.t["Z"][:len(e)] += np.log1p(g * e ** 2)
    def lagged(s, k, frames=1.5):
        """follow-through: the track delayed by `frames` (rotation lags position; text/overlays lag the camera)."""
        x = np.arange(s.NF, dtype=np.float64); return np.interp(x - frames, x, s.t[k])
    def matrix(s, n, z0=1.0, extra=None):
        """3x3 homography for frame n (zoom about cx/cy, roll, pan, yaw/pitch perspective swing). extra: dict of offsets."""
        ex = extra or {}; Z = z0 * np.exp(s.t["Z"][n] + ex.get("Z", 0)); R = s.lagged("R")[n] + ex.get("R", 0)
        X = (s.t["X"][n] + ex.get("X", 0)) * s.SC; Y = (s.t["Y"][n] + ex.get("Y", 0)) * s.SC
        yaw, pit = np.radians(s.t["YAW"][n] + ex.get("YAW", 0)), np.radians(s.t["PITCH"][n] + ex.get("PITCH", 0))
        W, H = s.W, s.H; cx, cy = s.cx[n] * W, s.cy[n] * H; f = 1.6 * W
        K = np.array([[f, 0, W / 2], [0, f, H / 2], [0, 0, 1.0]])
        Ry = np.array([[np.cos(yaw), 0, np.sin(yaw)], [0, 1, 0], [-np.sin(yaw), 0, np.cos(yaw)]])
        Rx = np.array([[1, 0, 0], [0, np.cos(pit), -np.sin(pit)], [0, np.sin(pit), np.cos(pit)]])
        P = K @ Ry @ Rx @ np.linalg.inv(K)
        c = P @ np.array([W / 2, H / 2, 1.0]); c = c[:2] / c[2]                       # keep the frame centred after the swing
        P = np.array([[1, 0, W / 2 - c[0]], [0, 1, H / 2 - c[1]], [0, 0, 1.0]]) @ P
        persp_zoom = 1 + 0.9 * (abs(np.sin(yaw)) + abs(np.sin(pit)))                 # hide the far edge during swings
        persp_zoom *= min(1 + 2 * abs(X) / W + 2 * abs(Y) / H, 1.3)                   # headroom while displaced: no mirrored doubles
        A = cv2.getRotationMatrix2D((cx, cy), R, Z * persp_zoom); A = np.vstack([A, [0, 0, 1]]); A[0, 2] += X; A[1, 2] += Y
        return A @ P
    def speed(s):
        """per-frame image-space speed (px/frame at 1080p) of 5 probe points + direction; used for blur and the report."""
        W, H = s.W, s.H; pts = np.array([[W / 2, H / 2], [W * .2, H * .2], [W * .8, H * .2], [W * .2, H * .8], [W * .8, H * .8]], float)
        P = np.hstack([pts, np.ones((5, 1))]); prev = None; v = np.zeros(s.NF); ang = np.zeros(s.NF); zr = np.zeros(s.NF)
        for n in range(s.NF):
            q = (s.matrix(n) @ P.T).T; q = q[:, :2] / q[:, 2:3]
            if prev is not None:
                d = q - prev; v[n] = np.linalg.norm(d, axis=1).mean() / s.SC; m = d[0]; ang[n] = np.degrees(np.arctan2(m[1], m[0]))
                zr[n] = abs(np.log(np.linalg.norm(q[4] - q[1]) / max(np.linalg.norm(prev[4] - prev[1]), 1e-6)))
            prev = q
        for g in s.cuts:                                   # the jump ON the cut frame is the seam, not camera motion
            c = g["cut_frame"]
            if 0 < c < s.NF - 1: v[c] = (v[c - 1] + v[c + 1]) / 2; zr[c] = (zr[c - 1] + zr[c + 1]) / 2; ang[c] = ang[c - 1]
        return v, ang, zr
    def apply(s, img, n, z0=1.0, blur=True, spd=None):
        """warp img with the frame's camera; motion blur from real speed (learned caps: > 7 px, 0.8 x v, <= 32 px at 1080p)."""
        M = s.matrix(n, z0); out = cv2.warpPerspective(img, M, (s.W, s.H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT101)
        if blur and spd is not None:
            v, ang, zr = spd; vt = v[n]
            inb = any(g["cut_frame"] - g["fo"] <= n < g["cut_frame"] + g["fi"] for g in s.cuts)
            L = min(vt * BLUR["bridge_gain"], BLUR["bridge_max_px"]) if inb else min(vt * BLUR["gain"], BLUR["max_px"])
            if vt > BLUR["min_px"]: out = _dir_blur(out, L * s.SC, ang[n])
            if zr[n] > 0.012: out = _zoom_blur(out, min(zr[n] * 2.5, 0.05))
        return out
    def save(s, path): np.savez_compressed(path, **s.t, cx=s.cx, cy=s.cy, cuts=json.dumps(s.cuts), fps=s.fps)

def _line_kernel(L, ang):
    L = max(int(L), 1); k = np.zeros((L, L), np.float32); c = (L - 1) / 2; dx, dy = np.cos(np.radians(ang)), np.sin(np.radians(ang))
    for i in range(L): x, y = int(round(c + (i - c) * dx)), int(round(c + (i - c) * dy)); k[min(max(y, 0), L - 1), min(max(x, 0), L - 1)] = 1
    return k / max(k.sum(), 1)
def _dir_blur(img, L, ang):
    H, W = img.shape[:2]; h = cv2.resize(img, (W // 2, H // 2)); h = cv2.filter2D(h, -1, _line_kernel(L / 2, ang), borderType=cv2.BORDER_REFLECT)
    return cv2.resize(h, (W, H))
def _zoom_blur(img, amount, steps=5):
    H, W = img.shape[:2]; h = cv2.resize(img, (W // 2, H // 2)).astype(np.float32); acc = np.zeros_like(h)
    for z in np.linspace(1, 1 + amount, steps):
        acc += cv2.warpAffine(h, np.float32([[z, 0, W / 4 - z * W / 4], [0, z, H / 4 - z * H / 4]]), (W // 2, H // 2), borderMode=cv2.BORDER_REFLECT101)
    return np.clip(cv2.resize(acc / steps, (W, H)), 0, 255).astype(np.uint8)

# ---------------------------------------------------------------- velocity (Twixtor-style) ramps
def ramp(D, src_fps, avail_s, hit_u=0.22, fast=3.5, lock=0.32, end=0.85, chain=False, fps=60, n=48):
    """3-phase beat-anchored speed curve as dense edl knots [[u,speed],...]: fast ramp-in -> lock on the hit (2-3 frames)
    -> eased drift up to `end` (or back to 3.5x in the last 6 frames if `chain`). Scaled so the source never runs out
    (integral of speed x D <= avail_s). None for sources below 48 fps: slow phases judder and flow blending smears action
    (learnings) - use the camera graph instead."""
    if src_fps < 48: return None
    drop = 3 / max(D * fps, 1)
    def build(fa, ea):
        u = np.linspace(0, 1, n); sp = np.empty(n)
        for i, x in enumerate(u):
            if x < hit_u - drop: sp[i] = 1 + (fa - 1) * curve("expo_in")(x / max(hit_u - drop, 1e-6)) if hit_u > drop else fa
            elif x < hit_u: sp[i] = fa + (lock - fa) * curve("expo_out")((x - (hit_u - drop)) / drop)
            else: sp[i] = lock + (ea - lock) * curve("sine_drift")((x - hit_u) / max(1 - hit_u, 1e-6))
        if chain:
            tail = 6 / max(D * fps, 1); m = u > 1 - tail; sp[m] = sp[m] + (3.5 - sp[m]) * curve("expo_in")((u[m] - (1 - tail)) / tail)
        return u, sp
    fa, ea = fast, end
    for _ in range(30):
        u, sp = build(fa, ea); used = float(np.trapezoid(sp, u) * D) if hasattr(np, "trapezoid") else float(np.trapz(sp, u) * D)
        if used <= avail_s: break
        fa = max(1.0, fa * 0.9); ea = max(lock, ea * 0.95)
    return {"speed": [[round(float(a), 4), round(float(b), 3)] for a, b in zip(u, sp)], "source_s": round(used, 3),
            "fits": used <= avail_s, "fast": round(fa, 2), "end": round(ea, 2)}

# ---------------------------------------------------------------- planning (Graph Definitions)
def _env(map_dir):
    p = os.path.join(map_dir, "envelopes.npz")
    if not os.path.exists(p): return None
    e = np.load(p); k = "rms" if "rms" in e.files else [x for x in e.files if x != "t"][0]; return e["t"], e[k], e
def plan(E, envs=None, family="aggressive", profile=None, fps=60, landings=()):
    """fill missing slot 'bridge' entries from the family defaults + the music's attack/decay at each cut.
    Phrase landings / drops get a 'punch' (land zoomed in, glide out) so the hit is never delayed (learnings 2026-11-22)."""
    fam = dict(FAM.get(family, FAM["aggressive"])); fam.update((profile or {}).get("motion", {}))
    S = sorted(E["slots"], key=lambda s: s["t"]); defs = []
    for i in range(1, len(S)):
        s, p = S[i], S[i - 1]
        if "bridge" in s: defs.append(dict(s["bridge"], t=s["t"], source="edl")); continue
        if s.get("src") == "black" or p.get("src") == "black":                   # lesson: no two-shot move out of/into black
            s["bridge"] = {"kind": "none", "why": "black slot: land with a hard cut + punch"}; defs.append(dict(s["bridge"], t=s["t"])); continue
        shape = audio_shape(envs[0], envs[1], s["t"], fps) if envs else {"in": fam["in"], "fi": fam["fi"], "attack_s": None, "decay_s": None}
        vec = s.get("vector") or p.get("vector") or [1 if i % 2 else -1, 0]
        land = any(abs(s["t"] - L) < 0.06 for L in (landings or E.get("phrases", [])))
        kind = s.get("bridge_kind") or ("punch" if land else fam["bridge"])
        b = {"kind": kind, "dir": vec, "fo": fam["fo"], "fi": int(np.clip(shape["fi"], 6, 48)) if envs else fam["fi"], "amp": fam["amp"],
             "out": fam["out"], "in": shape["in"], "yaw": fam["yaw"],
             "why": f"attack {shape['attack_s']} s -> handles {shape['in']}; decay {shape['decay_s']} s -> settle {shape['fi']} f"}
        s["bridge"] = b; defs.append(dict(b, t=s["t"]))
    E["slots"] = S; return defs

# ---------------------------------------------------------------- report (works on any render, old or new)
def check(video, cuts_s=None, out_dir=None, fps=60):
    """measure the finished render: stillness, camera speed graph (phase correlation), wind-up before cuts, peak on cut, frozen runs."""
    import subprocess
    w, h = 320, 180
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", video, "-vf", f"scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
    a = np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(np.float32); N = len(a)
    win = cv2.createHanningWindow((w, h), cv2.CV_32F); v = np.full(N, np.nan); d = np.zeros(N)
    for i in range(1, N):
        d[i] = np.abs(a[i] - a[i - 1]).mean(); (dx, dy), r = cv2.phaseCorrelate(a[i - 1], a[i], win)
        if r > 0.15: v[i] = np.hypot(dx, dy) * 1920 / w
    rep = {"frames": N, "stillness_ratio": round(float((d[1:] < 1.0).mean()), 3), "median_cam_px": round(float(np.nanmedian(v)), 2)}
    runs, run = [], 0
    for i in range(1, N):
        if d[i] < 0.25: run += 1
        else:
            if run >= 3: runs.append([round((i - run) / fps, 2), run])
            run = 0
    rep["frozen_runs"] = runs[:20]
    if cuts_s:
        cuts = [int(round(t * fps)) for t in cuts_s]
        prof = [float(np.nanmean([v[c + o] for c in cuts if 0 < c + o < N])) if o else float("nan") for o in range(-10, 11)]
        rep["speed_around_cuts"] = [None if np.isnan(x) else round(x, 1) for x in prof]
        pre = np.nanmean(prof[7:10]); base = np.nanmedian(v)
        rep["windup_ratio"] = round(float(pre / max(base, 1e-3)), 2)       # >~4 = the camera accelerates into cuts
        rep["peak_offset_frames"] = int(np.nanargmax(prof) - 10)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True); json.dump(rep, open(os.path.join(out_dir, "motion_report.json"), "w"), indent=1)
        try:
            import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
            fig, ax = plt.subplots(figsize=(14, 3)); tt = np.arange(N) / fps
            ax.plot(tt, np.nan_to_num(v), lw=0.8, color="#3b82f6", label="camera speed px/frame")
            ax.plot(tt, d * 4, lw=0.5, color="#9ca3af", label="picture change x4")
            for t in (cuts_s or []): ax.axvline(t, color="#ef4444", lw=0.4, alpha=0.6)
            ax.set_ylim(0, np.nanpercentile(v, 99) * 1.2 + 1); ax.set_xlabel("s"); ax.legend(loc="upper right", fontsize=7); fig.tight_layout()
            fig.savefig(os.path.join(out_dir, "speed_graph.png"), dpi=110); plt.close(fig)
        except Exception as ex: rep["graph_error"] = str(ex)
    return rep

def plot_curves(path):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    names = list(CURVES); fig, axs = plt.subplots(2, len(names), figsize=(2.0 * len(names), 4)); u = np.linspace(0, 1, 400)
    for i, nm in enumerate(names):
        y = curve(nm)(u); axs[0, i].plot(u, y); axs[0, i].set_title(nm, fontsize=7); axs[1, i].plot(u[1:], np.diff(y) * 400, color="#ef4444")
        for a in axs[:, i]: a.tick_params(labelsize=5)
    axs[0, 0].set_ylabel("value"); axs[1, 0].set_ylabel("speed"); fig.tight_layout(); fig.savefig(path, dpi=110)

if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["plan", "check", "curves"]); ap.add_argument("path")
    ap.add_argument("--map"); ap.add_argument("--profile"); ap.add_argument("--out"); ap.add_argument("--edl"); ap.add_argument("--family")
    A = ap.parse_args()
    if A.cmd == "curves": plot_curves(A.path); print("wrote", A.path)
    elif A.cmd == "plan":
        E = json.load(open(A.path)); prof = json.load(open(A.profile)) if A.profile else {}
        fam = A.family or prof.get("motion_family") or E.get("motion_family") or "aggressive"
        env = _env(A.map) if A.map else None
        defs = plan(E, env[:2] if env else None, fam, prof); E["motion"] = "v2"; E.setdefault("motion_family", fam)
        out = A.out or A.path.replace(".json", "_motion.json"); json.dump(E, open(out, "w"), indent=1)
        kinds = {}; [kinds.__setitem__(d.get("kind"), kinds.get(d.get("kind"), 0) + 1) for d in defs]
        print(f"family {fam}: {len(defs)} cuts planned {kinds} -> {out}")
    else:
        cuts = [s["t"] for s in sorted(json.load(open(A.edl))["slots"], key=lambda s: s["t"])[1:]] if A.edl else None
        try:                                                         # v1.9.0: real fps of the checked video (was 60 for every file)
            import subprocess as _sp; _r = _sp.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate", "-of", "csv=p=0", A.path], capture_output=True, text=True).stdout.strip().split("/")
            _fps = float(_r[0]) / float(_r[1] if len(_r) > 1 else 1); _fps = _fps if 1 < _fps < 241 else 60
        except Exception: _fps = 60
        r = check(A.path, cuts, A.out, fps=_fps)
        print(json.dumps({k: r[k] for k in r if k not in ("frozen_runs",)}), "| frozen runs:", len(r["frozen_runs"]))
