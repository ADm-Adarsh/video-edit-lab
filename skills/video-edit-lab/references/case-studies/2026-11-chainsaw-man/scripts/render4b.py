import json, subprocess, sys, time, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
cv2.setNumThreads(2)
W,H=1920,1080; NF=1620; CX,CY=W/2,H/2; FPS=60
c=lambda t: t-1/60                     # anticipatory cut: 1 frame early
CF=lambda t: int(np.ceil(c(t)*FPS))      # first frame of a cut
CL={'sc':json.load(open('seg/sc_clips.json')),'tw':json.load(open('seg/tw_clips.json'))}
FEAT={'sc':np.load('seg/sc_feat.npy')[:,0],'tw':np.load('seg/tw_feat.npy')[:,0]}
N=[(0,1),(1,1)]
# (start, end, src, clip id in seg catalog, speed knots, mode, grade); fixed modes keep the v4 window where it was already clean
S=[(3.056,3.856,'sc','@380.85',N,'fixed','teal'),(3.856,4.656,'sc',274,N,'peak','teal'),(4.656,6.256,'sc','@177.92',N,'fixed','teal'),
 (6.256,7.056,'sc','@356.65',N,'fixed','teal'),(7.056,7.856,'sc','@375.52',N,'fixed','teal'),
 (7.856,8.256,'sc','@378.82',N,'fixed','teal'),(8.256,8.656,'sc','@302.96',N,'fixed','teal'),(8.656,9.056,'sc','@326.46',N,'fixed','teal'),(9.056,9.456,'sc','@368.29',N,'fixed','teal'),
 (9.456,11.056,'tw','@19.36',N,'fixed','warm'),(11.056,12.656,'tw','@21.33',[(0,.8),(1,.8)],'fixed','warm'),
 (12.656,13.456,'sc','@95.33',[(0,1),(1,1.5)],'fixed','build'),(13.456,14.256,'sc','@290.69',[(0,1.5),(1,2)],'fixed','build'),
 (14.256,14.656,'sc','@156.39',N,'fixed','red'),(14.656,15.056,'tw','@4.91',N,'fixed','red'),(15.056,15.256,'sc',147,N,'peak','red'),(15.256,15.456,'tw','@3.51',N,'fixed','red'),
 (15.456,15.656,'sc',124,N,'peak','red'),(15.656,15.856,'sc',87,N,'peak','red'),
 (15.856,17.456,'tw','@6.66',[(0,2),(.04,2),(.08,.25),(.6,.22),(1,.3)],'fixed','pop'),
 (17.456,18.256,'sc',122,N,'peak','red'),(18.256,19.056,'sc','@371.59',N,'fixed','red'),(19.056,19.856,'sc','@366.96',[(0,1),(1,1.3)],'fixed','red'),
 (19.856,20.656,'sc','@324.23',[(0,1.3),(1,1.7)],'fixed','red'),
 (20.656,20.856,'sc','@382.78',N,'fixed','red'),(20.856,21.056,'sc','@364.09',N,'fixed','red'),(21.056,21.256,'sc','@359.08',N,'fixed','red'),(21.256,21.456,'sc','@378.08',N,'fixed','red'),
 (21.456,21.856,'sc','@362.18',N,'fixed','red'),(21.856,22.256,'tw','@29.96',N,'fixed','red'),
 (22.256,23.856,'tw','@28.86',[(0,.65),(1,.6)],'fixed','title'),(23.856,24.656,'tw','@0.06',N,'fixed','mono'),(24.656,27.0,'tw','@10.01',[(0,1.0),(.19,1.0),(.21,.9),(.33,.9),(.36,.64),(1,.62)],'fixed','melt'),
]
MARG=0.05
def table(kn,n=200):
    u=np.linspace(0,1,n); k=np.array(kn); sp=np.interp(u,k[:,0],k[:,1]); cum=np.concatenate([[0],np.cumsum((sp[1:]+sp[:-1])/2*np.diff(u))]); return u,sp,cum
