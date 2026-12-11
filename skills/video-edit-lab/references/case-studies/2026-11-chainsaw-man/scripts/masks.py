import numpy as np, cv2
K=lambda r:cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(r,r))
P4=[(200,95),(260,82),(360,72),(400,68),(410,100),(440,125),(520,112),(570,110),(600,100),(640,95),(700,100),(760,120),(850,150),(855,190),(830,215),(790,205),(700,170),(640,160),(590,150),(570,190),(570,250),(600,300),(620,360),(600,410),(560,420),(520,380),(500,470),(470,540),(420,540),(415,470),(430,380),(400,340),(360,320),(330,370),(300,440),(280,480),(262,478),(265,420),(300,330),(340,300),(380,250),(395,200),(390,140),(370,125),(300,118),(210,120)]
OFF4=[(6.70,(0,0)),(7.30,(40,-12)),(7.90,(80,-22))]
F1=[(395,45),(490,45),(495,120),(470,175),(560,200),(610,240),(625,300),(600,340),(640,420),(700,540),(650,540),(600,420),(560,350),(540,540),(370,540),(330,400),(320,320),(300,270),(250,275),(160,265),(0,262),(0,195),(140,190),(230,185),(300,175),(380,160),(400,120)]
F2=[(405,25),(500,25),(500,110),(480,160),(560,180),(620,230),(640,300),(610,330),(650,420),(705,540),(650,540),(600,420),(560,350),(545,540),(375,540),(345,400),(330,330),(300,300),(240,300),(100,320),(0,345),(0,290),(100,270),(250,230),(330,190),(400,165),(410,110)]
def poly(shot,st):
    m=np.zeros((540,960),np.uint8)
    if shot=='tw4':
        ts=[a for a,_ in OFF4]; dx=np.interp(st,ts,[o[0] for _,o in OFF4]); dy=np.interp(st,ts,[o[1] for _,o in OFF4])
        P=[(int(x+dx),int(y+dy)) for x,y in P4]; er,dl=25,31
    else:
        a=float(np.clip((st-29.15)/(29.85-29.15),0,1)) if st>=29.15 else 0.0
        P=[(int(x0+(x1-x0)*a),int(y0+(y1-y0)*a)) for (x0,y0),(x1,y1) in zip(F1,F2)]; er,dl=17,25
    cv2.fillPoly(m,[np.array(P,np.int32)],255); return m,er,dl
def refine(img960,shot,st):
    pm,er,dl=poly(shot,st); sure=cv2.erode(pm,K(er)); band=cv2.dilate(pm,K(dl))
    gc=np.full(pm.shape,cv2.GC_BGD,np.uint8); gc[band>0]=cv2.GC_PR_BGD; gc[pm>0]=cv2.GC_PR_FGD; gc[sure>0]=cv2.GC_FGD
    cv2.grabCut(img960,gc,None,np.zeros((1,65)),np.zeros((1,65)),3,cv2.GC_INIT_WITH_MASK)
    m=np.where((gc==1)|(gc==3),255,0).astype(np.uint8); m=cv2.morphologyEx(m,cv2.MORPH_OPEN,K(3)); m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,K(5))
    n,lab,stt,_=cv2.connectedComponentsWithStats(m); keep=np.zeros_like(m)
    for i in range(1,n):
        if stt[i,cv2.CC_STAT_AREA]>500: keep[lab==i]=255
    return cv2.erode(keep,K(3))

import subprocess
dis=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
def grab_range(t0,t1):
    n=int(round((t1-t0)*60))+2
    d=subprocess.run(["ffmpeg","-loglevel","error","-ss",f"{t0:.4f}","-i","tw.mp4","-frames:v",str(n),"-vf","scale=960:540","-f","rawvideo","-pix_fmt","bgr24","-"],stdout=subprocess.PIPE).stdout
    return np.frombuffer(d,np.uint8).reshape(-1,540,960,3)
def refine_seed(img,seed,er=11,dl=15):
    sure=cv2.erode(seed,K(er)); band=cv2.dilate(seed,K(dl))
    gc=np.full(seed.shape,cv2.GC_BGD,np.uint8); gc[band>0]=cv2.GC_PR_BGD; gc[seed>0]=cv2.GC_PR_FGD; gc[sure>0]=cv2.GC_FGD
    cv2.grabCut(img,gc,None,np.zeros((1,65)),np.zeros((1,65)),2,cv2.GC_INIT_WITH_MASK)
    m=np.where((gc==1)|(gc==3),255,0).astype(np.uint8); m=cv2.morphologyEx(m,cv2.MORPH_OPEN,K(3)); m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,K(5))
    n,lab,stt,_=cv2.connectedComponentsWithStats(m); keep=np.zeros_like(m)
    for i in range(1,n):
        if stt[i,cv2.CC_STAT_AREA]>500: keep[lab==i]=255
    return keep
def track(shot,t0,t1,tk):
    """masks for every source frame in [t0,t1], seeded from polygon refine at tk, propagated by flow both ways"""
    F=grab_range(t0,t1); n=len(F); k=int(round((tk-t0)*60)); M=[None]*n
    M[k]=refine(F[k],shot,tk)
    G=[cv2.cvtColor(f,cv2.COLOR_BGR2GRAY) for f in F]
    gx,gy=np.meshgrid(np.arange(960,dtype=np.float32),np.arange(540,dtype=np.float32))
    for rng in (range(k+1,n),range(k-1,-1,-1)):
        for i in rng:
            j=i-1 if rng.step==1 else i+1
            fl=dis.calc(G[i],G[j],None)   # flow from i to j: sample previous mask
            w=cv2.remap(M[j],gx+fl[...,0],gy+fl[...,1],cv2.INTER_LINEAR)
            w=(w>127).astype(np.uint8)*255
            M[i]=refine_seed(F[i],w)
    return F,M
