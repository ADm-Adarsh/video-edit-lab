#!/usr/bin/env python3
"""Clip profile for the creative brief: camera language, motion vectors, light and colour per clip,
so shots are chosen and joined for what they ARE (movement, direction, key, mood), not by habit.

Usage: python3 clip_profile.py video.mp4 [--clips seg/<name>_clips.json] --out prof/ [--min-dur 0.4] [--step 2]
  --clips  segment_clips.py output (recommended). Without it the whole file is one clip.
  --step   analyse every Nth frame (default auto, ~15 per second)
Outputs: prof/<name>_profile.json, prof/<name>_profile.md (table), prof/<name>_vectors.jpg (mid frames
with the subject vector arrow, camera move and key/colour tags, for checking by eye).

Per clip: camera move (static / pan / tilt / push-in / pull-out / roll / handheld) from a similarity
fit of the optical-flow field; subject motion (flow left after removing the camera) with its screen
direction (L->R, R->L, up, down); speed class; light key (high/low/mid), contrast, saturation, main
hues, warm/cool; sharpness and punch-in headroom; letterbox; in-clip flashes; suggested uses.
NOT measured (tag by eye from the sheet): shot size (ECU/CU/MS/WS), angle (low/high/Dutch), who is in
it, emotion, story beat. Numbers find movement and light; eyes find meaning."""
import argparse, json, os, subprocess, numpy as np, cv2

ap = argparse.ArgumentParser(); ap.add_argument("video"); ap.add_argument("--clips", default=None)
ap.add_argument("--out", default="prof"); ap.add_argument("--min-dur", type=float, default=0.4); ap.add_argument("--step", type=int, default=0)
a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
name = os.path.splitext(os.path.basename(a.video))[0][:24].replace(" ", "_")
fps = eval(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate", "-of", "csv=p=0", a.video], capture_output=True, text=True).stdout.strip())
a.step = a.step or max(1, round(fps / 15))   # auto: ~15 analysed frames per second
if a.clips: CL = [c for c in json.load(open(a.clips))["clips"] if c["dur"] >= a.min_dur]
else: CL = None
W, H = 320, 180
p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", a.video, "-vf", f"scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST)
gy, gx = np.mgrid[8:H - 8:12, 8:W - 8:12]; pts = np.stack([gx.ravel(), gy.ravel()], 1).astype(np.float32)
HUES = [(0, 'red'), (15, 'orange'), (30, 'yellow'), (45, 'green'), (80, 'cyan'), (100, 'blue'), (130, 'purple'), (155, 'magenta'), (172, 'red')]
def hue_name(h):
    n = 'red'
    for lo, nm in HUES:
        if h >= lo: n = nm
    return n
