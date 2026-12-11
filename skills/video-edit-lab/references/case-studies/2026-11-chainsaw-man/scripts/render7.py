import sys, json, subprocess, time, importlib.util, numpy as np, cv2
from collections import deque
sys.path.insert(0,"v5"); from glyphs import word_mask
spec=importlib.util.spec_from_file_location("r4","v7/render4b.py"); r4=importlib.util.module_from_spec(spec); spec.loader.exec_module(r4)
r4.FREEZE=range(0)                                   # old 4-frame freeze replaced by paper-cut #1
W,H,NF,CX,CY=r4.W,r4.H,r4.NF,r4.CX,r4.CY; CF=r4.CF; T=np.arange(NF)/60.0
# ---------------- audio envelopes on the output frame clock
B=np.load("v5/bands60.npz"); bt=B['t']-0.021              # stft frame centre -> onset time
def env(k): return np.interp(T,bt,B[k])
BASS=np.clip(np.maximum(env('sub'),env('b808')),0,1.2); MEL=env('melody'); RMS=env('rms')
BASS=np.convolve(BASS,np.ones(3)/3,'same')
EV=json.load(open("v5/events2.json"))
grid16=lambda t: 0.256+0.1*round((t-0.256)/0.1)
ATT=sorted({grid16(t-0.03):v for t,v in EV['attacks'] if v>=0.6}.items())
ATT=[(t,v) for t,v in ATT if 2.9<t<25.6]
def section_gain(t):
    if t<3.0: return 0.0
    if 25.456<=t: return 0.25
    if 9.4<t<12.6: return 0.35          # human holds: subtle breathing only
    return 1.0
# attack envelope (fast decay) for exposure pumps
ATTENV=np.zeros(NF)
for t,v in ATT:
    n0=CF(t)
    for j in range(0,10):
        if n0+j<NF: ATTENV[n0+j]=max(ATTENV[n0+j],min(v,1.1)*np.exp(-j/3.0))
# spring zoom (underdamped: punch, overshoot, settle)
def spring(dt,f=5.5,dec=0.075): return np.exp(-dt/dec)*np.cos(2*np.pi*f*dt)
ZS=np.zeros(NF)
for t,v in ATT:
    n0=CF(t); A=0.075*min(v,1.1)**1.6*section_gain(t)
    for j in range(-2,26):
        n=n0+j
        if 0<=n<NF: ZS[n]+= A*((j+2)/2*0.6 if j<0 else spring(j/60))
for t in [e['a'] for e in r4.EDL if 14.2<e['a']<15.9 or 20.6<e['a']<22.3]+[7.856,8.256,8.656,9.056]:
    n0=CF(t)
    for j in range(0,18):
        if n0+j<NF: ZS[n0+j]+=0.025*spring(j/60,7,0.06)
# spring shakes with rotation
SX=np.zeros(NF); SY=np.zeros(NF); ROT=np.zeros(NF)
def add_shake(t,A,ang,rot,n0=None,f=13,dec=0.085):
    n0=CF(t) if n0 is None else n0
    for j in range(20):
        n=n0+j
        if n>=NF: break
        s=np.exp(-j/60/dec)*np.cos(2*np.pi*f*j/60)
        SX[n]+=A*s*np.cos(np.radians(ang)); SY[n]+=A*s*np.sin(np.radians(ang))+A*0.2*s; ROT[n]+=rot*s
for t,A,ang in r4.SHK: add_shake(t,A*2.3,ang,1.6 if A>20 else 0.9)
for t0,t1 in [(14.256,15.856),(20.656,21.856)]:           # snare rolls: micro shake per 16th
    for k in range(int(round((t1-t0)/0.1))): add_shake(t0+0.1*k,12,90*(k%2),0.35,f=16,dec=0.045)
# snare snap (cool contrast) on backbeats in high-energy bars
SNAP=np.zeros(NF)
for t in [3.856,5.456,7.056,8.656,15.856,16.656,18.256,19.856,21.456,23.056,24.656]:
    n0=CF(t)
    for j in range(4):
        if n0+j<NF: SNAP[n0+j]=max(SNAP[n0+j],[1,.7,.4,.15][j])
