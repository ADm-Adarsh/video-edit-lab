import numpy as np, json, sys, subprocess, cv2
def detect(name,fps):
    F=np.load(f"seg/{name}_feat.npy"); d,hd,ecr,lu=F.T; n=len(F); cuts=[]
    for i in range(1,n):
        lo,hi=max(1,i-8),min(n,i+9); nb=np.r_[hd[lo:i],hd[i+1:hi]]; nd=np.r_[d[lo:i],d[i+1:hi]]
        mh=np.median(nb) if len(nb) else 0; md=np.median(nd) if len(nd) else 0
        hard=(hd[i]>0.22 and hd[i]>3.0*mh+0.05) or (d[i]>18 and d[i]>3.0*md+6 and ecr[i]>0.55) or (hd[i]>0.12 and ecr[i]>0.75 and d[i]>2.5*md+5)
        if hard: cuts.append(i)
    # merge cuts closer than 2 frames (keep strongest)
    m=[]
    for c in cuts:
        if m and c-m[-1]<2:
            if hd[c]>hd[m[-1]]: m[-1]=c
        else: m.append(c)
    # dissolve check: long windows where hist drifts a lot across 10 frames without a hard cut
    return m,n
out={}
for name,fps in (("tw",60),("sc",30)):
    m,n=detect(name,fps); b=[0]+m+[n]
    clips=[dict(i=k,s=b[k]/fps,e=b[k+1]/fps,f0=b[k],f1=b[k+1],dur=(b[k+1]-b[k])/fps) for k in range(len(b)-1)]
    out[name]=clips; print(name,"clips",len(clips),"shortest",sorted(round(c['dur'],3) for c in clips)[:8])
json.dump(out,open("seg/clips.json","w"))
