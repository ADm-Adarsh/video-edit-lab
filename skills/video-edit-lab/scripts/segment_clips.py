#!/usr/bin/env python3
"""Split a compilation video into true clips and score continuity, so edit windows never cross a cut
or an in-clip drawing swap. Usage: python3 segment_clips.py video.mp4 --out seg/
Outputs: <name>_clips.json (id, s, e, dur, motion), <name>_cc.npy (per-frame continuity),
catalog_*.jpg contact sheets (one mid-frame per clip >= 0.45 s)."""
import argparse, json, os, subprocess, numpy as np, cv2
ap=argparse.ArgumentParser(); ap.add_argument("video"); ap.add_argument("--out",default="seg"); ap.add_argument("--min-show",type=float,default=0.45); a=ap.parse_args()
os.makedirs(a.out,exist_ok=True); name=os.path.splitext(os.path.basename(a.video))[0][:24].replace(" ","_")
fps=eval(subprocess.run(["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=r_frame_rate","-of","csv=p=0",a.video],capture_output=True,text=True).stdout.strip())
w,h=320,180; p=subprocess.Popen(["ffmpeg","-loglevel","error","-i",a.video,"-vf",f"scale={w}:{h}","-f","rawvideo","-pix_fmt","bgr24","-"],stdout=subprocess.PIPE)
F=[];TH=[];prev=ph=pe=None
while True:
    b=p.stdout.read(w*h*3)
    if len(b)<w*h*3: break
    f=np.frombuffer(b,np.uint8).reshape(h,w,3); TH.append(cv2.resize(f,(64,36),interpolation=cv2.INTER_AREA))
    hsv=cv2.cvtColor(f,cv2.COLOR_BGR2HSV); hist=cv2.calcHist([hsv],[0,1,2],None,[16,8,8],[0,180,0,256,0,256]).ravel(); hist/=hist.sum()+1e-9
    g=cv2.cvtColor(f,cv2.COLOR_BGR2GRAY); e=cv2.Canny(g,80,160)>0
    if prev is None: F.append((0,0,0))
    else:
        d=np.abs(g.astype(np.int16)-prev).mean(); hd=0.5*np.abs(hist-ph).sum(); k=np.ones((5,5),np.uint8)
        ein=(e&~(cv2.dilate(pe.astype(np.uint8),k)>0)).sum()/max(e.sum(),1); eout=(pe&~(cv2.dilate(e.astype(np.uint8),k)>0)).sum()/max(pe.sum(),1)
        F.append((d,hd,max(ein,eout)))
    prev,ph,pe=g.astype(np.int16),hist,e
F=np.array(F,np.float32); T=np.array(TH); n=len(F); d,hd,ecr=F.T
# 1) hard cuts vs neighbours
cuts=[]
for i in range(1,n):
    lo,hi=max(1,i-8),min(n,i+9); nh=np.r_[hd[lo:i],hd[i+1:hi]]; nd=np.r_[d[lo:i],d[i+1:hi]]
    mh=np.median(nh) if len(nh) else 0; md=np.median(nd) if len(nd) else 0
    if (hd[i]>0.22 and hd[i]>3*mh+0.05) or (d[i]>18 and d[i]>3*md+6 and ecr[i]>0.55) or (hd[i]>0.12 and ecr[i]>0.75 and d[i]>2.5*md+5):
        if cuts and i-cuts[-1]<2:
            if hd[i]>hd[cuts[-1]]: cuts[-1]=i
        else: cuts.append(i)
# 2) flash vs cut: same picture 3 frames before and after = in-clip flash
def same(a_,b_):
    ga=cv2.cvtColor(a_,cv2.COLOR_BGR2GRAY).astype(np.float32); gb=cv2.cvtColor(b_,cv2.COLOR_BGR2GRAY).astype(np.float32)
    ga=(ga-ga.mean())/(ga.std()+1e-6); gb=(gb-gb.mean())/(gb.std()+1e-6); return (ga*gb).mean()>0.6
real=[c for c in cuts if not same(T[max(c-3,0)],T[min(c+3,n-1)])]
b=[0]+real+[n]; clips=[]
for k in range(len(b)-1):
    f0,f1=b[k],b[k+1]; clips.append(dict(id=k,s=round(f0/fps,4),e=round(f1/fps,4),dur=round((f1-f0)/fps,3),f0=f0,f1=f1,motion=round(float(d[f0+1:f1].mean()) if f1-f0>2 else 0,1)))
# 3) continuity per frame: z-scored gray correlation + 8x4 colour layout change
G=T.astype(np.float32).mean(3); G=G-G.mean((1,2),keepdims=True); G/=G.std((1,2),keepdims=True)+1e-6
cc=np.r_[1,(G[1:]*G[:-1]).mean((1,2))]
L=np.stack([cv2.resize(t,(8,4),interpolation=cv2.INTER_AREA) for t in T]).reshape(n,-1).astype(np.float32); lay=np.r_[0,np.abs(L[1:]-L[:-1]).mean(1)]
np.save(os.path.join(a.out,f"{name}_cc.npy"),np.stack([cc,lay],1)); np.save(os.path.join(a.out,f"{name}_thumb.npy"),T)
json.dump(dict(video=a.video,fps=fps,frames=n,clips=clips),open(os.path.join(a.out,f"{name}_clips.json"),"w"))
# 4) catalog
show=[c for c in clips if c['dur']>=a.min_show]; ims=[]
for c in show:
    t=(c['s']+c['e'])/2; raw=subprocess.run(["ffmpeg","-loglevel","error","-ss",f"{t:.3f}","-i",a.video,"-frames:v","1","-vf","scale=256:144","-f","rawvideo","-pix_fmt","bgr24","-"],stdout=subprocess.PIPE).stdout
    if len(raw)<256*144*3: continue
    im=np.frombuffer(raw,np.uint8).reshape(144,256,3).copy(); cv2.rectangle(im,(0,0),(256,16),(0,0,0),-1)
    cv2.putText(im,f"#{c['id']} {c['s']:.1f}s {c['dur']:.2f} m{c['motion']:.0f}",(3,12),0,0.38,(0,255,255),1); ims.append(im)
for q in range(0,len(ims),48):
    ch=ims[q:q+48]
    while len(ch)%6: ch.append(np.zeros_like(ims[0]))
    cv2.imwrite(os.path.join(a.out,f"catalog_{name}_{q//48}.jpg"),np.vstack([np.hstack(ch[i:i+6]) for i in range(0,len(ch),6)]))
dd=np.array([c['dur'] for c in clips]); print(f"{name}: {n} frames @ {fps:.2f} fps, {len(clips)} clips (median {np.median(dd):.2f} s), {len(cuts)-len(real)} flashes ignored")