# echo trail windows (impacts, whips, roll cuts)
ECHO={}
VIBE_LAND=[3.056,15.856,22.256]; VIBE_RELAND=[6.256,12.656,19.056]
for t,L in [(3.056,16),(15.856,18),(22.256,18),(9.456,10),(25.456,30)]:
    for j in range(L+6): ECHO[CF(t)+j]=0.95*max(0,1-j/(L+6))
for t in VIBE_RELAND:
    for j in range(12): ECHO[CF(t)+j]=max(ECHO.get(CF(t)+j,0),0.7*(1-j/12))
for t in [7.856,8.256,8.656,9.056]:
    for j in range(5): ECHO[CF(t)+j]=max(ECHO.get(CF(t)+j,0),0.55*(1-j/5))
for nc,(a,Ln) in r4.WHIP.items(): ECHO[nc]=max(ECHO.get(nc,0),0.7*Ln/70)
for e in r4.EDL:
    if 14.2<e['a']<15.9 or 20.6<e['a']<22.3:
        for j in range(4): ECHO[CF(e['a'])+j]=max(ECHO.get(CF(e['a'])+j,0),0.6*(1-j/4))
# 16th black/white flicker in the last beat of each snare roll
FLICK={}
for t0 in (15.456,21.456):
    for k in range(4): FLICK[CF(t0+0.1*k)]=k%2
# ---------------- vibe points (from the flow analysis)
DIVES=[(5.477,5.856,1.0),(11.870,12.256,0.8),(18.277,18.656,1.0),(24.681,25.056,0.8)]   # 808 falls an octave + downlifter
FALL=np.zeros(NF)
for a,b,g in DIVES:
    for n in range(CF(a),CF(b)):
        FALL[n]=g*((n-CF(a))/max(CF(b)-CF(a),1))**1.4
STUTTER=[[5.884,6.019,6.107,6.221],[12.287,12.348,12.409,12.47,12.568,12.632],[18.682,18.758,18.835,18.938,19.003,19.072],[25.137,25.198,25.259,25.323,25.388,25.453]]           # kick rolls without a paper-cut
STUT={}
for ks in STUTTER:
    fr=[CF(k) for k in ks]; end=CF(round(ks[0]/0.4)*0.4+0.4-0.144+0.0) 
    end=CF(min([x for x in (6.256,12.656,19.056,25.456) if x>ks[0]]))
    for i,f0 in enumerate(fr):
        f1=fr[i+1] if i+1<len(fr) else end
        for n in range(f0,f1): STUT[n]=(f0,n-f0)
KROLL={}
for ks in STUTTER:
    for i,k in enumerate(ks):
        for j in range(8):
            n=CF(k)+j
            if n<NF: ZS[n]+=0.035*spring(j/60,8,0.04)
        add_shake(k,22,0 if i%2 else 180,1.4,f=15,dec=0.05)
        for j in range(4): KROLL[CF(k)+j]=(i,j)
KCOL=[np.float32([1.25,0.75,0.55]),np.float32([0.55,0.75,1.35]),np.float32([0.9,1.25,0.7]),np.float32([1.3,0.9,1.25])]
RELAND={}
for t in VIBE_RELAND:
    for j in range(16): RELAND[CF(t)+j]=j
LIFTS=[4.33,6.11,8.73,23.53]                                                          # 808 slides up
for t in LIFTS:
    for j in range(16):
        n=CF(t)+j
        if n<NF: ZS[n]+=0.03*np.sin(np.pi*min(j/15,1))
GLITCH=set()
for t in [7.856,8.256,8.656,9.056]+[e['a'] for e in r4.EDL if 20.6<e['a']<22.3]:
    GLITCH.update({CF(t),CF(t)+1})