per = {}          # frame index -> measures
mids = {}         # clip id -> mid thumbnail
want_mid = {}
if CL:
    for c in CL: want_mid[(c['f0'] + c['f1']) // 2] = c['id']
i = 0; prevg = None
while True:
    b = p.stdout.read(W * H * 3)
    if len(b) < W * H * 3: break
    fr = np.frombuffer(b, np.uint8).reshape(H, W, 3)
    if i in want_mid: mids[want_mid[i]] = fr.copy()
    if i % a.step == 0:
        g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
        hsv = cv2.cvtColor(fr, cv2.COLOR_BGR2HSV)
        rows = g.mean(1); top = int(np.argmax(rows > 8)) if (rows > 8).any() else 0; bot = int(np.argmax(rows[::-1] > 8)) if (rows > 8).any() else 0
        core = slice(top, H - bot if bot else H)
        gc = g[core]; hc = hsv[core]
        m = dict(luma=float(gc.mean()), contrast=float(gc.std()), sat=float(hc[..., 1].mean()), sharp=float(cv2.Laplacian(gc, cv2.CV_32F).var()),
                 bars=(top + bot) / H)
        sm = hc[..., 1] > 90
        if sm.mean() > 0.04:
            hh = np.bincount(hc[..., 0][sm].ravel() // 5, minlength=36); m['hues'] = hh
        if prevg is not None:
            fl = dis.calc(prevg, g, None)
            v = fl[pts[:, 1].astype(int), pts[:, 0].astype(int)]
            ok = np.isfinite(v).all(1)
            M_, inl = cv2.estimateAffinePartial2D(pts[ok], pts[ok] + v[ok], method=cv2.RANSAC, ransacReprojThreshold=1.5)
            if M_ is not None:
                sc = float(np.hypot(M_[0, 0], M_[1, 0])); rot = float(np.degrees(np.arctan2(M_[1, 0], M_[0, 0])))
                pred = pts @ M_[:, :2].T + M_[:, 2]; res = (pts + v) - pred
                rm = np.linalg.norm(res, axis=1); mov = rm > 1.0
                m.update(tx=float(np.median(v[ok][:, 0])),   # scene shift per analysed pair (camera pan proxy)
                         ty=float(np.median(v[ok][:, 1])), scale=sc, rot=rot, inlier=float(inl.mean()) if inl is not None else 0,
                         subj=float(rm.mean()), subj_share=float(mov.mean()),
                         svx=float((res[mov, 0]).sum() / max(mov.sum(), 1)) if mov.any() else 0.0, svy=float((res[mov, 1]).sum() / max(mov.sum(), 1)) if mov.any() else 0.0)
        per[i] = m; prevg = g
    i += 1
n = i
if not CL: CL = [dict(id=0, s=0, e=round(n / fps, 3), dur=round(n / fps, 3), f0=0, f1=n)]; mids[0] = None
eff = fps / a.step   # analysed pairs per second
def classify(ms):
    fl = [m for m in ms if 'scale' in m]
    if len(fl) < 2: return dict(camera='unknown', speed='unknown')
    tx = np.median([m['tx'] for m in fl]) * eff / W; ty = np.median([m['ty'] for m in fl]) * eff / H   # frame widths per second
    zs = np.median([np.log(m['scale']) for m in fl]) * eff; rt = np.median([m['rot'] for m in fl]) * eff
    jit = np.std([m['tx'] for m in fl]) * eff / W + np.std([m['ty'] for m in fl]) * eff / H
    subj = np.median([m['subj'] for m in fl]) * eff / W; share = np.median([m['subj_share'] for m in fl])
    svx = np.mean([m['svx'] for m in fl]); svy = np.mean([m['svy'] for m in fl])
    cam = []
    if abs(zs) > 0.06: cam.append('push-in' if zs > 0 else 'pull-out')
    if abs(tx) > 0.08: cam.append('pan (scene moves ' + ('L->R' if tx > 0 else 'R->L') + ')')
    if abs(ty) > 0.08: cam.append('tilt (scene moves ' + ('down' if ty > 0 else 'up') + ')')
    if abs(rt) > 8: cam.append('roll ' + ('cw' if rt > 0 else 'ccw'))
    if not cam: cam.append('handheld/shaky' if jit > 0.25 else 'static')
    sd = ''
    if share > 0.06 and np.hypot(svx, svy) > 0.4:
        sd = ('L->R' if svx > 0 else 'R->L') if abs(svx) >= abs(svy) else ('down' if svy > 0 else 'up')
    total = subj + abs(tx) + abs(ty) + abs(zs) * 0.5
    speed = 'still' if total < 0.03 else 'slow' if total < 0.12 else 'medium' if total < 0.35 else 'fast'
    return dict(camera=', '.join(cam), pan_wps=round(float(tx), 3), tilt_hps=round(float(ty), 3), zoom_per_s=round(float(zs), 3), roll_dps=round(float(rt), 1),
                shake=round(float(jit), 3), subject_motion=round(float(subj), 3), subject_area=round(float(share), 2), subject_vector=sd or 'none', speed=speed)
out = []
for c in CL:
    ms = [per[k] for k in range(c['f0'], c['f1']) if k in per]
    if not ms: continue
    r = dict(id=c['id'], s=c['s'], e=c['e'], dur=c['dur']); r.update(classify(ms))
    lu = float(np.median([m['luma'] for m in ms])); co = float(np.median([m['contrast'] for m in ms])); sa = float(np.median([m['sat'] for m in ms]))
    sh = float(np.median([m['sharp'] for m in ms])); bars = float(np.median([m['bars'] for m in ms]))
    hh = sum((m['hues'] for m in ms if 'hues' in m), np.zeros(36))
    top = [hue_name(int(k) * 5 + 2) for k in np.argsort(hh)[::-1][:3] if hh[k] > 0.08 * hh.sum()] if hh.sum() else []
    top = list(dict.fromkeys(top))
    warm = float(hh[[0, 1, 2, 3, 4, 5, 34, 35]].sum() / (hh.sum() + 1e-9)) if hh.sum() else 0.5
    lj = np.abs(np.diff([m['luma'] for m in ms])); flashes = int((lj > 35).sum())
    r.update(key='high-key' if lu > 150 else 'low-key' if lu < 70 else 'mid-key', luma=round(lu), contrast=round(co), saturation=round(sa),
             hues=top or ['desaturated'], temperature='warm' if warm > 0.6 else 'cool' if warm < 0.35 else 'mixed', sharpness=round(sh),
             punch_in_max=1.35 if sh > 250 else 1.2 if sh > 80 else 1.08, letterbox=bars > 0.08, flashes=flashes)
    u = []
    if r['speed'] in ('still', 'slow') and 'static' in r['camera']: u.append('hold / text-behind / mask or paper-cut candidate')
    if 'push-in' in r['camera']: u.append('build or emotional push; match into a zoom-through re-land')
    if 'pull-out' in r['camera']: u.append('reveal, phrase end, ending')
    if 'pan' in r['camera'] or r['subject_vector'] in ('L->R', 'R->L'):
        d = r['subject_vector'] if r['subject_vector'] in ('L->R', 'R->L') else ('L->R' if r['pan_wps'] > 0 else 'R->L')
        u.append(f'whip/vector cut: carry {d} into the next shot (or reverse it on a hard hit)')
    if 'roll' in r['camera']: u.append('spin whip in the roll direction')
    if r['speed'] == 'fast': u.append('drops, rolls, hype cuts (avoid masks and text)')
    if 'handheld' in r['camera']: u.append('tension / urgency; stabilise or crop if it fights a calm section')
    if r['key'] == 'high-key': u.append('luma reveal/hide, whiteout, silhouette')
    if r['key'] == 'low-key': u.append('glow fade, neon lines, eye glow, light bursts (lift exposure if crushed)')
    if len(r['hues']) == 1 and r['saturation'] > 90: u.append(f"keep-hue glow fade on {r['hues'][0]}")
    if flashes: u.append('in-clip flash: land a burst/landing on it (check it is not a cut)')
    if r['letterbox']: u.append('crop-fill (no black bars)')
    if r['punch_in_max'] < 1.1: u.append('soft source: avoid punch-ins and heavy zooms')
    r['uses'] = u
    out.append(r)
# relative energy inside this pack: Twixtor/slow-mo packs read "still/slow" in absolute terms, so rank too
en = np.array([r.get('subject_motion', 0) + abs(r.get('pan_wps', 0)) + abs(r.get('tilt_hps', 0)) + 0.5 * abs(r.get('zoom_per_s', 0)) for r in out])
for r, v in zip(out, en): r['motion_rank'] = round(float((en < v).mean()), 2)   # 0 = calmest clip in the pack, 1 = most kinetic
json.dump(dict(video=a.video, fps=fps, frames=n, step=a.step, clips=out, note="shot size, angle, character, emotion and story beat are tagged by eye from the vectors sheet"),
          open(os.path.join(a.out, f"{name}_profile.json"), "w"), indent=1)
md = [f"# Clip profile: {os.path.basename(a.video)} ({len(out)} clips)", "", "Fill the last two columns by eye from the vectors sheet.", "",
      "| id | in-out (s) | camera | subject vector | speed (rank) | key | hues / temp | punch-in max | uses | shot size + angle (eye) | mood / beat (eye) |",
      "|---|---|---|---|---|---|---|---|---|---|---|"]
for r in out:
    md.append(f"| {r['id']} | {r['s']}-{r['e']} | {r['camera']} | {r['subject_vector']} | {r['speed']} ({r['motion_rank']}) | {r['key']} | {', '.join(r['hues'])} / {r['temperature']} | {r['punch_in_max']} | {'; '.join(r['uses'])} |  |  |")
open(os.path.join(a.out, f"{name}_profile.md"), "w").write("\n".join(md) + "\n")
# vectors sheet
tw, th = 240, 135; cols = 6; ims = []
for r in out:
    t = mids.get(r['id'])
    if t is None: continue
    im = cv2.resize(t, (tw, th)); cx, cy = tw // 2, th // 2
    if r['subject_vector'] != 'none':
        dx, dy = {'L->R': (50, 0), 'R->L': (-50, 0), 'down': (0, 35), 'up': (0, -35)}[r['subject_vector']]
        cv2.arrowedLine(im, (cx - dx // 2, cy - dy // 2), (cx + dx // 2, cy + dy // 2), (0, 255, 255), 3, tipLength=0.35)
    lab = [f"#{r['id']} {r['speed']} {r['key']}", r['camera'][:30], ','.join(r['hues'])[:30]]
    for k, s_ in enumerate(lab):
        cv2.putText(im, s_, (4, 14 + 14 * k), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 0), 3, cv2.LINE_AA); cv2.putText(im, s_, (4, 14 + 14 * k), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1, cv2.LINE_AA)
    ims.append(im)
for sidx in range(0, len(ims), 48):
    chunk = ims[sidx:sidx + 48]
    while len(chunk) % cols: chunk.append(np.zeros((th, tw, 3), np.uint8))
    sheet = np.vstack([np.hstack(chunk[k:k + cols]) for k in range(0, len(chunk), cols)])
    cv2.imwrite(os.path.join(a.out, f"{name}_vectors_{sidx // 48}.jpg"), sheet, [cv2.IMWRITE_JPEG_QUALITY, 85])
print("\n".join(md[:4 + min(len(out), 25) + 2]))