used={}; EDL=[]
for (a,b,src,cid,kn,mode,gr) in S:
    fps=30 if src=='sc' else 60; D=b-a; u,sp,cum=table(kn); L=D*cum[-1]
    if isinstance(cid,str):
        t0=float(cid[1:]); clip=[c for c in CL[src] if c['s']<=t0<c['e']][0]
    else:
        clip=CL[src][cid]; lo=clip['s']+MARG; hi=clip['e']-MARG-L
        assert hi>=lo, (a,src,cid,clip['dur'],L)
        best=None
        for t in np.arange(lo,hi+1e-6,1/fps):
            if any(t<y+0.1 and t+L>x-0.1 for x,y in used.get((src,clip['i']),[])): continue
            f0=int(t*fps); sc=FEAT[src][f0:f0+max(int(L*fps),1)].mean()
            if best is None or sc>best[0]: best=(sc,t)
        t0=best[1]
    used.setdefault((src,clip['i']),[]).append((t0,t0+L))
    EDL.append(dict(a=a,b=b,o0=c(a),D=D,src=src,si=clip['i'],cs=clip['s'],ce=clip['e'],t0=t0,L=L,tab=(u,sp,cum),grade=gr))
O0=np.array([e['o0'] for e in EDL])
def slot_of(n): return int(np.searchsorted(O0,n/60+1e-6,side='right')-1)
# ---------------- cue arrays
T=np.arange(NF)/60.0; sub=np.load("subenv.npy")[:NF]
def env_punch(times,amps,rise=2,fall=8):
    z=np.zeros(NF)
    for t,a in zip(times,amps):
        n0=CF(t)
        for j in range(-rise,fall+1):
            n=n0+j
            if 0<=n<NF: z[n]=max(z[n],a*((j+rise)/rise if j<0 else np.exp(-j/(fall/2.5))))
    return z
ZP=env_punch([3.056,4.656,6.256,15.856,17.456,19.056,22.256,23.856],[.05]*8)
ZP=np.maximum(ZP,env_punch([7.856,8.256,8.656,9.056]+[e['a'] for e in EDL if 14.2<e['a']<15.9 or 20.6<e['a']<22.3],[.03]*20))
ZP=np.maximum(ZP,env_punch([6.056,6.156,18.856,18.956],[.015]*4,1,5))
shx=np.zeros(NF); shy=np.zeros(NF)
SHK=[(3.056,30,0),(3.856,16,0),(5.456,16,180),(7.056,16,180),(15.856,30,90),(18.256,16,0),(19.856,16,180),(23.056,16,0),(24.656,16,180)]
for t,A,ang in SHK:
    n0=CF(t) if t in (3.056,15.856) else int(round(c(t)*60))
    for j in range(16):
        n=n0+j
        if n>=NF: break
        v=A*np.exp(-j/60/0.08)*np.cos(2*np.pi*14*j/60); shx[n]+=v*np.cos(np.radians(ang)); shy[n]+=v*np.sin(np.radians(ang))*0.6+v*0.25
NEG={}
for t in (3.056,15.856,22.256): NEG[CF(t)]=0; NEG[CF(t)+1]=1
STROBE=set()
for t0,t1 in [(14.656,15.056),(15.256,15.456),(15.656,15.856),(20.856,21.056),(21.256,21.456)]:
    STROBE.update(range(CF(t0),CF(t1)))
WHIP={}
for t,ang in [(4.656,0),(17.456,180),(19.056,0),(23.856,180)]:
    nc=CF(t)
    for j in range(-6,7):
        Ln=int(100*(1-abs(j)/7)**1.5)
        if Ln>=6: WHIP[nc+j]=(ang,Ln)
FREEZE=range(int(round(c(5.856)*60)),int(round(c(5.856)*60))+4)
POST=(CF(12.656),CF(14.256))
WHITEOUT={CF(15.856)-2:.55,CF(15.856)-1:1.0,CF(22.256)-2:.55,CF(22.256)-1:1.0}
FLASH9=CF(9.456); XF=CF(25.456)
SPEEDL=set(range(CF(15.856)-6,CF(15.856)-2))|set(range(CF(22.256)-6,CF(22.256)-2))|set(range(CF(3.056)+2,CF(3.056)+6))|set(range(CF(15.856)+2,CF(15.856)+6))|set(range(CF(22.256)+2,CF(22.256)+6))
def ramp(t,a,b): return float(np.clip((t-a)/(b-a),0,1))
def build_amt(t): return max(ramp(t,12.656,15.82)*(t<15.856), ramp(t,19.056,22.22)*(t<22.256))
def intensity(t):
    if t<9.456: return 1.0
    if t<12.656: return 0.3
    if t<15.856: return 0.3+0.7*ramp(t,12.656,15.856)
    if t<22.256: return 1.0
    if t<25.456: return 0.9
    return 0.15