MELFL=[6.26,7.86,10.66,14.26,17.46,23.46]                                             # lead melody turns: light blooms
# rumble: smooth noise for bass-driven micro shake
_rn=np.random.RandomState(21); RUMX=np.convolve(_rn.normal(0,1,NF),np.ones(3)/3,'same'); RUMY=np.convolve(_rn.normal(0,1,NF),np.ones(3)/3,'same')
def glitch(img,n):
    r=np.random.RandomState(4000+n); out=img.copy(); y=0
    while y<H:
        h=int(r.randint(12,90)); dx=int(r.choice([-1,1])*r.randint(30,140)) if r.rand()<0.6 else 0
        if dx: out[y:y+h]=np.roll(img[y:y+h],dx,axis=1)
        y+=h
    b,g_,rr=cv2.split(out); out=cv2.merge([np.roll(b,-18,axis=1),g_,np.roll(rr,18,axis=1)])
    return out
# ---------------- paper-cut transitions on kick rolls 1 and 3
PCUT=[dict(t0=5.477,t1=5.856,img="v5/pc1.png",mask="v5/pc1_mask.npy",flips=[5.477,5.656],grade='teal',panels=['orange_dots','black_lines']),
      dict(t0=11.870,t1=12.256,img="v7/pc3.png",mask="v7/pc3_mask.npy",flips=[11.870,12.056],grade='warm',panels=['cream_dots','black_lines']),
      dict(t0=18.277,t1=18.656,img="v5/pc2.png",mask="v5/pc2_mask.npy",flips=[18.277,18.456],grade='red',panels=['red_dots','black_lines'])]
yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
def halftone(shape,cell,radius_map,fg,bg,angle=20):
    h,w=shape; a=np.radians(angle); u=(xx*np.cos(a)+yy*np.sin(a))[:h,:w]; v=(-xx*np.sin(a)+yy*np.cos(a))[:h,:w]
    du=(u%cell)-cell/2; dv=(v%cell)-cell/2; d=np.sqrt(du*du+dv*dv)
    m=np.clip((radius_map-d)/1.2+0.5,0,1)[...,None]
    return bg*(1-m)+fg*m
def panel(kind):
    grad=np.clip(1.15-np.sqrt(((xx-W*0.62)/W)**2+((yy-H*0.45)/H)**2)*1.6,0,1)
    C={'orange':np.float32([20,110,245]),'cream':np.float32([200,225,240]),'red':np.float32([30,30,200]),'deep_red':np.float32([20,15,120]),
       'black':np.float32([14,14,16]),'white':np.float32([238,240,242])}
    if kind=='orange_dots': return halftone((H,W),26,grad*13,C['black']*0+np.float32([10,40,120]),C['orange'])
    if kind=='cream_dots': return halftone((H,W),22,grad*11,np.float32([40,60,200]),C['cream'])
    if kind=='red_dots': return halftone((H,W),26,grad*13,C['black'],C['red'])
    if kind=='white_dots': return halftone((H,W),22,grad*11,np.float32([20,20,170]),C['white'])
    if kind=='black_dots': return halftone((H,W),24,grad*12,np.float32([30,30,190]),C['black'])
    if kind=='black_lines':
        im=np.zeros((H,W,3),np.float32)+C['black']; r=np.random.RandomState(9)
        for _ in range(90):
            a=r.rand()*6.283; r0=r.uniform(120,380); r1=r.uniform(1100,1500)
            cv2.line(im,(int(CX+r0*np.cos(a)),int(CY+r0*np.sin(a))),(int(CX+r1*np.cos(a)),int(CY+r1*np.sin(a))),(235,235,235),int(r.randint(1,5)),cv2.LINE_AA)
        return im
    return np.zeros((H,W,3),np.float32)+C.get(kind,C['red'])
