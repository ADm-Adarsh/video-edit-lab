#!/usr/bin/env python3
"""Check (and optionally search) an edit window: must sit inside one clip with margin and be continuous.
import: from window_check import load, check, best_window"""
import json, numpy as np
def load(seg_dir,name):
    J=json.load(open(f"{seg_dir}/{name}_clips.json")); CC=np.load(f"{seg_dir}/{name}_cc.npy"); return J,CC
def check(J,CC,t0,L,margin=0.05,cmin=0.5,lmax=35):
    fps=J['fps']; c=[x for x in J['clips'] if x['s']<=t0<x['e']]
    if not c: return False,"outside video"
    c=c[0]
    if t0<c['s']+margin or t0+L>c['e']-margin: return False,f"crosses or touches cut (clip #{c['id']} {c['s']:.2f}-{c['e']:.2f})"
    f0=int(np.floor(t0*fps)); f1=int(np.ceil((t0+L)*fps))+1; seg=CC[f0+1:f1]
    if len(seg) and (seg[:,0].min()<cmin or seg[:,1].max()>lmax): return False,f"jumpy (min cc {seg[:,0].min():.2f}, max layout {seg[:,1].max():.0f})"
    return True,f"ok clip #{c['id']}"
def best_window(J,CC,clip_id,L,motion=None,margin=0.05):
    """smoothest-continuity window of length L inside a clip; prefer high motion if motion array given"""
    c=J['clips'][clip_id]; fps=J['fps']; best=None
    for t in np.arange(c['s']+margin,c['e']-margin-L+1e-6,1/fps):
        ok,_=check(J,CC,t,L,margin)
        if not ok: continue
        sc=float(motion[int(t*fps):int((t+L)*fps)].mean()) if motion is not None else -t
        if best is None or sc>best[0]: best=(sc,round(float(t),4))
    return best[1] if best else None
