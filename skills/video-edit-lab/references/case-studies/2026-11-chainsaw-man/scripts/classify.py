import numpy as np, json, cv2
C=json.load(open("seg/clips.json"))
def hist(f):
    hsv=cv2.cvtColor(f,cv2.COLOR_BGR2HSV); h=cv2.calcHist([hsv],[0,1,2],None,[12,6,6],[0,180,0,256,0,256]).ravel(); return h/(h.sum()+1e-9)
def sim(a,b):  # 1 = same
    ha,hb=hist(a),hist(b); hd=0.5*np.abs(ha-hb).sum()
    ga=cv2.cvtColor(a,cv2.COLOR_BGR2GRAY).astype(np.float32); gb=cv2.cvtColor(b,cv2.COLOR_BGR2GRAY).astype(np.float32)
    ga=(ga-ga.mean())/(ga.std()+1e-6); gb=(gb-gb.mean())/(gb.std()+1e-6); cc=(ga*gb).mean()
    return hd,cc
res={}
for name,fps in (("tw",60),("sc",30)):
    T=np.load(f"seg/{name}_thumb.npy"); clips=C[name]; cuts=[c['f0'] for c in clips[1:]]
    kinds=[]
    for i in cuts:
        # compare 3 frames before vs 3 frames after (skipping the cut) and look for "returns" to the old shot
        a=T[max(i-3,0)]; b=T[min(i+3,len(T)-1)]; hd,cc=sim(a,b)
        same=(hd<0.18 and cc>0.6)
        kinds.append("flash" if same else "cut")
    res[name]=kinds; print(name,"cuts",kinds.count("cut"),"flash/same-shot",kinds.count("flash"))
    # build real clips: merge across flashes, but remember flash frames (to avoid)
    real=[]; s=0; flashes=[]
    for i,k in zip(cuts,kinds):
        if k=="cut": real.append([s,i]); s=i
        else: flashes.append(i)
    real.append([s,len(T)])
    out=[dict(i=k,f0=a,f1=b,s=a/fps,e=b/fps,dur=(b-a)/fps,flashes=[f for f in flashes if a<f<b]) for k,(a,b) in enumerate(real)]
    json.dump(out,open(f"seg/{name}_clips.json","w"))
    d=np.array([o['dur'] for o in out]); print(name,"real clips",len(out),"median dur %.2f"%np.median(d),"<0.3s:",(d<0.3).sum())