for p in PCUT:
    src=cv2.resize(cv2.imread(p['img']),(W,H),interpolation=cv2.INTER_CUBIC)
    src=r4.grade(src,p['grade'],p['t0']).astype(np.float32)
    mk=np.load(p['mask']) if p['mask'] else np.load('v4/M_tw17.npy')[-1]
    m=cv2.resize(mk,(W,H)).astype(np.float32)/255; m=cv2.GaussianBlur(m,(0,0),1.2)
    # torn paper border: dilated mask with a noisy edge
    r=np.random.RandomState(3); noise=cv2.resize(r.rand(H//16,W//16).astype(np.float32),(W,H),interpolation=cv2.INTER_CUBIC)
    mb=(m>0.5).astype(np.uint8); far=cv2.distanceTransform(1-mb,cv2.DIST_L2,5)
    border=np.clip((22+14*noise-far)/1.5,0,1)*(1-m)
    shadow=cv2.GaussianBlur(np.maximum(m,border),(0,0),10)
    p['rgb']=src; p['m']=m; p['border']=border; p['shadow']=shadow
    p['bgs']=[panel(k) for k in p['panels']]
def affine_layer(arr,s,rot,dx,dy,interp=cv2.INTER_LINEAR):
    M=cv2.getRotationMatrix2D((CX,CY),rot,s); M[0,2]+=dx; M[1,2]+=dy
    return cv2.warpAffine(arr,M,(W,H),flags=interp,borderMode=cv2.BORDER_CONSTANT)
def cutout_over(base,p,s,rot,dx,dy,alpha=1.0):
    sh=affine_layer(p['shadow'],s,rot,dx+14,dy+18)[...,None]; bd=affine_layer(p['border'],s,rot,dx,dy)[...,None]
    m=affine_layer(p['m'],s,rot,dx,dy)[...,None]; rgb=affine_layer(p['rgb'],s,rot,dx,dy)
    out=base*(1-0.55*sh*alpha); out=out*(1-bd*alpha)+np.float32([244,246,248])*bd*alpha
    return out*(1-m*alpha)+rgb*m*alpha
def papercut_frame(n):
    for p in PCUT:
        a,b=CF(p['t0']),CF(p['t1'])
        if a<=n<b:
            fl=[CF(t) for t in p['flips']]; k=max(i for i,f in enumerate(fl) if f<=n); dt=(n-fl[k])/60
            u=(n-a)/max(b-a,1)
            s=(1.10-0.16*u**1.3)*(1+0.07*spring(dt,7,0.05)); rot=-5*u**1.2+(2 if k%2 else -2)*np.exp(-dt/0.06); dy=70*u**1.5
            bg=p['bgs'][k].copy()*(1-0.25*u)
            return cutout_over(bg,p,s,rot,0,dy)
    return None
def papercut_flyoff(n,base):
    for p in PCUT:
        b=CF(p['t1'])
        if b<=n<b+8:
            k=(n-b)/8; e=k**1.6
            return cutout_over(base,p,1+0.35*e,1.6+8*e,60*e,-260*e,alpha=1-e)
    return base
# ---------------- kinetic text
TXS={}
def txt(hh):
    if hh not in TXS:
        m,b=word_mask("ADMELIODAS",H=hh,stroke_frac=0.22,gap_frac=0.30); TXS[hh]=(m.astype(np.float32)/255,b)
    return TXS[hh]
LETTERS="ADMELIOS"
def letter_glyph(ch,hh):
    key=(ch,hh)
    if key not in TXS:
        m,b=word_mask(ch,H=hh,stroke_frac=0.22,gap_frac=0.30); TXS[key]=m.astype(np.float32)/255
    return TXS[key]
def draw_word(canvas_mask,hh,cy,per_letter,cx=CX,chars=None):
    """per_letter(i)->(alpha,dy,scale); chars optional override per slot"""
    m,boxes=txt(hh); tw=m.shape[1]; x0=int(cx-tw/2)
    for i,(a,b) in enumerate(boxes):
        al,dy,sc=per_letter(i)
        if al<=0.01: continue
        g=m[:,a:b] if chars is None else letter_glyph(chars[i],hh)
        gh,gw=g.shape; nh,nw=max(1,int(gh*sc)),max(1,int(gw*sc)); g=cv2.resize(g,(nw,nh))
        cxl=x0+(a+b)/2; xx0=int(cxl-nw/2); yy0=int(cy-nh/2+dy)
        xs,xe=max(xx0,0),min(xx0+nw,W); ys,ye=max(yy0,0),min(yy0+nh,H)
        if xe>xs and ye>ys: canvas_mask[ys:ye,xs:xe]=np.maximum(canvas_mask[ys:ye,xs:xe],g[ys-yy0:ye-yy0,xs-xx0:xe-xx0]*al)
def kinetic(f,n):
    t=n/60; M=np.zeros((H,W),np.float32); mode=None
    if 9.55<=t<12.5:                                  # letterbox bar: letters bounce on the hats (8ths)
        fade=min((t-9.55)/0.3,1,(12.5-t)/0.25)
        last8=0.256+0.2*np.floor((t-0.256)/0.2)
        def pl(i):
            dt=t-last8-i*0.012
            if dt<0: dt+=0.2
            return fade,-9*max(0,spring(dt,6,0.05))*(1 if dt<0.12 else 0),1.0
        draw_word(M,40,1011,pl); mode='white'
    elif 14.256<=t<15.83:                             # snare roll: scramble resolving to the name
        j=int((t-14.256)/0.1); r=np.random.RandomState(500+j); resolved=int(10*min(j/14,1))
        word="ADMELIODAS"; chars=[word[i] if i<resolved else LETTERS[r.randint(len(LETTERS))] for i in range(10)]
        sc=1+0.08*spring(t-(14.256+0.1*j),8,0.04)
        draw_word(M,96,CY,lambda i:(0.9,0,sc),chars=chars); mode='diff'
    elif 25.556<=t:                                   # sign-off: letters land on 16ths in the break
        def pl(i):
            dt=t-(25.556+0.1*i); 
            return (min(max(dt/0.08,0),1), 10*np.exp(-max(dt,0)/0.06) if dt>0 else 0, 1.0)
        draw_word(M,46,1011,pl); mode='white'
    if mode is None: return f
    if mode=='white':
        g=cv2.GaussianBlur(M,(0,0),4)*0.5
        f=255-(255-f)*(1-g[...,None]*np.float32([0.5,0.75,1.0])); return f*(1-M[...,None])+np.float32([240,242,245])*M[...,None]
    O=cv2.dilate((M>0.5).astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(9,9))).astype(np.float32)-(M>0.5)
    f=f*(1-M[...,None])+np.abs(235-f)*M[...,None]
    return f*(1-O[...,None])+np.float32([10,120,255])*O[...,None]
# ---------------- lens flare (anamorphic streak + glow + ghosts), screen-blended
hs,ws=H//2,W//2; ys2,xs2=np.mgrid[0:hs,0:ws].astype(np.float32)
def flare(f,px,py,s):
    if s<0.02: return f
    px2,py2=px/2,py/2; L=np.zeros((hs,ws,3),np.float32)
    streak=np.exp(-((ys2-py2)/2.2)**2)*np.exp(-np.abs(xs2-px2)/420)
    glow=np.exp(-(((xs2-px2)**2+(ys2-py2)**2)/(2*38**2)))
    L+=streak[...,None]*np.float32([1.0,0.65,0.35])*1.2+glow[...,None]*np.float32([0.75,0.85,1.0])
    for k,(fr,rad,col) in enumerate([(0.5,22,(0.4,0.8,1.0)),(1.3,36,(1.0,0.6,0.4)),(1.7,14,(0.6,1.0,0.6))]):
        gx=ws/2+(ws/2-px2)*fr; gy=hs/2+(hs/2-py2)*fr
        L+=np.exp(-(((xs2-gx)**2+(ys2-gy)**2)/(2*rad**2)))[...,None]*np.float32(col)*0.25
    L=cv2.resize(np.clip(L*s,0,1.5),(W,H))
    return 255-(255-f)*(1-np.clip(L,0,1))
def brightest(f):
    sm=cv2.GaussianBlur(cv2.resize(cv2.cvtColor(f.astype(np.uint8),cv2.COLOR_BGR2GRAY),(160,90)),(0,0),3)
    y,x=np.unravel_index(np.argmax(sm),sm.shape); return x*W/160,y*H/90
FLARE=np.zeros(NF)
for t in (3.056,15.856,22.256):
    for j in range(14):
        if CF(t)+j<NF: FLARE[CF(t)+j]=max(FLARE[CF(t)+j],1.3*np.exp(-j/7))
for t,v in ATT:
    if section_gain(t)>=1:
        for j in range(8):
            if CF(t)+j<NF: FLARE[CF(t)+j]=max(FLARE[CF(t)+j],0.4*np.exp(-j/3))
for t in MELFL:
    for j in range(12):
        if CF(t)+j<NF: FLARE[CF(t)+j]=max(FLARE[CF(t)+j],0.5*np.exp(-j/5))
for t in VIBE_RELAND:
    for j in range(10):
        if CF(t)+j<NF: FLARE[CF(t)+j]=max(FLARE[CF(t)+j],0.6*np.exp(-j/4))
# halftone bursts at impacts + light halftone in phrase B
HTB={}
for t in (3.056,15.856,22.256):
    for j in range(9): HTB[CF(t)+j]=0.42*(1-j/9)
def halftone_overlay(f,amt,cell=14,dark=True):
    g=cv2.cvtColor(np.clip(f,0,255).astype(np.uint8),cv2.COLOR_BGR2GRAY).astype(np.float32)/255
    rad=(1-g if dark else g)*cell*0.55
    dots=halftone((H,W),cell,rad,np.float32([0,0,0]),np.float32([1,1,1]),angle=45)[...,0]   # 0 on dots
    return f*(1-amt*(1-dots[...,None])) if dark else 255-(255-f)*(1-amt*(1-dots[...,None]))
# ---------------- main frame
prev_geo=deque(maxlen=6); state={'tx':0,'ty':0,'z':1}
def render(n):
    t=n/60; k=r4.slot_of(n); I=r4.intensity(t); e=r4.EDL[k]
    pc=papercut_frame(n)
    if pc is not None: img=pc
    elif n in STUT: img=r4.slot_image(k,STUT[n][0]); img=img+255*0.10*max(0,1-STUT[n][1]/2)
    else: img=r4.slot_image(k,n)
    img=papercut_flyoff(n,img)
    if r4.FLASH9-3<=n<=r4.FLASH9+3: w=1-abs(n-r4.FLASH9)/4; img=img*(1-w)+255*w
    # audio-reactive grade: 808 body -> saturation/contrast, attack -> exposure, snare -> cool snap, bass fade -> colour drain
    sg_=section_gain(t); bass=BASS[n]
    satf=1+0.22*(bass-0.35)*sg_; conf=1+0.10*bass*sg_+0.12*SNAP[n]*sg_
    if 15.0<=t<15.85: satf*=float(np.clip(bass/0.45,0.12,1))
    satf*=1-0.45*FALL[n]
    expo=1+0.09*ATTENV[n]*max(sg_,0.4)
    g=cv2.cvtColor(np.clip(img,0,255).astype(np.uint8),cv2.COLOR_BGR2GRAY).astype(np.float32)[...,None]
    img=g+(img-g)*satf; img=(img-118)*conf+118; img=img*expo
    if SNAP[n]>0: img=img+np.float32([10,4,-4])*SNAP[n]*sg_
    img=np.clip(img,0,255).astype(np.uint8)
    # geometry: spring zoom + push + spring shake with rotation + RGB split
    u=min(max(t-e['o0'],0)/e['D'],1); push=0.04*u if e['D']>=1.5 else 0.015*u
    if e['grade']=='title': push=0.10*u
    z=(1+push)*(1+ZS[n]+0.012*bass*sg_)
    tx,ty,rot=SX[n],SY[n],ROT[n]
    z*=1-0.02*FALL[n]; rot+=1.0*FALL[n]
    if n in RELAND: j=RELAND[n]; z*=1+0.28*np.exp(-j/4.0)*np.cos(2*np.pi*4.5*j/60)
    rum=3.5*max(bass-0.3,0)*sg_; tx+=rum*RUMX[n]; ty+=rum*RUMY[n]
    sp=float(np.clip((0.5+5.0*max(bass-0.35,0)/0.65)*sg_*I+90*max(ZS[n],0)+6*r4.build_amt(t)+3*SNAP[n]+10*FALL[n]+(14*np.exp(-RELAND[n]/4) if n in RELAND else 0),0,22))
    M=cv2.getRotationMatrix2D((CX,CY),rot,z); M[0,2]+=tx; M[1,2]+=ty
    ch=[]
    for ci,off in ((0,-sp),(1,0.0),(2,sp)):
        M2=M.copy(); M2[0,2]+=off; M2[1,2]+=off*0.25
        ch.append(cv2.warpAffine(img[...,ci],M2,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101))
    img=cv2.merge(ch)
    # motion blur from our own camera motion (direction of travel) + zoom speed
    vx,vy,dz=tx-state['tx'],ty-state['ty'],z-state['z']; state.update(tx=tx,ty=ty,z=z)
    vm=np.hypot(vx,vy)
    if vm>2.5 and n not in r4.WHIP:
        h=cv2.resize(img,(W//2,H//2)); h=cv2.filter2D(h,-1,r4.line_kernel(min(vm*0.45,24),np.degrees(np.arctan2(vy,vx))),borderType=cv2.BORDER_REFLECT); img=cv2.resize(h,(W,H))
    if abs(dz)>0.004: img=np.clip(r4.zblur(img,min(abs(dz)*2.5,0.05)),0,255).astype(np.uint8)
    if n in r4.NEG:
        gg=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY).astype(np.float32); gg=np.clip((gg-95)*2.5,0,255); gg=255-gg if r4.NEG[n]==0 else gg; img=cv2.merge([gg.astype(np.uint8)]*3)
    elif n in FLICK:
        gg=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY).astype(np.float32); gg=np.clip((gg-80)*2.2,0,255); gg=255-gg if FLICK[n]==0 else gg*0.25; img=cv2.merge([gg.astype(np.uint8)]*3)
    elif n in KROLL:
        i,j=KROLL[n]
        if j==0:                                    # shutter: hard dark frame
            img=(img.astype(np.float32)*0.12).astype(np.uint8)
        elif j==1 and i%2==0:                       # negative blend flash
            ff=img.astype(np.float32); img=np.clip(np.abs(255-ff)*0.85+ff*0.15,0,255).astype(np.uint8)
        else:
            ff=img.astype(np.float32); gg=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY).astype(np.float32)[...,None]
            ff=(gg+(ff-gg)*1.6)*KCOL[i%4]; img=np.clip((ff-128)*1.25+128,0,255).astype(np.uint8)
        if j<=2: img=glitch(img,n) if i%3==2 else img
    elif n in GLITCH: img=glitch(img,n)
    elif n in r4.STROBE:
        gg=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY).astype(np.float32); gg=np.clip((gg-70)*1.9,0,255).astype(np.uint8); img=cv2.merge([gg,gg,gg])
    elif n in r4.WHIP:
        a_,Ln=r4.WHIP[n]; h=cv2.resize(img,(W//2,H//2)); h=cv2.filter2D(h,-1,r4.line_kernel(Ln/2,a_),borderType=cv2.BORDER_REFLECT); img=cv2.resize(h,(W,H))
    b_=r4.build_amt(t)
    if b_>0.02: img=np.clip(r4.zblur(img,0.06*b_**1.3),0,255).astype(np.uint8)
    f=img.astype(np.float32)
    # echo trails (lighten with decaying previous frames)
    if n in ECHO and len(prev_geo):
        w=ECHO[n]
        for j,pf in enumerate(reversed(prev_geo)):
            f=np.maximum(f,pf*(w*0.78**j))
    prev_geo.append(img.astype(np.float32))
    # glow + leaks (screen), tied to the 808
    sm=cv2.resize(np.clip(f,0,255).astype(np.uint8),(480,270),interpolation=cv2.INTER_AREA).astype(np.float32)
    gI=(0.07+0.38*bass*sg_)*I+3*max(ZS[n],0)+0.2*b_+0.15*ATTENV[n]*sg_
    hi=np.clip((sm-140)*2.2,0,255); hi=(cv2.GaussianBlur(hi,(0,0),9)+0.5*cv2.GaussianBlur(hi,(0,0),22))*np.float32([0.8,0.92,1.0])*gI
    add=cv2.resize(np.clip(hi,0,255),(W,H))
    if b_>0.02: add=np.clip(add+r4.leak(t)*255*0.65*b_,0,255)
    f=255-(255-f)*(255-add)/255
    # lens flares: impacts and strong 808 hits; brightness follows the lead melody; chainsaw-head flare on the title
    fs=FLARE[n]*(0.7+0.5*MEL[n])
    if e['grade']=='title': 
        mo=r4.orange_mask(np.clip(f,0,255).astype(np.uint8))[...,0]
        if mo.sum()>500:
            ys_,xs_=np.nonzero(mo>0.5); f=flare(f,float(xs_.mean()),float(ys_.mean()),0.25+0.55*bass)
    if fs>0.02: px,py=brightest(f); f=flare(f,px,py,fs)
    # halftone: impact bursts; light dots in the human section pulsing with the 808
    if n in HTB: f=halftone_overlay(f,HTB[n],cell=16)
    if 9.6<=t<12.6: f=halftone_overlay(f,0.10+0.10*bass,cell=10+int(4*bass),dark=True)
    if n in r4.SPEEDL: f=255-(255-f)*(1-r4.SPL[n%3][...,None]*0.75)
    if n in r4.WHITEOUT: f=f*(1-r4.WHITEOUT[n])+255*r4.WHITEOUT[n]
    vig=0.30+0.12*bass*sg_
    f=f*np.clip(1-vig*(((xx-CX)/CX)**2+((yy-CY)/CY)**2)**1.2,0.5,1)[...,None]
    gr=cv2.resize(np.random.RandomState(n+77).normal(0,1,(270,480)).astype(np.float32),(W,H))*(5.5+3*min(env('hats')[n],1))
    f=np.clip(f+gr[...,None],0,255)
    lb=r4.letterbox(n) if t<25.4 else int(150*min(max((t-25.6)/1.2,0),1)**1.5)
    if lb>0: f[:lb]=0; f[H-lb:]=0
    f=r4.dust(np.clip(f,0,255).astype(np.uint8),n).astype(np.float32)
    if 24.656<=t:
        mo=r4.orange_mask(np.clip(f,0,255).astype(np.uint8))
        heat=cv2.GaussianBlur(mo[...,0],(0,0),18)[...,None]*(0.35+0.5*min(max((t-25.0)/1.0,0),1))
        f=255-(255-f)*(1-np.clip(heat,0,1)*np.float32([0.35,0.6,1.0]))
    if t>=26.0: f=f*max(0,1-(t-26.0))**1.3
    return np.clip(f,0,255).astype(np.uint8)
if __name__=="__main__":
    if sys.argv[1]=="test":
        for s in sys.argv[2:]:
            n=int(s)
            for m in range(max(183,n-7),n): render(m)       # warm the echo/motion state
            cv2.imwrite(f"v7/t_{s}.png",render(n)); print("ok",s,flush=True)
    else:
        out=sys.argv[2]; NI=183
        intro=subprocess.Popen(["ffmpeg","-loglevel","error","-i","v7/intro4.mp4","-frames:v",str(NI),"-f","rawvideo","-pix_fmt","bgr24","-"],stdout=subprocess.PIPE)
        cmd=["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","bgr24","-s",f"{W}x{H}","-r","60","-i","-","-i","music_trim.wav","-map","0:v","-map","1:a",
             "-c:v","libx264","-preset","veryfast","-crf","17","-pix_fmt","yuv420p","-c:a","aac","-b:a","256k","-af","afade=t=out:st=26:d=1","-shortest","-movflags","+faststart",out]
        p=subprocess.Popen(cmd,stdin=subprocess.PIPE); t0=time.time()
        for n in range(NF):
            fr=intro.stdout.read(W*H*3) if n<NI else render(n).tobytes()
            p.stdin.write(fr)
            if n%60==0: print(f"frame {n}/{NF} {time.time()-t0:.0f}s",flush=True)
        p.stdin.close(); p.wait(); print("done",time.time()-t0)
