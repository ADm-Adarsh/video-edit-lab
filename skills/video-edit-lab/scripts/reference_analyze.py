#!/usr/bin/env python3
"""Audit a reference edit: picture band, frame rate/holds, events (cuts + 2-3 frame transitions), brightness jumps,
A/V offset, sync of events to audio onsets per band, audio-reactive light check, contact sheets.
Usage: python3 reference_analyze.py edit.mp4 --out refaudit/ [--cues cues.json] [--focus 3.3-4.4,5.3-6.4] [--quick]
v1.9.0 adds (EDIT Reels breakdown method): cut_sync (every visual event vs the measured music hits: on-hit % within
+-2 f, median lead, main cuts vs fills), colour (saturation, brightness, hue histogram), camera (stillness, median
speed), sheet_overview.jpg (one frame every 0.4 s), focus_<a>-<b>.jpg (every frame of a window) and av_plot.png
(spectrogram + cuts + hits + brightness: read vocals, drops and silences you can't hear).
Then LOOK at the contact sheets and keyframes yourself: the numbers find WHEN, your eyes find WHAT (techniques).
Note: av_offset_s is only trustworthy when av_offset_r is clearly above av_r_at_zero (> ~0.1); else assume 0."""
import argparse, json, os, sys, subprocess, numpy as np, cv2, scipy.signal as sg
ap=argparse.ArgumentParser(); ap.add_argument("video"); ap.add_argument("--out",default="refaudit")
ap.add_argument("--cues",help="cues_master.json of the reference audio (made automatically when omitted)")
ap.add_argument("--focus",default="",help="frame-by-frame sheets, e.g. 3.3-4.4,5.3-6.4")
ap.add_argument("--quick",action="store_true",help="old outputs only (skip the v1.9.0 additions)"); a=ap.parse_args(); os.makedirs(a.out,exist_ok=True)
pr=lambda *x: subprocess.run(["ffprobe","-v","error",*x,a.video],capture_output=True,text=True).stdout.strip()
W,H=map(int,pr("-select_streams","v:0","-show_entries","stream=width,height","-of","csv=p=0").split(","))
dur=float(pr("-show_entries","format=duration","-of","csv=p=0"))
# 1) picture band (letterboxed content inside a bigger canvas)
g=np.frombuffer(subprocess.run(["ffmpeg","-loglevel","error","-i",a.video,"-frames:v","240","-vf","scale=%d:%d"%(W//4,H//4),"-f","rawvideo","-pix_fmt","gray","-"],stdout=subprocess.PIPE).stdout,np.uint8).reshape(-1,H//4,W//4)
rows=np.where(g.max(0).max(1)>20)[0]*4; cols=np.where(g.max(0).max(0)>20)[0]*4
y0,y1,x0,x1=int(rows.min()),int(rows.max())+4,int(cols.min()),int(cols.max())+4
cw,ch=(x1-x0)//2*2,(y1-y0)//2*2
# 2) per-frame metrics on the band
raw=subprocess.run(["ffmpeg","-loglevel","error","-i",a.video,"-vf",f"crop={cw}:{ch}:{x0}:{y0},scale=192:{max(2,int(192*ch/cw)//2*2)}","-f","rawvideo","-pix_fmt","bgr24","-"],stdout=subprocess.PIPE).stdout
th=max(2,int(192*ch/cw)//2*2); F=np.frombuffer(raw,np.uint8).reshape(-1,th,192,3); n=len(F); fps=n/dur
try:                                                              # v1.9.0: real frame rate (frames/duration drifts when the audio runs longer)
    _r=pr("-select_streams","v:0","-show_entries","stream=r_frame_rate","-of","csv=p=0").split("/"); _f=float(_r[0])/float(_r[1] if len(_r)>1 else 1)
    if 1<_f<241 and abs(_f-fps)/_f<0.1: fps=_f
except Exception: pass
G=F.astype(np.float32).mean(3); lum=G.mean((1,2)); diff=np.r_[0,np.abs(G[1:]-G[:-1]).mean((1,2))]
Z=G-G.mean((1,2),keepdims=True); Z/=Z.std((1,2),keepdims=True)+1e-6; cc=np.r_[1,(Z[1:]*Z[:-1]).mean((1,2))]
hsv=np.stack([cv2.cvtColor(f,cv2.COLOR_BGR2HSV) for f in F]); hist=[cv2.calcHist([x],[0,1],None,[18,8],[0,180,0,256]).ravel() for x in hsv]; hist=[x/x.sum() for x in hist]
hd=np.r_[0,[0.5*np.abs(hist[i]-hist[i-1]).sum() for i in range(1,n)]]
ev=[]
for i in range(1,n):
    if hd[i]>0.35 or (cc[i]<0.3 and diff[i]>15):
        if ev and i-ev[-1]<3:
            if hd[i]>hd[ev[-1]]: ev[-1]=i
        else: ev.append(i)
jumps=[(i,round(i/fps,3),int(lum[i-1]),int(lum[i])) for i in range(1,n) if abs(lum[i]-lum[i-1])>35]
uniq=float((diff>0.8).mean()*fps)
# 3) audio
SR=48000; y=np.frombuffer(subprocess.run(["ffmpeg","-loglevel","error","-i",a.video,"-ac","1","-ar",str(SR),"-f","f32le","-"],stdout=subprocess.PIPE).stdout,np.float32).copy()
res=dict(size=[W,H],band=[x0,y0,cw,ch],duration=round(dur,3),frames=n,fps=round(fps,2),unique_fps=round(uniq,1),events=[round(i/fps,3) for i in ev],
         events_per_sec=round(len(ev)/dur,2),brightness_jumps=jumps)
if len(y)>SR//2:
    y/=np.abs(y).max()+1e-9; hop=int(SR/fps); f,t,Zs=sg.stft(y,SR,nperseg=2048,noverlap=2048-hop); M=np.abs(Zs)
    def on(lo,hi): x=np.log(M[(f>=lo)&(f<hi)].sum(0)+1e-6); return np.maximum(0,np.diff(x,prepend=x[0]))
    O={'bass':on(30,150),'vocal_mid':on(300,3000),'high':on(5000,15000)}; O['all']=sum(v/(v.std()+1e-9) for v in O.values())
    vis=hd+diff/60; L=min(len(vis),len(O['all'])); v=(vis[:L]-vis[:L].mean())/(vis[:L].std()+1e-9); aa=(O['all'][:L]-O['all'][:L].mean())/(O['all'][:L].std()+1e-9)
    lags=list(range(-30,31)); r=[float(np.mean(v[max(0,l):L+min(0,l)]*aa[max(0,-l):L-max(0,l)])) for l in lags]; best=lags[int(np.argmax(r))]
    off=-best/fps                                              # seconds to ADD to video times to align with audio
    tt=t-0.021; rng=np.random.RandomState(0); sync={}
    for k,o in O.items():
        val=lambda ts: np.array([o[(tt>=x-0.03)&(tt<=x+0.03)].max() if ((tt>=x-0.03)&(tt<=x+0.03)).any() else 0 for x in ts])
        ec=[e+off for e in res['events']]; vc=val(ec); vr=val(rng.uniform(0.2,dur-0.2,1500)); pct=[(vr<x).mean() for x in vc]
        sync[k]=dict(median_pct=round(float(np.median(pct))*100) if pct else None,top20=int(sum(p>0.8 for p in pct)))
    rms=np.sqrt((M**2).sum(0))[:L]; corr=float(np.corrcoef(lum[:L],rms)[0,1])
    res.update(av_offset_s=round(off,3),av_offset_r=round(max(r),3),av_r_at_zero=round(r[30],3),sync_percentiles=sync,luma_loudness_corr=round(corr,3),
               note="sync median_pct ~50 = random; >60 = events favour that band. Big av_offset with clearly higher r = file offset (download/re-encode): correct before judging sync.")
json.dump(res,open(os.path.join(a.out,"reference_audit.json"),"w"),indent=1)
# 4) contact sheets every 4th frame + keyframes at events
big=subprocess.run(["ffmpeg","-loglevel","error","-i",a.video,"-vf",f"crop={cw}:{ch}:{x0}:{y0},scale=256:{int(256*ch/cw)//2*2}","-f","rawvideo","-pix_fmt","bgr24","-"],stdout=subprocess.PIPE).stdout
bh=int(256*ch/cw)//2*2; B=np.frombuffer(big,np.uint8).reshape(-1,bh,256,3).copy()
for i,fm in enumerate(B): cv2.putText(fm,f"{i} {i/fps:.2f}",(3,12),0,0.38,(0,255,255),1)
sel=list(range(0,len(B),4))
for p in range(0,len(sel),48):
    chn=[B[i] for i in sel[p:p+48]]
    while len(chn)%8: chn.append(np.zeros_like(B[0]))
    cv2.imwrite(os.path.join(a.out,f"sheet_{p//48}.jpg"),np.vstack([np.hstack(chn[i:i+8]) for i in range(0,len(chn),8)]))
# 5) v1.9.0 additions -----------------------------------------------------------------------------------------
if not a.quick:
    here=os.path.dirname(os.path.abspath(__file__)); wav=os.path.join(a.out,"ref_audio.wav")
    subprocess.run(["ffmpeg","-v","error","-y","-i",a.video,"-vn","-ac","1","-ar","22050",wav])
    cues_p=a.cues
    if not cues_p and os.path.exists(wav) and os.path.getsize(wav)>2000:
        cues_p=os.path.join(a.out,"cues_master.json"); subprocess.run([sys.executable,"-I",os.path.join(here,"cues_master.py"),wav,"--out",cues_p],capture_output=True)
    cu=json.load(open(cues_p))["cues"] if cues_p and os.path.exists(cues_p) else []
    if cu:
        ct=np.array([c[0] for c in cu]); rows_=[]; last=-99
        for i in ev:
            tv=i/fps; j=int(np.argmin(np.abs(ct-tv))); rows_.append(dict(t=round(tv,3),cue=round(float(ct[j]),3),tier=int(cu[j][2]),off_f=round(float((tv-ct[j])*fps),1),main=(i-last)>4)); last=i
        main=[r for r in rows_ if r["main"]]; on=[r for r in main if abs(r["off_f"])<=2]
        res["cut_sync"]=dict(events=len(rows_),main_cuts=len(main),main_on_hit_pct=round(100*len(on)/max(1,len(main))),
            main_on_T1T2=sum(1 for r in on if r["tier"]<=2),median_offset_f=round(float(np.median([r["off_f"] for r in on])),1) if on else None,
            note="offset < 0 = cut lands before the onset (1 f early reads as dead on); fills (< 5 f after a cut) are excluded from main",rows=rows_)
    sat=hsv[...,1].astype(np.float32); val=hsv[...,2]; mk=(sat>60)&(val>50)
    hh=np.histogram(hsv[...,0][mk]*2,bins=12,range=(0,360))[0]; res["colour"]=dict(mean_sat=round(float(sat.mean()),1),mean_luma=round(float(lum.mean()),1),
        hue_hist_30deg=[round(float(x/max(1,hh.sum())),3) for x in hh],near_still_pct=round(float((diff<1.0).mean()*100),1))
    win=cv2.createHanningWindow((G.shape[2],G.shape[1]),cv2.CV_32F); sp=[]
    for i in range(1,n):
        if hd[i]<0.35:
            (dx,dy),rr=cv2.phaseCorrelate(G[i-1],G[i],win)
            if rr>0.15: sp.append(np.hypot(dx,dy)*cw/192)
    res["camera"]=dict(median_px_per_frame=round(float(np.median(sp)),2) if sp else None,p90_px_per_frame=round(float(np.percentile(sp,90)),2) if sp else None)
    def sheet(ts,path,cols=8,hgt=150):
        tiles=[]
        for tv in ts:
            fi=min(len(B)-1,int(round(tv*fps))); im=cv2.resize(B[fi],(int(hgt*B[fi].shape[1]/B[fi].shape[0]),hgt)); tiles.append(im)
        if not tiles: return
        while len(tiles)%cols: tiles.append(np.zeros_like(tiles[0]))
        cv2.imwrite(path,np.vstack([np.hstack(tiles[i:i+cols]) for i in range(0,len(tiles),cols)]),[cv2.IMWRITE_JPEG_QUALITY,82])
    sheet(np.arange(0,dur-0.05,0.4),os.path.join(a.out,"sheet_overview.jpg")); files=["sheet_overview.jpg"]
    for w_ in [x for x in a.focus.split(",") if "-" in x]:
        f0,f1=map(float,w_.split("-")); nm=f"focus_{f0:g}-{f1:g}.jpg"; sheet(np.arange(f0,f1,1/fps),os.path.join(a.out,nm)); files.append(nm)
    try:
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        yy=np.frombuffer(subprocess.run(["ffmpeg","-v","error","-i",wav,"-f","f32le","-"],stdout=subprocess.PIPE).stdout,np.float32)
        ff,tt2,SS=sg.spectrogram(yy,22050,nperseg=1024,noverlap=768); SS=10*np.log10(SS+1e-10); mm=ff<6000
        fig,ax=plt.subplots(figsize=(22,5)); ax.pcolormesh(tt2,ff[mm],SS[mm],shading="auto",cmap="magma",vmin=SS.max()-80,vmax=SS.max())
        for e_ in res["events"]: ax.axvline(e_,color="cyan",lw=1,alpha=.7)
        for c in cu:
            if c[2]<=2: ax.plot(c[0],5800 if c[2]==1 else 5500,"v",color="red" if c[2]==1 else "lime",ms=7)
        ax.plot(np.arange(n)/fps,lum/255*6000,color="white",lw=1); ax.set_xticks(np.arange(0,dur,0.5)); ax.set_xlabel("s  (cyan = visual events, white = brightness, red/green = T1/T2 hits; harmonic stripes = voice)")
        fig.tight_layout(); fig.savefig(os.path.join(a.out,"av_plot.png"),dpi=60); plt.close(fig); files.append("av_plot.png")
    except Exception as ex: res["plot_error"]=str(ex)
    res["files"]=files; json.dump(res,open(os.path.join(a.out,"reference_audit.json"),"w"),indent=1)
print(json.dumps({k:(res[k] if k!="cut_sync" else {x:y for x,y in res[k].items() if x!="rows"}) for k in res if k not in ('events','brightness_jumps')}))