def letterbox(n):
    t=n/60; h=138
    if CF(9.456)<=n<CF(12.656): return int(h*min((n-CF(9.456))/12,1))
    if CF(12.656)<=n<CF(12.656)+8: return int(h*(1-(n-CF(12.656))/8))
    if n>=XF: return int(h*min((n-XF)/12,1))
    return 0
# ---------------- source frames
_cache={}
def load_seg(k):
    if k in _cache: return _cache[k]
    e=EDL[k]; fps=30 if e['src']=='sc' else 60; n=int(np.ceil(e['L']*fps))+10
    d=subprocess.run(["ffmpeg","-loglevel","error","-ss",f"{max(0,e['t0']-0.0005):.4f}","-i","sc.mp4" if e['src']=='sc' else "tw.mp4","-frames:v",str(n),
        "-vf",f"scale={W}:{H}","-f","rawvideo","-pix_fmt","bgr24","-"],stdout=subprocess.PIPE).stdout
    fr=np.frombuffer(d,np.uint8).reshape(-1,H,W,3)
    for o in [x for x in _cache if x<k-1]: del _cache[o]
    _cache[k]=fr; return fr
dis=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); flowc={}
gx,gy=np.meshgrid(np.arange(W,dtype=np.float32),np.arange(H,dtype=np.float32))
def interp(A,B,a,key):
    if key not in flowc:
        if len(flowc)>40: flowc.clear()
        ga=cv2.cvtColor(cv2.resize(A,(960,540)),cv2.COLOR_BGR2GRAY); gb=cv2.cvtColor(cv2.resize(B,(960,540)),cv2.COLOR_BGR2GRAY)
        flowc[key]=(cv2.resize(dis.calc(ga,gb,None),(W,H))*2).astype(np.float32)
    F=flowc[key]; a=np.float32(a)
    Aw=cv2.remap(A,gx-a*F[...,0],gy-a*F[...,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    Bw=cv2.remap(B,gx+(1-a)*F[...,0],gy+(1-a)*F[...,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    return cv2.addWeighted(Aw,float(1-a),Bw,float(a),0)
def source(k,n):
    e=EDL[k]; fr=load_seg(k); fps=30 if e['src']=='sc' else 60
    ne=n
    if POST[0]<=n<POST[1]: ne=POST[0]+((n-POST[0])//5)*5          # 12 fps posterize
    if n in FREEZE: ne=FREEZE[0]
    tau=max(ne/60-e['o0'],0); u=min(tau/e['D'],1.0); ut,sp,cum=e['tab']
    srel=e['D']*np.interp(u,ut,cum)+max(tau-e['D'],0)*sp[-1]
    f=srel*fps; i0=int(f); a=f-i0; i0=min(i0,len(fr)-2); speed=float(np.interp(u,ut,sp))
    st=e['t0']+srel
    if speed<0.9 and 0.04<a<0.96: return interp(fr[i0],fr[i0+1],a,(k,i0)),st
    return (fr[i0] if a<0.5 else fr[i0+1]),st
# ---------------- grades
x=np.linspace(0,1,256,dtype=np.float32)
def curve(x,st,ht,lift=0.0):
    y=np.clip((x-0.03)/0.95,0,1)**0.90; y=y+0.16*(y-0.5)*(1-np.abs(2*y-1))*2; y=np.clip(y,0,1); y=np.clip(y+st*(1-y)**2+ht*y**2,0,1); return lift+(1-lift)*y
mk=lambda b,g,r: (np.stack([b,g,r],-1)*255).astype(np.uint8).reshape(256,1,3)
L_TEAL=mk(curve(x,.03,-.03),curve(x,.012,0),curve(x,-.018,.03))
L_WARM=mk(curve(x,-.02,-.04,.05),curve(x,.0,-.01,.05),curve(x,.02,.02,.06))
L_COLD=mk(curve(x,.05,.0,.06),curve(x,.02,-.01,.05),curve(x,-.01,-.03,.04))
def sat(im,s):
    g=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY); return cv2.addWeighted(im,s,cv2.merge([g,g,g]),1-s,0)
def g_teal(im): return sat(cv2.LUT(im,L_TEAL),1.18)
def g_warm(im): return sat(cv2.LUT(im,L_WARM),0.75)
def g_cold(im): return sat(cv2.LUT(im,L_COLD),0.4)
def g_red(im):
    g=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY).astype(np.float32)/255; g=np.clip((g-0.08)/0.86,0,1)**1.15
    out=np.stack([g**2.3*0.85,g**1.9*0.9,g],-1)*255
    return np.clip(out*0.82+g_teal(im).astype(np.float32)*0.18,0,255).astype(np.uint8)
def orange_mask(im):
    hsv=cv2.cvtColor(im,cv2.COLOR_BGR2HSV); m=((hsv[...,0]>=4)&(hsv[...,0]<=24)&(hsv[...,1]>=90)&(hsv[...,2]>=60)).astype(np.float32)
    return cv2.GaussianBlur(m,(0,0),2)[...,None]
def g_mono(im):
    t=g_teal(im); g=cv2.cvtColor(t,cv2.COLOR_BGR2GRAY); g=cv2.LUT(g,(np.clip((x-0.05)/0.9,0,1)**1.1*255).astype(np.uint8)); g3=cv2.merge([g,g,g]).astype(np.float32)
    m=orange_mask(im); return np.clip(g3*(1-m)+sat(t,1.35).astype(np.float32)*m,0,255).astype(np.uint8)
def grade(im,gr,t):
    if gr=='teal': return g_teal(im)
    if gr=='warm': return g_warm(im)
    if gr=='build':
        a=ramp(t,12.656,15.0); return cv2.addWeighted(g_warm(im),1-a,g_red(im),a,0)
    if gr=='red': return g_red(im)
    if gr in ('mono','title'): return g_mono(im)
    if gr=='cold': return g_cold(im)
    if gr=='melt':
        a=ramp(t,25.456,26.1); return cv2.addWeighted(g_mono(im),1-a,g_cold(im),a,0)
    return g_teal(im)
# ---------------- masks + title
M4=np.load("v4/M_tw4.npy"); M17=np.load("v4/M_tw17.npy")
def mask_for(arr,t0m,st):
    i=int(round((st-t0m)*60)); i=min(max(i,0),len(arr)-1)
    m=cv2.resize(arr[i],(W,H),interpolation=cv2.INTER_LINEAR).astype(np.float32)/255; return cv2.GaussianBlur(m,(0,0),1.5)[...,None]
FONT=ImageFont.truetype("/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf",230)
def title_img():
    txt="CHAINSAW MAN"; im=Image.new("L",(W*2,400),0); d=ImageDraw.Draw(im); x=0
    for ch in txt: d.text((x,40),ch,font=FONT,fill=255); x+=d.textlength(ch,font=FONT)+22
    a=np.asarray(im,np.float32)[:, :int(x)]/255.0; return a
TITLE=title_img()
def place_title(base,n):
    k=n-CF(22.256); s=1.12-0.12*min(k/14,1)+0.02*k/96; op=min(k/8,1)
    th=cv2.resize(TITLE,None,fx=s*0.78,fy=s*0.78,interpolation=cv2.INTER_AREA); h,w=th.shape
    y0=int(H*0.60-h/2); x0=int(CX-w/2); L=np.zeros((H,W),np.float32)
    ys,ye=max(y0,0),min(y0+h,H); xs,xe=max(x0,0),min(x0+w,W); L[ys:ye,xs:xe]=th[ys-y0:ye-y0,xs-x0:xe-x0]
    sh=cv2.GaussianBlur(L,(0,0),10)*0.35
    b=base.astype(np.float32); col=np.float32([22,22,26])
    b=b*(1-sh[...,None]*op)
    b=b*(1-L[...,None]*op*0.96)+col*L[...,None]*op*0.96
    return b
# ---------------- overlays
yy,xx=np.mgrid[0:H,0:W].astype(np.float32); VIG=np.clip(1-0.30*(((xx-CX)/CX)**2+((yy-CY)/CY)**2)**1.2,0.55,1)[...,None]
SPL=[]
for sd in range(3):
    r=np.random.RandomState(40+sd); im=np.zeros((H,W),np.uint8)
    for _ in range(70):
        a=r.rand()*6.283; r0=r.uniform(260,520); r1=r.uniform(900,1300)
        cv2.line(im,(int(CX+r0*np.cos(a)),int(CY+r0*np.sin(a))),(int(CX+r1*np.cos(a)),int(CY+r1*np.sin(a))),255,int(r.randint(1,4)),cv2.LINE_AA)
    SPL.append(cv2.GaussianBlur(im,(0,0),1.2).astype(np.float32)/255)
sw,sh_=480,270; gxs,gys=np.meshgrid(np.linspace(0,1,sw,dtype=np.float32),np.linspace(0,1,sh_,dtype=np.float32))
def leak(t):
    Lk=np.zeros((sh_,sw,3),np.float32)
    for i,col in enumerate([(40,140,255),(60,60,235),(30,200,255)]):
        cx=0.5+0.55*np.sin(0.9*t+i*2.1); cy=0.5+0.4*np.cos(0.6*t+i*1.3); r=0.16+0.05*i
        Lk+=np.exp(-(((gxs-cx)*1.78)**2+(gys-cy)**2)/(2*r*r))[...,None]*np.float32(col)/255
    return cv2.resize(Lk,(W,H))
def line_kernel(L,ang):
    L=max(3,int(L)|1); k=np.zeros((L,L),np.float32); cc=L//2; dx,dy=np.cos(np.radians(ang)),np.sin(np.radians(ang))
    cv2.line(k,(int(round(cc-dx*cc)),int(round(cc-dy*cc))),(int(round(cc+dx*cc)),int(round(cc+dy*cc))),1.0,1); return k/max(k.sum(),1e-6)
def zblur(img,a):
    h=cv2.resize(img,(W//2,H//2)).astype(np.float32); acc=np.zeros_like(h)
    for s in np.linspace(0,a,6):
        z=1+s; acc+=cv2.warpAffine(h,np.float32([[z,0,W/4-z*W/4],[0,z,H/4-z*H/4]]),(W//2,H//2),borderMode=cv2.BORDER_REFLECT_101)
    return cv2.resize(acc/6,(W,H))
def dust(img,n):
    r=np.random.RandomState(1000+n)
    if r.rand()<0.45:
        ov=np.zeros((H,W),np.uint8)
        for _ in range(r.randint(1,4)):
            x0,y0=r.randint(0,W),r.randint(0,H); L=r.randint(6,36); a=r.rand()*6.28
            cv2.line(ov,(x0,y0),(int(x0+L*np.cos(a)),int(y0+L*np.sin(a))),255,1,cv2.LINE_AA)
        img=cv2.add(img,cv2.merge([ov//3]*3))
    return img
# ---------------- frame
def slot_image(k,n):
    e=EDL[k]; t=n/60; src,st=source(k,n); gr=e['grade']
    if gr=='pop':
        m=mask_for(M4,6.65,st); return (g_teal(src).astype(np.float32)*m+g_red(src).astype(np.float32)*(1-m))
    if gr=='title':
        m=mask_for(M17,28.85,st); bg=place_title(g_mono(src),n); return g_mono(src).astype(np.float32)*m+bg*(1-m)
    out=grade(src,gr,t).astype(np.float32)
    if n in FREEZE: g=cv2.cvtColor(out.astype(np.uint8),cv2.COLOR_BGR2GRAY).astype(np.float32); out=out*0.3+g[...,None]*0.7
    return out
def render(n):
    t=n/60; k=slot_of(n); I=intensity(t)
    img=slot_image(k,n)
    if XF-6<=n<XF+6:                                     # crossfade into the break
        a=(n-(XF-6))/12.0; kp=slot_of(XF-1); kn=slot_of(XF)
        img=slot_image(kp,n)*(1-a)+slot_image(kn,n)*a
    if FLASH9-3<=n<=FLASH9+3: w=1-abs(n-FLASH9)/4; img=img*(1-w)+255*w
    img=np.clip(img,0,255).astype(np.uint8)
    # geometry: zoom punch + slow push + shake + RGB split
    e=EDL[k]; u=min(max(t-e['o0'],0)/e['D'],1)
    push=0.04*u if e['D']>=1.5 else 0.015*u
    if e['grade']=='title': push=0.10*u
    z=(1+push)*(1+ZP[n]+0.010*sub[n]*I)
    sp=float(np.clip((0.5+4.0*max(sub[n]-0.35,0)/0.65)*I+60*ZP[n]+6*build_amt(t),0,14))
    M=np.float32([[z,0,CX-z*CX+shx[n]],[0,z,CY-z*CY+shy[n]]])
    ch=[]
    for ci,off in ((0,-sp),(1,0.0),(2,sp)):
        M2=M.copy(); M2[0,2]+=off; M2[1,2]+=off*0.25
        ch.append(cv2.warpAffine(img[...,ci],M2,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101))
    img=cv2.merge(ch)
    if n in NEG:
        g=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY).astype(np.float32); g=np.clip((g-95)*2.5,0,255); g=255-g if NEG[n]==0 else g; img=cv2.merge([g.astype(np.uint8)]*3)
    elif n in STROBE:
        g=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY).astype(np.float32); g=np.clip((g-70)*1.9,0,255).astype(np.uint8); img=cv2.merge([g,g,g])
    elif n in WHIP:
        a,Ln=WHIP[n]; h=cv2.resize(img,(W//2,H//2)); h=cv2.filter2D(h,-1,line_kernel(Ln/2,a),borderType=cv2.BORDER_REFLECT); img=cv2.resize(h,(W,H))
    b=build_amt(t)
    if b>0.02: img=zblur(img,0.06*b**1.3)
    # glow + leaks (screen)
    sm=cv2.resize(img,(sw,sh_),interpolation=cv2.INTER_AREA).astype(np.float32)
    gI=(0.07+0.28*sub[n])*I+4*ZP[n]+0.2*b
    hi=np.clip((sm-140)*2.2,0,255); hi=(cv2.GaussianBlur(hi,(0,0),9)+0.5*cv2.GaussianBlur(hi,(0,0),22))*np.float32([0.8,0.92,1.0])*gI
    add=cv2.resize(np.clip(hi,0,255),(W,H))
    if b>0.02: add=np.clip(add+leak(t)*255*0.65*b,0,255)
    f=img.astype(np.float32); f=255-(255-f)*(255-add)/255
    if n in SPEEDL: f=255-(255-f)*(1-SPL[n%3][...,None]*0.75)
    if n in WHITEOUT: f=f*(1-WHITEOUT[n])+255*WHITEOUT[n]
    f=f*VIG
    gr_=cv2.resize(np.random.RandomState(n+77).normal(0,1,(270,480)).astype(np.float32),(W,H))*6
    f=np.clip(f+gr_[...,None],0,255).astype(np.uint8); f=dust(f,n)
    lb=letterbox(n)
    if lb>0: f[:lb]=0; f[H-lb:]=0
    if t>=26.0: f=(f.astype(np.float32)*max(0,1-(t-26.0))**1.3).astype(np.uint8)
    return f
if __name__=="__main__":
    if sys.argv[1]=="plan":
        bad=0
        for e in EDL:
            ok=e['t0']>=e['cs']+0.033 and e['t0']+e['L']<=e['ce']-0.033; bad+=not ok
            print(f"{e['a']:6.3f}-{e['b']:6.3f} {e['src']}{e['si']:<4d} clip {e['cs']:7.2f}-{e['ce']:7.2f}  uses {e['t0']:7.2f}-{e['t0']+e['L']:7.2f}  {'OK' if ok else 'CROSSES/EDGE'}")
        print('violations:',bad)
    elif sys.argv[1]=="test":
        for s in sys.argv[2:]: cv2.imwrite(f"v4/t_{s}.png",render(int(s))); print("ok",s,flush=True)
    else:
        out=sys.argv[2]; NI=183
        intro=subprocess.Popen(["ffmpeg","-loglevel","error","-i","intro/intro_preview.mp4","-frames:v",str(NI),"-f","rawvideo","-pix_fmt","bgr24","-"],stdout=subprocess.PIPE)
        cmd=["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","bgr24","-s",f"{W}x{H}","-r","60","-i","-","-i","music_trim.wav","-map","0:v","-map","1:a",
             "-c:v","libx264","-preset","veryfast","-crf","17","-pix_fmt","yuv420p","-c:a","aac","-b:a","256k","-af","afade=t=out:st=26:d=1","-shortest","-movflags","+faststart",out]
        p=subprocess.Popen(cmd,stdin=subprocess.PIPE); t0=time.time()
        for n in range(NF):
            fr=intro.stdout.read(W*H*3) if n<NI else render(n).tobytes()
            p.stdin.write(fr)
            if n%60==0: print(f"frame {n}/{NF} {time.time()-t0:.0f}s",flush=True)
        p.stdin.close(); p.wait(); print("done",time.time()-t0)
