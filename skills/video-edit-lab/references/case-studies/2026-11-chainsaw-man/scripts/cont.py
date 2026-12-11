import numpy as np
CC={k:np.load(f"seg/{k}_cc.npy") for k in ("sc","tw")}; FPS={'sc':30,'tw':60}
def worst(src,t0,L):
    f0=int(np.floor(t0*FPS[src])); f1=int(np.ceil((t0+L)*FPS[src]))+1
    cc=CC[src][f0+1:f1,0]; lay=CC[src][f0+1:f1,1]
    return float(cc.min()) if len(cc) else 1.0, float(lay.max()) if len(lay) else 0.0
def ok(src,t0,L,cmin=0.5,lmax=35): c,l=worst(src,t0,L); return c>=cmin and l<=lmax
