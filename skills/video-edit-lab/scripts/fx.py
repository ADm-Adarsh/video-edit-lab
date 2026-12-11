"""Reusable AMV effects (numpy/OpenCV, BGR uint8/float32 frames, any resolution).
from fx import *   — every function is independent; tune strengths per edit.
Chain order used in practice:
 source -> grade -> audio grade -> geometry(zoom*spring*push, rotation, shake, rumble)+RGB split -> camera motion blur / zoom blur
 -> one of {negative, kick-roll look, glitch, strobe, whip} -> build zoom blur -> echo trail -> glow+leaks(screen) -> flare
 -> halftone -> speed lines -> white-out -> vignette -> grain -> letterbox -> dust -> fades"""
import os, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
# ---------------- timing helpers
def cut_frame(t,fps=60): return int(np.ceil((t-1/fps)*fps))          # anticipatory: 1 frame early
def spring(dt,f=5.5,dec=0.075): return float(np.exp(-dt/dec)*np.cos(2*np.pi*f*dt)) if dt>=0 else 0.0
def spring_track(n_frames,events,amp_fn,f=5.5,dec=0.075,rise=2,fps=60,length=26):
    """events=[(t,strength)] -> per-frame additive curve (zoom punches). amp_fn(strength,t)->amplitude"""
    z=np.zeros(n_frames)
    for t,v in events:
        n0=cut_frame(t,fps); A=amp_fn(v,t)
        for j in range(-rise,length):
            n=n0+j
            if 0<=n<n_frames: z[n]+=A*((j+rise)/rise*0.6 if j<0 else spring(j/fps,f,dec))
    return z
def shake_track(n_frames,events,fps=60,f=13,dec=0.085,length=20):
    """events=[(t,amp_px,angle_deg,rot_deg)] -> sx,sy,rot arrays (decaying directional springs)"""
    sx=np.zeros(n_frames); sy=np.zeros(n_frames); ro=np.zeros(n_frames)
    for t,A,ang,rot in events:
        n0=cut_frame(t,fps)
        for j in range(length):
            n=n0+j
            if n>=n_frames: break
            s=np.exp(-j/fps/dec)*np.cos(2*np.pi*f*j/fps)
            sx[n]+=A*s*np.cos(np.radians(ang)); sy[n]+=A*s*np.sin(np.radians(ang))+0.2*A*s; ro[n]+=rot*s
    return sx,sy,ro
def decay_env(n_frames,events,tau_frames=3,fps=60,cap=1.1):
    e=np.zeros(n_frames)
    for t,v in events:
        n0=cut_frame(t,fps)
        for j in range(int(tau_frames*4)):
            if n0+j<n_frames: e[n0+j]=max(e[n0+j],min(v,cap)*np.exp(-j/tau_frames))
    return e
# ---------------- geometry
def transform_rgb_split(img,zoom,rot,tx,ty,split_px):
    H,W=img.shape[:2]; M=cv2.getRotationMatrix2D((W/2,H/2),rot,zoom); M[0,2]+=tx; M[1,2]+=ty; ch=[]
    for c,off in ((0,-split_px),(1,0.0),(2,split_px)):
        M2=M.copy(); M2[0,2]+=off; M2[1,2]+=off*0.25
        ch.append(cv2.warpAffine(img[...,c],M2,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101))
    return cv2.merge(ch)
def line_kernel(L,ang):
    L=max(3,int(L)|1); k=np.zeros((L,L),np.float32); c=L//2; dx,dy=np.cos(np.radians(ang)),np.sin(np.radians(ang))
    cv2.line(k,(int(round(c-dx*c)),int(round(c-dy*c))),(int(round(c+dx*c)),int(round(c+dy*c))),1.0,1); return k/max(k.sum(),1e-6)
def directional_blur(img,length,angle):            # whip pans + camera motion blur (half-res for speed)
    H,W=img.shape[:2]; h=cv2.resize(img,(W//2,H//2)); h=cv2.filter2D(h,-1,line_kernel(length/2,angle),borderType=cv2.BORDER_REFLECT); return cv2.resize(h,(W,H))
def whip_frames(cut_n,angle,peak=100):            # {frame:(angle,len)} 6 in, peak on cut, 6 out
    return {cut_n+j:(angle,int(peak*(1-abs(j)/7)**1.5)) for j in range(-6,7) if int(peak*(1-abs(j)/7)**1.5)>=6}
def zoom_blur(img,amount,steps=6):
    H,W=img.shape[:2]; h=cv2.resize(img,(W//2,H//2)).astype(np.float32); acc=np.zeros_like(h)
    for s in np.linspace(0,amount,steps):
        z=1+s; acc+=cv2.warpAffine(h,np.float32([[z,0,W/4-z*W/4],[0,z,H/4-z*H/4]]),(W//2,H//2),borderMode=cv2.BORDER_REFLECT_101)
    return np.clip(cv2.resize(acc/steps,(W,H)),0,255).astype(np.uint8)
# ---------------- impact / glitch
def negative_frame(img,first=True):                # 2-frame impact: inverted hi-contrast B&W, then hi-contrast B&W
    g=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY).astype(np.float32); g=np.clip((g-95)*2.5,0,255); g=255-g if first else g
    return cv2.merge([g.astype(np.uint8)]*3)
def strobe_bw(img,dark=False):
    g=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY).astype(np.float32); g=np.clip((g-75)*2.0,0,255); g=g*0.25 if dark else g
    return cv2.merge([g.astype(np.uint8)]*3)
def glitch(img,seed,max_shift=140,rgb=18):
    r=np.random.RandomState(seed); out=img.copy(); H=img.shape[0]; y=0
    while y<H:
        h=int(r.randint(12,90))
        if r.rand()<0.6: out[y:y+h]=np.roll(img[y:y+h],int(r.choice([-1,1])*r.randint(30,max_shift)),axis=1)
        y+=h
    b,g,rr=cv2.split(out); return cv2.merge([np.roll(b,-rgb,axis=1),g,np.roll(rr,rgb,axis=1)])
KROLL_COLS=[np.float32([1.25,0.75,0.55]),np.float32([0.55,0.75,1.35]),np.float32([0.9,1.25,0.7]),np.float32([1.3,0.9,1.25])]
def kick_roll_look(img,kick_index,frame_in_kick,seed):
    """per kick: f0 shutter, f1 negative blend (alternate kicks), else colour flip; glitch every 3rd kick"""
    f=img.astype(np.float32)
    if frame_in_kick==0: return (f*0.12).astype(np.uint8)
    if frame_in_kick==1 and kick_index%2==0: out=np.abs(255-f)*0.85+f*0.15
    else:
        g=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY).astype(np.float32)[...,None]; out=((g+(f-g)*1.6)*KROLL_COLS[kick_index%4]-128)*1.25+128
    out=np.clip(out,0,255).astype(np.uint8)
    return glitch(out,seed) if kick_index%3==2 and frame_in_kick<=2 else out
def echo(cur,history,weight,decay=0.78):          # lighten-blend trail; history = list of previous frames (float32)
    f=cur.astype(np.float32)
    for j,p in enumerate(reversed(history)): f=np.maximum(f,p*(weight*decay**j))
    return f
# ---------------- grade
def curve(x,shadow_tint,high_tint,lift=0.0):
    y=np.clip((x-0.03)/0.95,0,1)**0.90; y=y+0.16*(y-0.5)*(1-np.abs(2*y-1))*2; y=np.clip(y,0,1); y=np.clip(y+shadow_tint*(1-y)**2+high_tint*y**2,0,1); return lift+(1-lift)*y
_x=np.linspace(0,1,256,dtype=np.float32)
def lut(b,g,r): return (np.stack([b,g,r],-1)*255).astype(np.uint8).reshape(256,1,3)
LUTS=dict(teal_orange=lut(curve(_x,.03,-.03),curve(_x,.012,0),curve(_x,-.018,.03)),
          warm_faded=lut(curve(_x,-.02,-.04,.05),curve(_x,0,-.01,.05),curve(_x,.02,.02,.06)),
          cold=lut(curve(_x,.05,0,.06),curve(_x,.02,-.01,.05),curve(_x,-.01,-.03,.04)))
def saturate(img,s): g=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY); return cv2.addWeighted(img,s,cv2.merge([g,g,g]),1-s,0)
def grade(img,name):
    if name=='teal_orange': return saturate(cv2.LUT(img,LUTS[name]),1.18)
    if name=='warm_faded': return saturate(cv2.LUT(img,LUTS[name]),0.75)
    if name=='cold': return saturate(cv2.LUT(img,LUTS[name]),0.4)
    if name=='red_black':
        g=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY).astype(np.float32)/255; g=np.clip((g-0.08)/0.86,0,1)**1.15
        out=np.stack([g**2.3*0.85,g**1.9*0.9,g],-1)*255; return np.clip(out*0.82+grade(img,'teal_orange').astype(np.float32)*0.18,0,255).astype(np.uint8)
    if name=='mono_pop':                               # B&W with orange kept
        t=grade(img,'teal_orange'); g=cv2.cvtColor(t,cv2.COLOR_BGR2GRAY); g3=cv2.merge([g,g,g]).astype(np.float32); m=hue_mask(img)
        return np.clip(g3*(1-m)+saturate(t,1.35).astype(np.float32)*m,0,255).astype(np.uint8)
    return img
def hue_mask(img,h0=4,h1=24,smin=90,vmin=60):     # default = orange
    hsv=cv2.cvtColor(img,cv2.COLOR_BGR2HSV); m=((hsv[...,0]>=h0)&(hsv[...,0]<=h1)&(hsv[...,1]>=smin)&(hsv[...,2]>=vmin)).astype(np.float32)
    return cv2.GaussianBlur(m,(0,0),2)[...,None]
def audio_grade(img,bass,attack,snare,gain=1.0,drain=0.0):
    """bass: 808 envelope 0..1 -> saturation/contrast; attack -> exposure pump; snare -> cool snap; drain 0..1 removes colour"""
    f=img.astype(np.float32); g=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY).astype(np.float32)[...,None]
    sat=(1+0.22*(bass-0.35)*gain)*(1-drain); con=1+0.10*bass*gain+0.12*snare*gain
    f=g+(f-g)*sat; f=(f-118)*con+118; f=f*(1+0.09*attack*max(gain,0.4)); f=f+np.float32([10,4,-4])*snare*gain
    return np.clip(f,0,255).astype(np.uint8)
# ---------------- light / texture (screen blends)
def screen(base,layer): return 255-(255-base.astype(np.float32))*(255-np.clip(layer,0,255))/255
def glow(img,intensity,thresh=140):
    H,W=img.shape[:2]; sm=cv2.resize(img,(480,270),interpolation=cv2.INTER_AREA).astype(np.float32)
    hi=np.clip((sm-thresh)*2.2,0,255); hi=(cv2.GaussianBlur(hi,(0,0),9)+0.5*cv2.GaussianBlur(hi,(0,0),22))*np.float32([0.8,0.92,1.0])*intensity
    return screen(img,cv2.resize(hi,(W,H)))
def light_leak(shape,t,amount,colors=((40,140,255),(60,60,235),(30,200,255))):
    H,W=shape[:2]; gx,gy=np.meshgrid(np.linspace(0,1,480,dtype=np.float32),np.linspace(0,1,270,dtype=np.float32)); L=np.zeros((270,480,3),np.float32)
    for i,c in enumerate(colors):
        cx=0.5+0.55*np.sin(0.9*t+i*2.1); cy=0.5+0.4*np.cos(0.6*t+i*1.3); r=0.16+0.05*i
        L+=np.exp(-(((gx-cx)*1.78)**2+(gy-cy)**2)/(2*r*r))[...,None]*np.float32(c)/255
    return cv2.resize(L,(W,H))*255*amount
def lens_flare(base,px,py,strength):
    H,W=base.shape[:2]; hs,ws=H//2,W//2; ys,xs=np.mgrid[0:hs,0:ws].astype(np.float32); x2,y2=px/2,py/2; L=np.zeros((hs,ws,3),np.float32)
    L+=(np.exp(-((ys-y2)/2.2)**2)*np.exp(-np.abs(xs-x2)/420))[...,None]*np.float32([1.0,0.65,0.35])*1.2
    L+=np.exp(-(((xs-x2)**2+(ys-y2)**2)/(2*38**2)))[...,None]*np.float32([0.75,0.85,1.0])
    for fr,rad,col in ((0.5,22,(0.4,0.8,1.0)),(1.3,36,(1.0,0.6,0.4)),(1.7,14,(0.6,1.0,0.6))):
        gx=ws/2+(ws/2-x2)*fr; gy=hs/2+(hs/2-y2)*fr; L+=np.exp(-(((xs-gx)**2+(ys-gy)**2)/(2*rad**2)))[...,None]*np.float32(col)*0.25
    L=cv2.resize(np.clip(L*strength,0,1),(W,H)); return 255-(255-base.astype(np.float32))*(1-L)
def brightest_point(img):
    H,W=img.shape[:2]; sm=cv2.GaussianBlur(cv2.resize(cv2.cvtColor(np.clip(img,0,255).astype(np.uint8),cv2.COLOR_BGR2GRAY),(160,90)),(0,0),3)
    y,x=np.unravel_index(np.argmax(sm),sm.shape); return x*W/160,y*H/90
def halftone_dots(shape,cell,radius_map,fg,bg,angle=20):
    H,W=shape[:2]; yy,xx=np.mgrid[0:H,0:W].astype(np.float32); a=np.radians(angle)
    u=xx*np.cos(a)+yy*np.sin(a); v=-xx*np.sin(a)+yy*np.cos(a); d=np.hypot((u%cell)-cell/2,(v%cell)-cell/2)
    m=np.clip((radius_map-d)/1.2+0.5,0,1)[...,None]; return np.float32(bg)*(1-m)+np.float32(fg)*m
def halftone_overlay(base,amount,cell=14):        # dark dots sized by darkness, multiplied in
    g=cv2.cvtColor(np.clip(base,0,255).astype(np.uint8),cv2.COLOR_BGR2GRAY).astype(np.float32)/255
    dots=halftone_dots(base.shape,cell,(1-g)*cell*0.55,(0,0,0),(1,1,1),45)[...,0]
    return base.astype(np.float32)*(1-amount*(1-dots[...,None]))
def speed_lines(shape,seed=40,n=70):
    H,W=shape[:2]; r=np.random.RandomState(seed); im=np.zeros((H,W),np.uint8); cx,cy=W/2,H/2
    for _ in range(n):
        a=r.rand()*6.283; r0=r.uniform(0.13,0.27)*W; r1=r.uniform(0.47,0.68)*W
        cv2.line(im,(int(cx+r0*np.cos(a)),int(cy+r0*np.sin(a))),(int(cx+r1*np.cos(a)),int(cy+r1*np.sin(a))),255,int(r.randint(1,4)),cv2.LINE_AA)
    return cv2.GaussianBlur(im,(0,0),1.2).astype(np.float32)/255
def vignette(base,strength):
    H,W=base.shape[:2]; yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
    return base*np.clip(1-strength*(((xx-W/2)/(W/2))**2+((yy-H/2)/(H/2))**2)**1.2,0.5,1)[...,None]
def grain(base,seed,amount=6.0):
    H,W=base.shape[:2]; g=cv2.resize(np.random.RandomState(seed).normal(0,1,(270,480)).astype(np.float32),(W,H))*amount
    return np.clip(base.astype(np.float32)+g[...,None],0,255)
def dust(img,seed):
    r=np.random.RandomState(1000+seed); H,W=img.shape[:2]
    if r.rand()<0.45:
        ov=np.zeros((H,W),np.uint8)
        for _ in range(r.randint(1,4)):
            x0,y0=r.randint(0,W),r.randint(0,H); L=r.randint(6,36); a=r.rand()*6.28
            cv2.line(ov,(x0,y0),(int(x0+L*np.cos(a)),int(y0+L*np.sin(a))),255,1,cv2.LINE_AA)
        img=cv2.add(img,cv2.merge([ov//3]*3))
    return img
def letterbox(img,bar_px):
    if bar_px>0: img[:bar_px]=0; img[-bar_px:]=0
    return img
# ---------------- masks (no AI): polygon seed -> grabCut -> optical-flow propagation
K=lambda r:cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(r,r))
def refine_mask(img,seed,er=15,dl=21,holes=None,min_area=500):
    """img 960x540 BGR, seed uint8 polygon mask; holes = list of polygons to force background (sky/smoke between limbs)"""
    if holes:
        for h in holes: cv2.fillPoly(seed,[np.array(h,np.int32)],0)
    sure=cv2.erode(seed,K(er)); band=cv2.dilate(seed,K(dl))
    gc=np.full(seed.shape,cv2.GC_BGD,np.uint8); gc[band>0]=cv2.GC_PR_BGD; gc[seed>0]=cv2.GC_PR_FGD; gc[sure>0]=cv2.GC_FGD
    cv2.grabCut(img,gc,None,np.zeros((1,65)),np.zeros((1,65)),3,cv2.GC_INIT_WITH_MASK)
    m=np.where((gc==1)|(gc==3),255,0).astype(np.uint8); m=cv2.morphologyEx(m,cv2.MORPH_OPEN,K(3)); m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,K(5))
    n,lab,st,_=cv2.connectedComponentsWithStats(m); keep=np.zeros_like(m)
    for i in range(1,n):
        if st[i,cv2.CC_STAT_AREA]>min_area: keep[lab==i]=255
    if holes:
        for h in holes: cv2.fillPoly(keep,[np.array(h,np.int32)],0)
    return cv2.erode(keep,K(3))
def propagate_masks(frames,k,key_mask):
    """frames: list of 960x540 BGR; key_mask at index k -> masks for all frames (DIS flow both ways + grabCut per frame)"""
    dis=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); G=[cv2.cvtColor(f,cv2.COLOR_BGR2GRAY) for f in frames]
    gx,gy=np.meshgrid(np.arange(frames[0].shape[1],dtype=np.float32),np.arange(frames[0].shape[0],dtype=np.float32)); M=[None]*len(frames); M[k]=key_mask
    for rng,stp in ((range(k+1,len(frames)),-1),(range(k-1,-1,-1),1)):
        for i in rng:
            fl=dis.calc(G[i],G[i+stp],None); w=cv2.remap(M[i+stp],(gx+fl[...,0]).astype(np.float32),(gy+fl[...,1]).astype(np.float32),cv2.INTER_LINEAR)
            M[i]=refine_mask(frames[i],((w>127)*255).astype(np.uint8),er=11,dl=15)
    return M
def grid_overlay(img,step=40):                    # trace polygons on this
    g=img.copy()
    for x in range(0,g.shape[1],step): cv2.line(g,(x,0),(x,g.shape[0]),(0,255,255) if x%(2*step)==0 else (0,120,120),1); cv2.putText(g,str(x),(x+2,12),0,0.4,(0,255,255),1) if x%(2*step)==0 else None
    for y in range(0,g.shape[0],step): cv2.line(g,(0,y),(g.shape[1],y),(0,255,255) if y%(2*step)==0 else (0,120,120),1); cv2.putText(g,str(y),(2,y+12),0,0.4,(0,255,255),1) if y%(2*step)==0 else None
    return g
# ---------------- paper-cut transition
def papercut_assets(img_full,mask_full,seed=3,border_px=22,rough=14):
    """img_full BGR at output size, mask float 0..1 at output size -> dict(rgb,m,border,shadow)"""
    H,W=mask_full.shape; r=np.random.RandomState(seed); noise=cv2.resize(r.rand(H//16,W//16).astype(np.float32),(W,H),interpolation=cv2.INTER_CUBIC)
    mb=(mask_full>0.5).astype(np.uint8); far=cv2.distanceTransform(1-mb,cv2.DIST_L2,5)
    border=np.clip((border_px+rough*noise-far)/1.5,0,1)*(1-mask_full); shadow=cv2.GaussianBlur(np.maximum(mask_full,border),(0,0),10)
    return dict(rgb=img_full.astype(np.float32),m=mask_full,border=border,shadow=shadow)
def _aff(arr,s,rot,dx,dy):
    H,W=arr.shape[:2]; M=cv2.getRotationMatrix2D((W/2,H/2),rot,s); M[0,2]+=dx; M[1,2]+=dy; return cv2.warpAffine(arr,M,(W,H),borderMode=cv2.BORDER_CONSTANT)
def papercut_over(base,p,s=1.0,rot=0.0,dx=0,dy=0,alpha=1.0,paper=(244,246,248)):
    sh=_aff(p['shadow'],s,rot,dx+14,dy+18)[...,None]; bd=_aff(p['border'],s,rot,dx,dy)[...,None]; m=_aff(p['m'],s,rot,dx,dy)[...,None]; rgb=_aff(p['rgb'],s,rot,dx,dy)
    out=base.astype(np.float32)*(1-0.55*sh*alpha); out=out*(1-bd*alpha)+np.float32(paper)*bd*alpha; return out*(1-m*alpha)+rgb*m*alpha
def papercut_dive_pose(u,dt_since_swap,swap_index):
    """u 0..1 through an 808 dive: cutout fills screen then sinks/shrinks/tilts with the falling bass"""
    s=(1.10-0.16*u**1.3)*(1+0.07*spring(dt_since_swap,7,0.05)); rot=-5*u**1.2+(2 if swap_index%2 else -2)*np.exp(-dt_since_swap/0.06); return s,rot,0,70*u**1.5
def papercut_flyoff(base,p,k):                    # k 0..1 over ~8 frames on the next downbeat
    e=k**1.6; return papercut_over(base,p,1+0.35*e,1.6+8*e,60*e,-260*e,alpha=1-e)
def panel(shape,kind):
    H,W=shape[:2]; yy,xx=np.mgrid[0:H,0:W].astype(np.float32); grad=np.clip(1.15-np.sqrt(((xx-W*0.62)/W)**2+((yy-H*0.45)/H)**2)*1.6,0,1)
    P=dict(orange_dots=((10,40,120),(20,110,245),26),cream_dots=((40,60,200),(200,225,240),22),red_dots=((14,14,16),(30,30,200),26),
           white_dots=((20,20,170),(238,240,242),22),black_dots=((30,30,190),(14,14,16),24))
    if kind in P: fg,bg,c=P[kind]; return halftone_dots(shape,c,grad*c/2,fg,bg)
    if kind=='speed_lines':
        sl=speed_lines(shape,9,90); return np.float32([14,14,16])*(1-sl[...,None])+235*sl[...,None]
    return np.zeros((H,W,3),np.float32)+np.float32(kind if isinstance(kind,tuple) else (30,30,200))
# ---------------- barn doors (vertical = top/bottom panels from the centre line)
def ease_in_out(u): u=min(max(u,0),1); return 4*u**3 if u<.5 else 1-(-2*u+2)**3/2
def barn_doors(bg,openness,door_fill=18,seam=True):
    """openness 0..1; returns background visible between doors + glowing seams. Put masked characters on top afterwards."""
    H,W=bg.shape[:2]; CY=H/2; g=openness*CY; ys=np.arange(H,dtype=np.float32)[:,None]
    inside=((ys>=CY-g)&(ys<=CY+g)).astype(np.float32); dt=np.maximum(ys-(CY-g),0); db=np.maximum((CY+g)-ys,0)
    shade=(1-0.6*np.exp(-dt/40))*(1-0.6*np.exp(-db/40))
    out=bg.astype(np.float32)*(inside*shade)[...,None]+door_fill*(1-inside)[...,None]
    if seam and openness>0:
        e=(np.exp(-np.abs(ys-(CY-g))/2.5)+np.exp(-np.abs(ys-(CY+g))/2.5))*(1-0.6*openness)
        out+=(e*210)[...,None]*np.float32([0.65,0.85,1.0])
    return out
# ---------------- bold extended title text with scramble
FONT="/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
_gc={}
def glyph(ch,height,stretch=1.35):
    key=(ch,height,stretch,FONT)                       # v1.9.0: the font is part of the key (font roulette / per-item fonts got the first font's glyphs)
    if key not in _gc:
        if not ch.strip(): _gc[key]=np.zeros((height,max(1,int(height*0.33))),np.float32); return _gc[key]   # v1.9.0: spaces no longer crash
        f=ImageFont.truetype(FONT,int(height*1.36)); bb=f.getbbox(ch)
        im=Image.new("L",(bb[2]-bb[0]+8,int(height*1.6)),0); ImageDraw.Draw(im).text((4-bb[0],-bb[1]+int(height*0.05)),ch,font=f,fill=255)
        a=np.asarray(im); ys=np.where(a.max(1)>0)[0]
        if len(ys)==0: _gc[key]=np.zeros((height,max(1,int(height*0.33))),np.float32); return _gc[key]
        a=a[ys.min():ys.max()+1]
        _gc[key]=cv2.resize(a,(max(1,int(a.shape[1]*stretch*height/a.shape[0])),height),interpolation=cv2.INTER_AREA).astype(np.float32)/255
    return _gc[key]
def word_boxes(word,height,gap=0.14,stretch=1.35):
    xs=[];x=0
    for ch in word: g=glyph(ch,height,stretch); xs.append((x,x+g.shape[1])); x+=g.shape[1]+int(height*gap)
    return xs,x-int(height*gap)
def fit_height(word,frame_w,frac=0.85):
    h=100
    while word_boxes(word,h+5)[1]<frame_w*frac: h+=5
    return h
def scramble_text(shape,word,t,lock_times,scr_start,height,out_k=0.0,scramble="AXZKRNVWTHEMSDLOQGBY",tick=0.05):
    """returns float mask 0..1. Letters scramble from scr_start, each locks at lock_times[i] with a spring scale.
    out_k 0..1 = fly-out (scale up + fade). RULE: last lock >= ~1 s before the transition so the word is readable."""
    H,W=shape[:2]; F=np.zeros((H,W),np.float32)
    if t<scr_start: return F
    boxes,tw=word_boxes(word,height); x0=W/2-tw/2; gs=1+0.5*out_k**1.6; ga=min((t-scr_start)/0.06,1)*(1-out_k**1.3); step=int((t-scr_start)/tick)
    for i,(a,b) in enumerate(boxes):
        dt=t-lock_times[i]
        if dt>=0: g=glyph(word[i],height); sc=(1+0.42*spring(dt,5.0,0.075))*gs; al=ga
        else: r=np.random.RandomState(1000+i*97+step); g=glyph(scramble[r.randint(len(scramble))],height); sc=gs; al=ga*0.75
        nh,nw=max(1,int(g.shape[0]*sc)),max(1,int(g.shape[1]*sc)); gg=cv2.resize(g,(nw,nh)); cx=W/2+((x0+(a+b)/2)-W/2)*gs
        xx,yy=int(cx-nw/2),int(H/2-nh/2); xs,xe=max(xx,0),min(xx+nw,W); ys,ye=max(yy,0),min(yy+nh,H)
        if xe>xs and ye>ys: F[ys:ye,xs:xe]=np.maximum(F[ys:ye,xs:xe],gg[ys-yy:ye-yy,xs-xx:xe-xx]*al)
    return F
def composite_title(base,text_mask,char_alpha,outline_color=(10,120,255),glow_amt=0.6,fill=(38,38,40)):
    """text behind characters; DIFFERENCE (negative) blend where the text crosses characters; orange outline + glow.
    char_alpha: HxWx1 float character mask (1 = character)."""
    out=base.astype(np.float32); Fb=(text_mask>0.5).astype(np.uint8)
    O=(cv2.dilate(Fb,K(15)).astype(np.float32)-Fb); O=cv2.GaussianBlur(O,(0,0),0.9)*text_mask.max(); Fs=cv2.GaussianBlur(text_mask,(0,0),0.8)[...,None]
    onbg=Fs*(1-char_alpha); out=out*(1-0.55*onbg)+np.float32(fill)*0.35*onbg
    onch=Fs*char_alpha; out=out*(1-0.92*onch)+np.abs(235-out)*0.92*onch
    gl=cv2.GaussianBlur(O,(0,0),7)*glow_amt; out=255-(255-out)*(1-np.clip(gl,0,1)[...,None]*np.float32([0,0.45,1.0])*0.6)
    return out*(1-O[...,None])+np.float32(outline_color)*O[...,None]
# ---------------- optical-flow interpolation (slow motion < 0.9x only)
_dis=None
def flow_interp(A,B,a):
    global _dis
    if _dis is None: _dis=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    H,W=A.shape[:2]; ga=cv2.cvtColor(cv2.resize(A,(W//2,H//2)),cv2.COLOR_BGR2GRAY); gb=cv2.cvtColor(cv2.resize(B,(W//2,H//2)),cv2.COLOR_BGR2GRAY)
    F=(cv2.resize(_dis.calc(ga,gb,None),(W,H))*2).astype(np.float32); gx,gy=np.meshgrid(np.arange(W,dtype=np.float32),np.arange(H,dtype=np.float32)); a=np.float32(a)
    Aw=cv2.remap(A,(gx-a*F[...,0]).astype(np.float32),(gy-a*F[...,1]).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); Bw=cv2.remap(B,(gx+(1-a)*F[...,0]).astype(np.float32),(gy+(1-a)*F[...,1]).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    return cv2.addWeighted(Aw,float(1-a),Bw,float(a),0)
def speed_table(knots,n=200):
    """knots=[(u,speed)] over a slot -> (u, speed, cumulative source fraction) ; source_t = t0 + D*interp(u,u,cum)"""
    u=np.linspace(0,1,n); k=np.array(knots); sp=np.interp(u,k[:,0],k[:,1]); cum=np.concatenate([[0],np.cumsum((sp[1:]+sp[:-1])/2*np.diff(u))]); return u,sp,cum

# =====================================================================================
# v2 additions: neon, graphic transitions, kinetic lyrics, collage, distortion, motion, sfx
# =====================================================================================
# ---------------- colour looks
def gradient_map(img,stops):
    """stops=[(0,(b,g,r)),(0.5,(...)),(1,(...))] luminance -> colour ramp (duotone = 2 stops)"""
    g=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY).astype(np.float32)/255; xs=np.array([s[0] for s in stops]); cols=np.array([s[1] for s in stops],np.float32)
    return np.stack([np.interp(g,xs,cols[:,c]) for c in range(3)],-1).astype(np.uint8)
PALETTES=dict(neon_pink=[(0,(10,0,15)),(0.55,(160,40,230)),(1,(250,210,255))],cyan_red=[(0,(40,10,10)),(0.5,(40,40,230)),(1,(255,255,120))],
              purple_blue=[(0,(30,0,10)),(0.6,(230,40,120)),(1,(255,200,230))],red_mono=[(0,(0,0,10)),(0.6,(20,20,200)),(1,(200,220,255))],
              cyan_mono=[(0,(20,10,0)),(0.6,(200,190,40)),(1,(255,255,220))],fire=[(0,(0,0,0)),(0.4,(0,40,200)),(0.8,(40,200,255)),(1,(230,255,255))])
def colour_flip(img,index,palettes=("neon_pink","cyan_red","purple_blue","red_mono","cyan_mono")):
    """discrete look change on an accent: same shot, new gradient map"""
    return gradient_map(img,PALETTES[palettes[index%len(palettes)]])
# ---------------- neon
def neon_edges(img,color=(230,40,255),prev_edges=None,lo=60,hi=140,thick=2,glow_r=(4,12),darken=0.35,smooth=0.5):
    """trace the image's own line art as glowing neon strokes over a darkened plate.
    prev_edges: pass the previous float edge map back in to reduce flicker (temporal smoothing). returns (frame, edges)"""
    g=cv2.GaussianBlur(cv2.cvtColor(img,cv2.COLOR_BGR2GRAY),(0,0),1.2); e=cv2.Canny(g,lo,hi)
    e=cv2.dilate(e,K(thick)).astype(np.float32)/255
    if prev_edges is not None: e=np.maximum(e,prev_edges*smooth)
    col=np.float32(color); core=e[...,None]*col
    glow=(cv2.GaussianBlur(e,(0,0),glow_r[0])*1.5+cv2.GaussianBlur(e,(0,0),glow_r[1])*1.2)[...,None]*col
    base=img.astype(np.float32)*darken
    out=screen(screen(base,glow),core+e[...,None]*80)
    return out,e
def neon_outline(img,mask,color=(40,200,255),width=6,glow=14,inner=False):
    """glowing stroke following a character mask edge (mask float HxW 0..1). Recolour per beat for the 'Aki' look."""
    mb=(mask>0.5).astype(np.uint8); ring=cv2.dilate(mb,K(width*2+1))-(cv2.erode(mb,K(3)) if not inner else cv2.erode(mb,K(width*2+1)))
    r=ring.astype(np.float32); col=np.float32(color)
    g=(cv2.GaussianBlur(r,(0,0),glow)*1.6+cv2.GaussianBlur(r,(0,0),glow*2.5))[...,None]*col
    out=screen(img,g); return out*(1-r[...,None])+np.clip(col*1.2+60,0,255)*r[...,None]
def rim_light(img,mask,color=(220,60,255),side=(-1,-0.4),width=10):
    """coloured rim on one side of the character (offset mask difference) for the neon hair-rim look"""
    mb=(mask>0.5).astype(np.float32); M=np.float32([[1,0,side[0]*width],[0,1,side[1]*width]]); sh=cv2.warpAffine(mb,M,(mb.shape[1],mb.shape[0]))
    rim=np.clip(mb-sh,0,1); rim=cv2.GaussianBlur(rim,(0,0),2)
    return screen(img,(rim[...,None]*np.float32(color)*1.4+cv2.GaussianBlur(rim,(0,0),9)[...,None]*np.float32(color)))
def eye_glow(img,points,color=(40,160,255),radius=18,strength=1.0):
    """glowing eyes at given (x,y) points (track them per shot or place by hand)"""
    H,W=img.shape[:2]; L=np.zeros((H,W),np.float32)
    for x,y in points: cv2.circle(L,(int(x),int(y)),max(2,radius//4),1.0,-1,cv2.LINE_AA)
    g=(cv2.GaussianBlur(L,(0,0),radius*0.6)*2+cv2.GaussianBlur(L,(0,0),radius*2)); g=g/(g.max()+1e-6)*1.5*strength   # normalised: reads at any size
    return screen(img,g[...,None]*np.float32(color)+L[...,None]*np.float32(color)*0.5*strength+L[...,None]*120*strength)
# ---------------- line art / impact frames
def line_art(img,invert=True,thick=1):
    g=cv2.GaussianBlur(cv2.cvtColor(img,cv2.COLOR_BGR2GRAY),(0,0),1.0)
    e=cv2.adaptiveThreshold(g,255,cv2.ADAPTIVE_THRESH_MEAN_C,cv2.THRESH_BINARY,9,4)
    if thick>1: e=cv2.erode(e,K(thick))
    e=255-e if not invert else e; return cv2.merge([e,e,e])
def impact_frame(img,style="ink",seed=0):
    """manga impact frame: ink = black/white line art with speed burst; red = red/black posterised"""
    if style=="red":
        g=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY); t=(g>110).astype(np.float32)[...,None]; return (t*np.float32([235,235,245])+(1-t)*np.float32([10,10,180])).astype(np.uint8)
    la=line_art(img).astype(np.float32); sl=speed_lines(img.shape,seed,110)
    return np.clip(la*(1-sl[...,None])+0*sl[...,None],0,255).astype(np.uint8)
# ---------------- light transitions
def light_burst(shape,k,kind="x",color=(40,180,255),seed=0):
    """procedural optical light transition, k 0..1 (peak at 0.5). kinds: x, circle_x, rays"""
    H,W=shape[:2]; L=np.zeros((H,W),np.float32); a=np.sin(np.pi*min(max(k,0),1)); cx,cy=W/2,H/2
    th=int(6+40*a)
    if kind in ("x","circle_x"):
        for ang in (35,145):
            dx,dy=np.cos(np.radians(ang))*W,np.sin(np.radians(ang))*W; cv2.line(L,(int(cx-dx),int(cy-dy)),(int(cx+dx),int(cy+dy)),1.0,th,cv2.LINE_AA)
    if kind=="circle_x": cv2.circle(L,(int(cx),int(cy)),int(H*(0.25+0.3*k)),1.0,max(3,th//2),cv2.LINE_AA)
    if kind=="rays":
        r=np.random.RandomState(seed)
        for _ in range(40):
            ang=r.rand()*6.283; ln=r.uniform(0.3,1.0)*W; cv2.line(L,(int(cx),int(cy)),(int(cx+ln*np.cos(ang)),int(cy+ln*np.sin(ang))),r.uniform(0.4,1),r.randint(2,8),cv2.LINE_AA)
    g=(cv2.GaussianBlur(L,(0,0),6)+cv2.GaussianBlur(L,(0,0),30)*1.5)*a
    return np.clip(g[...,None]*np.float32(color)*1.5+L[...,None]*255*a,0,255)
def apply_light_burst(img,k,kind="x",color=(40,180,255)): return screen(img,light_burst(img.shape,k,kind,color))
# ---------------- graphic transitions
def split_bands(a,b,k,n=3,center_accent=None):
    """three-band split screen: outer bands from a (B&W), middle band from b, sliding in with k 0..1"""
    H,W=a.shape[:2]; out=cv2.cvtColor(cv2.cvtColor(a,cv2.COLOR_BGR2GRAY),cv2.COLOR_GRAY2BGR).astype(np.float32); bh=H//n
    for i in range(n):
        y0,y1=i*bh,(i+1)*bh if i<n-1 else H
        if i==n//2:
            off=int((1-ease_in_out(k))*W*(1 if i%2 else -1)); band=np.roll(b[y0:y1].astype(np.float32),off,axis=1)
            if center_accent is not None: band=band*0.4+np.float32(center_accent)*0.6*(band.mean(2,keepdims=True)/255)
            out[y0:y1]=band
    return out
def torn_mask(shape,k,angle=-30,rough=40,seed=0):
    """diagonal wipe mask with a torn/rough edge; k 0..1 sweeps across the frame"""
    H,W=shape[:2]; yy,xx=np.mgrid[0:H,0:W].astype(np.float32); a=np.radians(angle)
    d=(xx*np.cos(a)+yy*np.sin(a)); d=(d-d.min())/(d.max()-d.min())
    r=np.random.RandomState(seed); n=cv2.resize(r.rand(H//24+2,W//24+2).astype(np.float32),(W,H),interpolation=cv2.INTER_CUBIC)
    n2=cv2.resize(r.rand(H//6+2,W//6+2).astype(np.float32),(W,H),interpolation=cv2.INTER_LINEAR)
    edge=k*1.2-0.1+(n-0.5)*rough/W*1.2+(n2-0.5)*rough/W*0.5
    return (d<edge).astype(np.float32)
def torn_wipe(a,b,k,angle=-30,paper=(255,255,255),seed=0,border=10):
    m=torn_mask(a.shape,k,angle,40,seed); mb=cv2.dilate(m,K(border*2+1))-m
    out=a.astype(np.float32)*(1-cv2.dilate(m,K(border*2+1))[...,None])+b.astype(np.float32)*m[...,None]
    return out+np.float32(paper)*mb[...,None]
def card_flip(img,k,bg=(60,50,55),border=(240,240,245),size=0.62,tilt=25):
    """frame mapped onto a card that flips in 3D (k 0..1 = edge-on .. face-on), perspective warp"""
    H,W=img.shape[:2]; cw,ch=int(W*size*0.62),int(H*size); ang=np.radians((1-k)*90); sx=np.cos(ang)
    cx,cy=W/2,H/2; dz=np.sin(ang)*0.25
    src=np.float32([[0,0],[W,0],[W,H],[0,H]])
    pts=np.float32([[-cw/2*sx,-ch/2*(1-dz)],[cw/2*sx,-ch/2*(1+dz)],[cw/2*sx,ch/2*(1+dz)],[-cw/2*sx,ch/2*(1-dz)]])
    R=cv2.getRotationMatrix2D((0,0),tilt*(1-k*0.6),1)[:, :2].astype(np.float32); pts=(pts@R.T+np.float32([cx,cy])).astype(np.float32)
    P=cv2.getPerspectiveTransform(src,pts); out=np.zeros((H,W,3),np.float32)+np.float32(bg)
    card=cv2.copyMakeBorder(cv2.resize(img,(W-24,H-24)),12,12,12,12,cv2.BORDER_CONSTANT,value=border)
    w=cv2.warpPerspective(card,P,(W,H)); m=cv2.warpPerspective(np.ones((H,W),np.float32),P,(W,H))[...,None]
    return out*(1-m)+w.astype(np.float32)*m
def mirror_edges(img,zoom,rot=0,tx=0,ty=0):
    """motion-tile/mirror-edge transform: zoom out or spin without black borders"""
    H,W=img.shape[:2]; big=cv2.copyMakeBorder(img,H,H,W,W,cv2.BORDER_REFLECT_101)
    M=cv2.getRotationMatrix2D((W*1.5,H*1.5),rot,zoom); M[0,2]+=tx-W; M[1,2]+=ty-H
    return cv2.warpAffine(big,M,(W,H),flags=cv2.INTER_LINEAR)
def spin_transition(a,b,k,turns=0.5):
    """rotating zoom-out of a into b with mirrored edges and blur (k 0..1, cut at 0.5)"""
    src=a if k<0.5 else b; e=abs(k-0.5)*2; rot=(1-e)*360*turns*(1 if k<0.5 else -1); z=0.6+0.4*e
    im=mirror_edges(src,z,rot); return zoom_blur(im,0.08*(1-e))
def turbulent_displace(img,amount,scale=60,seed=0,t=0.0):
    """Turbs-style warp: smooth noise displacement (amount in px)"""
    H,W=img.shape[:2]; r=np.random.RandomState(seed)
    nx=cv2.resize(r.rand(H//scale+2,W//scale+2).astype(np.float32),(W,H),interpolation=cv2.INTER_CUBIC); ny=cv2.resize(r.rand(H//scale+2,W//scale+2).astype(np.float32),(W,H),interpolation=cv2.INTER_CUBIC)
    gx,gy=np.meshgrid(np.arange(W,dtype=np.float32),np.arange(H,dtype=np.float32))
    return cv2.remap(img,(gx+(nx-0.5)*2*amount*np.cos(t)).astype(np.float32),(gy+(ny-0.5)*2*amount*np.sin(t+1)).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101)
# ---------------- true motion blur (RSMB-style): blur along per-pixel optical flow
_dis2=None
def true_motion_blur(prev,cur,amount=0.5,samples=6):
    global _dis2
    if _dis2 is None: _dis2=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST)
    H,W=cur.shape[:2]; s=0.5
    a=cv2.cvtColor(cv2.resize(prev,(int(W*s),int(H*s))),cv2.COLOR_BGR2GRAY); b=cv2.cvtColor(cv2.resize(cur,(int(W*s),int(H*s))),cv2.COLOR_BGR2GRAY)
    F=cv2.resize(_dis2.calc(b,a,None),(W,H))/s*amount; gx,gy=np.meshgrid(np.arange(W,dtype=np.float32),np.arange(H,dtype=np.float32)); acc=np.zeros((H,W,3),np.float32)
    for i in range(samples):
        f=i/(samples-1); acc+=cv2.remap(cur,(gx+F[...,0]*f).astype(np.float32),(gy+F[...,1]*f).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    return acc/samples
# ---------------- bokeh / texture overlays (procedural)
def bokeh_layer(shape,t,n=40,seed=3,color=(255,180,120),size=(10,40)):
    H,W=shape[:2]; r=np.random.RandomState(seed); L=np.zeros((H,W),np.float32)
    for i in range(n):
        x=(r.rand()*W+t*r.uniform(-30,30))%W; y=(r.rand()*H+t*r.uniform(-15,15))%H; rad=int(r.uniform(*size)); a=r.uniform(0.2,0.7)*(0.6+0.4*np.sin(t*2+i))
        cv2.circle(L,(int(x),int(y)),rad,a,-1,cv2.LINE_AA)
    L=cv2.GaussianBlur(L,(0,0),3); return L[...,None]*np.float32(color)
def splatter_bg(shape,seed=0,base=(30,30,220),ink=((255,255,60),(20,20,20)),n=400):
    """paint-splatter background (replacement plate behind a masked character)"""
    H,W=shape[:2]; r=np.random.RandomState(seed); img=np.zeros((H,W,3),np.float32)+np.float32(base)
    for _ in range(n):
        c=ink[r.randint(len(ink))]; x,y=r.randint(0,W),r.randint(0,H); rad=int(abs(r.normal(0,1))*12)+1
        cv2.circle(img,(x,y),rad,c,-1,cv2.LINE_AA)
        if r.rand()<0.2: cv2.line(img,(x,y),(x+int(r.normal(0,60)),y+int(r.normal(0,60))),c,max(1,rad//3),cv2.LINE_AA)
    return img
def scanlines(img,strength=0.12,gap=3):
    out=img.astype(np.float32).copy(); out[::gap]*=1-strength; return out
def chroma_key(img,key=(0,255,0),tol=60,soft=20):
    """returns alpha (1 = keep) for green/blue screen overlays"""
    d=np.linalg.norm(img.astype(np.float32)-np.float32(key),axis=2); return np.clip((d-tol)/soft,0,1)
def blend(base,layer,mode="screen",opacity=1.0):
    """blending modes for overlays: screen, add, multiply, overlay, difference, lighten, darken, softlight"""
    a=base.astype(np.float32)/255; b=np.clip(layer,0,255).astype(np.float32)/255
    if mode=="screen": r=1-(1-a)*(1-b)
    elif mode=="add": r=np.clip(a+b,0,1)
    elif mode=="multiply": r=a*b
    elif mode=="overlay": r=np.where(a<0.5,2*a*b,1-2*(1-a)*(1-b))
    elif mode=="difference": r=np.abs(a-b)
    elif mode=="lighten": r=np.maximum(a,b)
    elif mode=="darken": r=np.minimum(a,b)
    elif mode=="softlight": r=(1-2*b)*a*a+2*b*a
    else: r=b
    return (a*(1-opacity)+r*opacity)*255
def posterize_time(frame_index,fps_out=60,fps_look=12): return frame_index-(frame_index%max(1,fps_out//fps_look))
# ---------------- collage / stencil graphics
def scribble_strokes(shape,seed=0,n=6,spread=0.45):
    """random hand-drawn looking curves (list of point arrays) around the frame centre"""
    H,W=shape[:2]; r=np.random.RandomState(seed); S=[]
    for _ in range(n):
        p=np.array([W/2,H/2])+r.normal(0,1,2)*np.array([W,H])*spread*0.5; pts=[p.copy()]; v=r.normal(0,1,2)*20
        for _ in range(60): v=v*0.92+r.normal(0,1,2)*9; p=p+v; pts.append(p.copy())
        S.append(np.array(pts,np.int32))
    return S
def draw_on(shape,strokes,k,color=(255,255,255),thick=3,glow=0):
    """write-on animation of strokes, k 0..1"""
    H,W=shape[:2]; L=np.zeros((H,W),np.float32)
    for s in strokes:
        m=max(2,int(len(s)*min(max(k,0),1)))
        cv2.polylines(L,[s[:m]],False,1.0,thick,cv2.LINE_AA)
    out=L[...,None]*np.float32(color)
    if glow: out=out+cv2.GaussianBlur(L,(0,0),glow)[...,None]*np.float32(color)*1.5
    return out,L
def stencil_ornament(shape,corner="tl",color=(255,230,40),size=0.22,seed=0,thick=5):
    """procedural tribal/stencil flourish in a corner (mirrored curves + spikes)"""
    H,W=shape[:2]; r=np.random.RandomState(seed); L=np.zeros((H,W),np.float32); s=int(min(W,H)*size)
    pts=[]; a0=r.uniform(0,0.2)
    for i in range(5):
        t=np.linspace(0,1,40); ang=a0+i*0.28+t*0.9; x=s*(0.2+1.1*t)*np.cos(ang)+s*0.15*np.sin(t*9+i); y=s*(0.2+1.1*t)*np.sin(ang)*0.8
        pts.append(np.stack([x,y],1))
    ox,oy={'tl':(s*0.1,s*0.1),'tr':(W-s*0.1,s*0.1),'bl':(s*0.1,H-s*0.1),'br':(W-s*0.1,H-s*0.1)}[corner]; fx_=-1 if corner in('tr','br') else 1; fy=-1 if corner in('bl','br') else 1
    for p in pts: cv2.polylines(L,[np.int32(np.stack([ox+fx_*p[:,0],oy+fy*p[:,1]],1))],False,1.0,thick,cv2.LINE_AA)
    return L[...,None]*np.float32(color)+cv2.GaussianBlur(L,(0,0),6)[...,None]*np.float32(color),L
def drip_text_mask(text_mask,k,seed=0,max_len=1.2):
    """blood-drip lettering: grow drips down from the bottom of a text mask (k 0..1)"""
    H,W=text_mask.shape; r=np.random.RandomState(seed); m=np.pad(text_mask,((0,int(H*max_len)+12),(0,0))); cols=np.where(text_mask.max(0)>0.5)[0]
    for x in cols[::max(1,len(cols)//25)]:
        ys=np.where(text_mask[:,x]>0.5)[0]
        if len(ys)==0 or r.rand()<0.4: continue
        y0=ys.max(); L=int(H*max_len*r.uniform(0.3,1)*k); w=r.randint(3,9)
        if y0+L>=m.shape[0]: m=np.pad(m,((0,y0+L-m.shape[0]+12),(0,0)))
        cv2.line(m,(int(x),int(y0)),(int(x),int(y0+L)),1.0,w,cv2.LINE_AA); cv2.circle(m,(int(x),int(y0+L)),w,1.0,-1,cv2.LINE_AA)
    return m
# ---------------- kinetic lyrics
def text_mask(word,height,stretch=1.0,font=None,outline=0):
    """single word mask using the bold font (or a given TTF/OTF path). outline>0 -> stroke only"""
    global FONT
    f0=FONT
    if font: FONT=font
    try: boxes,w=word_boxes(word,height,0.10,stretch); m=np.zeros((height,w),np.float32)
    finally: pass
    for ch,(a,b) in zip(word,boxes): g=glyph(ch,height,stretch); m[:,a:a+g.shape[1]]=np.maximum(m[:,a:a+g.shape[1]],g[:, :b-a])
    FONT=f0
    if outline:
        mb=(m>0.5).astype(np.uint8); m=(cv2.dilate(mb,K(outline*2+1))-cv2.erode(mb,K(3))).astype(np.float32)
    return m
def place(canvas_shape,mask,cx,cy,scale=1.0,rot=0.0):
    H,W=canvas_shape[:2]; h,w=mask.shape; M=cv2.getRotationMatrix2D((w/2,h/2),rot,scale); M[0,2]+=cx-w/2; M[1,2]+=cy-h/2
    return cv2.warpAffine(mask,M,(W,H))
def kinetic_word(shape,word,t,t_on,t_off,syllables=None,height=None,pos=(0.5,0.5),style="pop",outline=0,font=None):
    """one lyric word: letters appear per syllable time (syllables=[(t,n_letters),...]); styles: pop (spring scale), slam (from 160%), slide.
    returns mask 0..1 (composite with blend() behind/over a character mask)"""
    H,W=shape[:2]
    if t<t_on or t>t_off+0.08: return np.zeros((H,W),np.float32)
    height=height or int(H*0.28); n=len(word)
    if syllables:
        shown=sum(c for ts,c in syllables if t>=ts)
    else: shown=n
    vis=word[:max(0,min(n,shown))]
    if not vis: return np.zeros((H,W),np.float32)
    m=text_mask(word,height,1.0,font,outline); full_w=m.shape[1]; cut=int(full_w*len(vis)/n) if len(vis)<n else full_w
    m=m[:, :cut]; dt=t-t_on
    sc=1.0
    if style=="pop": sc=1+0.35*spring(dt,6,0.06)
    elif style=="slam": sc=1+0.6*np.exp(-dt/0.05)
    fade=1.0 if t<=t_off else max(0,1-(t-t_off)/0.08)
    cx=pos[0]*W-(full_w-cut)/2*sc if style!="slide" else pos[0]*W+(1-min(dt/0.15,1))*W*0.3
    return place(shape,m,cx,pos[1]*H,sc*min(1.0,(W*0.95)/max(full_w,1)))*fade
def composite_text(base,mask,char_alpha=None,color=(255,255,255),mode="normal",behind=True,glow=0,rgb_split=0):
    """put text behind (masked) or over the character; mode normal|difference|neon"""
    out=base.astype(np.float32); m=mask[...,None]
    if behind and char_alpha is not None: m=m*(1-char_alpha)
    if rgb_split:
        for c,off in ((0,-rgb_split),(2,rgb_split)): out[...,c]=out[...,c]*(1-np.roll(m[...,0],off,axis=1))+color[c]*np.roll(m[...,0],off,axis=1)
    if mode=="difference": out=out*(1-m)+np.abs(np.float32(color)-out)*m
    elif mode=="neon":
        g=cv2.GaussianBlur(mask,(0,0),max(glow,6))[...,None]; out=screen(out,g*np.float32(color)*1.6); out=out*(1-m)+np.clip(np.float32(color)+80,0,255)*m
    else: out=out*(1-m)+np.float32(color)*m
    if glow and mode!="neon": out=screen(out,cv2.GaussianBlur(mask,(0,0),glow)[...,None]*np.float32(color))
    return out
# ---------------- SFX synthesis (no library needed)
def sfx_whoosh(dur=0.35,sr=48000,rise=True,seed=0):
    r=np.random.RandomState(seed); n=int(dur*sr); x=r.normal(0,1,n).astype(np.float32); t=np.linspace(0,1,n)
    env=np.sin(np.pi*t)**2*(t if rise else 1-t)**0.3; import scipy.signal as sg
    out=np.zeros(n,np.float32); fc=np.linspace(400,6000,n) if rise else np.linspace(6000,400,n)
    for i in range(0,n,512):
        b,a=sg.butter(2,[max(fc[i]*0.5,40),min(fc[i]*1.5,sr/2-100)],'band',fs=sr); out[i:i+512]=sg.lfilter(b,a,x[i:i+512])
    return out*env/ (np.abs(out).max()+1e-9)*0.8
def sfx_impact(dur=0.6,sr=48000,seed=0):
    r=np.random.RandomState(seed); n=int(dur*sr); t=np.arange(n)/sr
    boom=np.sin(2*np.pi*(55*t+ -20*t*t))*np.exp(-t/0.18); crack=r.normal(0,1,n)*np.exp(-t/0.02)
    return (0.9*boom+0.35*crack).astype(np.float32)/1.2
def sfx_riser(dur=1.6,sr=48000,seed=0):
    r=np.random.RandomState(seed); n=int(dur*sr); t=np.arange(n)/sr; f=200*2**(t/dur*3)
    tone=np.sin(2*np.pi*np.cumsum(f)/sr); noise=r.normal(0,1,n); env=(t/dur)**2
    return ((0.5*tone+0.3*noise)*env).astype(np.float32)
def sfx_glitch(dur=0.15,sr=48000,seed=0):
    r=np.random.RandomState(seed); n=int(dur*sr); x=np.repeat(r.normal(0,1,n//200+1),200)[:n]*np.sign(np.sin(np.arange(n)/sr*2*np.pi*r.uniform(200,900)))
    return (x*0.5).astype(np.float32)
# ---------------- SFX bank (v1.6.0, opt-in): owned WAVs rendered once with earshot (scripts/sfx_bank/, build_sfx_bank.py)
SFX_BANK_DIR=os.path.join(os.path.dirname(os.path.abspath(__file__)),"sfx_bank")
_bank_cache={}
def sfx_bank_load(bank=True):
    """bank=True -> scripts/sfx_bank; or a folder path. Returns the index dict, or None when missing (synth fallback)"""
    d=SFX_BANK_DIR if bank is True else str(bank); p=os.path.join(d,"index.json")
    if not os.path.exists(p): return None
    if d not in _bank_cache:
        import json as _json
        idx=_json.load(open(p,encoding="utf-8")); idx["dir"]=d; _bank_cache[d]=idx
    return _bank_cache[d]
def sfx_bank_pick(idx,kind,name=None,tags=None,n=0):
    """one bank entry: by name, else the kind's entries with the most matching tags, rotated by n (no repeats in a row)"""
    S=idx["sounds"]
    if name: return next((e for e in S if e["name"]==name),None)
    c=[e for e in S if e["kind"]==kind]
    if not c: return None
    if tags:
        tg=set(tags if isinstance(tags,(list,tuple)) else str(tags).split(",")); best=max(len(tg&set(e["tags"])) for e in c)
        if best: c=[e for e in c if len(tg&set(e["tags"]))==best]
    return c[n%len(c)]
def sfx_bank_audio(idx,e,sr):
    """mono float32 at sr (bank WAVs are 48 kHz 24-bit) + the peak sample index at that rate"""
    import scipy.io.wavfile as wf, scipy.signal as sg
    bsr,x=wf.read(os.path.join(idx["dir"],e["file"]))
    x=x.astype(np.float32)/float(np.iinfo(x.dtype).max+1) if np.issubdtype(x.dtype,np.integer) else x.astype(np.float32)   # scipy reads 24-bit as left-justified int32
    if x.ndim==2: x=x.mean(1)
    if bsr!=sr:
        from math import gcd
        g=gcd(int(sr),int(bsr)); x=sg.resample_poly(x,int(sr)//g,int(bsr)//g).astype(np.float32)
    return x,int(round((e.get("peak_s") or 0)*sr))
def mix_sfx(music_wav,events,out_wav,sfx_gain=0.35,duck=0.25,bank=None):
    """events=[(t, 'whoosh'|'impact'|'riser'|'glitch', kwargs)] -> music + sfx with light ducking on impacts.
    bank=None (default): the 4 synth SFX, unchanged. bank=True or a folder: take each event from the sfx_bank instead,
    its PEAK placed on t (pro impacts swell in before the hit; risers land on t); kwargs may carry name='impact_deep',
    tags='heavy,dark', gain_db=-3; extra kinds from the bank (sub_drop, downlifter, swell, shutter, foley).
    Anything the bank lacks falls back to the synth SFX; unknown kinds without a bank are skipped with a warning."""
    import scipy.io.wavfile as wf
    sr,m=wf.read(music_wav); m=m.astype(np.float32); m=m/ (np.abs(m).max()+1e-9)
    if m.ndim==1: m=m[:,None]
    fx=np.zeros(len(m),np.float32); dk=np.ones(len(m),np.float32)
    gen=dict(whoosh=sfx_whoosh,impact=sfx_impact,riser=sfx_riser,glitch=sfx_glitch)
    idx=sfx_bank_load(bank) if bank else None
    if bank and idx is None: print(f"mix_sfx: no sfx bank at {SFX_BANK_DIR if bank is True else bank}: using the synth SFX")
    used={}
    for t,kind,kw in events:
        e=None
        if idx is not None:
            e=sfx_bank_pick(idx,kind,kw.get("name"),kw.get("tags"),used.get(kind,0))
            if e is None and kw.get("name"): print(f"mix_sfx: no bank sound named {kw.get('name')}: falling back")
        if e is not None:
            used[kind]=used.get(kind,0)+1
            s,pk=sfx_bank_audio(idx,e,sr); s=s*10**(kw.get("gain_db",0)/20); i=int(t*sr)-pk
            if i<0: s=s[-i:]; i=0
            e_=min(len(fx),i+len(s)); fx[i:e_]+=s[:e_-i]
            if kind in("impact","sub_drop"):
                j=int(t*sr); L=int(0.25*sr); dk[j:j+L]=np.minimum(dk[j:j+L],1-duck*np.exp(-np.arange(min(L,len(dk)-j))/(0.08*sr)))
            continue
        if kind not in gen: print(f"mix_sfx: skipped '{kind}' at {t:.2f} s (needs the sfx bank)"); continue
        s=gen[kind](sr=sr,**{k:v for k,v in kw.items() if k not in("name","tags","gain_db")}); i=int(t*sr)
        if kind=="riser": i-=len(s)
        if kind=="whoosh": i-=len(s)//2
        i=max(0,i); e=min(len(fx),i+len(s)); fx[i:e]+=s[:e-i]
        if kind=="impact":
            j=int(t*sr); L=int(0.25*sr); dk[j:j+L]=np.minimum(dk[j:j+L],1-duck*np.exp(-np.arange(min(L,len(dk)-j))/(0.08*sr)))
    out=m*dk[:,None]+fx[:,None]*sfx_gain; out=out/max(1.0,np.abs(out).max()/0.98)
    wf.write(out_wav,sr,(out*32767).astype(np.int16))

# ================= v3 additions: subtle transitions, jitter presets, paper texture =================
def dissolve(a,b,k): k=float(np.clip(k,0,1)); return cv2.addWeighted(a,1-k,b,k,0)
def dip(a,b,k,color=(0,0,0)):                     # dip to colour: 0-0.5 fade out a, 0.5-1 fade in b
    c=np.full_like(a,color); return dissolve(a,c,k*2) if k<0.5 else dissolve(c,b,(k-0.5)*2)
def zoom_transition(a,b,k,peak=0.35):             # smooth "slight" zoom-through: a zooms in, b zooms out from peak, blurred at the seam
    e=ease_in_out(k); H,W=a.shape[:2]
    def z(img,s): M=cv2.getRotationMatrix2D((W/2,H/2),0,s); return cv2.warpAffine(img,M,(W,H),borderMode=cv2.BORDER_REFLECT)
    img=z(a,1+peak*e) if k<0.5 else z(b,1+peak*(1-e))
    return zoom_blur(img,0.06*np.sin(np.pi*k))
def iris_wipe(a,b,k,shape="circle",center=(0.5,0.5),feather=6):
    H,W=a.shape[:2]; m=np.zeros((H,W),np.uint8); cx,cy=int(center[0]*W),int(center[1]*H); r=int(ease_in_out(k)*np.hypot(W,H)*0.6)
    if shape=="circle": cv2.circle(m,(cx,cy),r,255,-1)
    else:
        pts=[(cx+r*np.cos(np.pi/2+i*np.pi/5)*(1 if i%2==0 else 0.45),cy-r*np.sin(np.pi/2+i*np.pi/5)*(1 if i%2==0 else 0.45)) for i in range(10)]
        cv2.fillPoly(m,[np.int32(pts)],255)
    m=cv2.GaussianBlur(m,(0,0),feather).astype(np.float32)[...,None]/255
    return (a*(1-m)+b*m).astype(np.uint8)
def jitter_track(n_frames,amount_px=6,rot_deg=0.6,hold=2,seed=0):
    """'Trickster'-style random jitter: a new random offset every `hold` frames (stepped, not smooth). Returns (n,3) dx,dy,rot."""
    r=np.random.RandomState(seed); out=np.zeros((n_frames,3),np.float32)
    for i in range(0,n_frames,hold): out[i:i+hold]=[r.uniform(-1,1)*amount_px,r.uniform(-1,1)*amount_px,r.uniform(-1,1)*rot_deg]
    return out
def wiggle(n_frames,freq=2.0,amp_px=8,rot_deg=0.4,fps=60,seed=0):
    """Smooth handheld wiggle (AE wiggle()): sum of 3 sines with random phases."""
    r=np.random.RandomState(seed); t=np.arange(n_frames)/fps; ph=r.uniform(0,2*np.pi,(3,3)); out=np.zeros((n_frames,3),np.float32)
    for j,a in enumerate((amp_px,amp_px,rot_deg)):
        out[:,j]=a*sum(np.sin(2*np.pi*freq*m*t+ph[j,i])/(i+1) for i,m in enumerate((1,1.7,2.9)))/1.6
    return out
def flicker(img,seed,amount=0.25):                # random exposure flicker (film / trickster)
    r=np.random.RandomState(seed); return np.clip(img.astype(np.float32)*(1+r.uniform(-amount,amount)),0,255).astype(np.uint8)
def paper_texture(shape,seed=0,tone=(236,240,244),grain=10,fibers=180):
    """Paper-like background/overlay: tone + soft noise + fibres. Multiply over footage for a print look, or use behind cutouts."""
    H,W=shape[:2]; r=np.random.RandomState(seed); base=np.ones((H,W,3),np.float32)*np.array(tone,np.float32)
    n=cv2.GaussianBlur(r.randn(H//4,W//4).astype(np.float32),(0,0),2); n=cv2.resize(n,(W,H))*grain
    base+=n[...,None]; f=np.zeros((H,W),np.float32)
    for _ in range(fibers):
        x,y=r.randint(0,W),r.randint(0,H); a=r.uniform(0,np.pi); L=r.randint(10,50)
        cv2.line(f,(x,y),(int(x+L*np.cos(a)),int(y+L*np.sin(a))),1.0,1)
    base-=cv2.GaussianBlur(f,(0,0),0.8)[...,None]*18
    return np.clip(base,0,255).astype(np.uint8)
def apply_shake(img,dx,dy,rot,zoom=1.0):           # apply one row of shake/jitter/wiggle with edge mirroring
    return mirror_edges(img,zoom,rot,dx,dy)

# ================= v4 additions (2026-11-21): techniques learned from the NAYDEH "CSM x Tiffany Day" reference =================
# All functions take/return BGR frames (uint8 or float32) at any resolution. k = progress 0..1 of an effect window.
def smoothstep(x): x=np.clip(x,0,1); return x*x*(3-2*x)
# ---------------- colour chapters
PALETTES.update(
    blue_pool=[(0,(25,8,0)),(0.5,(200,110,30)),(1,(255,245,220))],          # calm/emotional chapter (underwater, night)
    red_chapter=[(0,(0,0,8)),(0.55,(30,30,190)),(1,(170,190,255))],          # violence / stop / tension chapter
    magenta_red=[(0,(40,0,30)),(0.5,(200,20,230)),(1,(60,60,255))],          # duotone accent behind big words
    false_colour=[(0,(60,10,10)),(0.3,(200,30,140)),(0.55,(60,200,60)),(0.8,(30,230,255)),(1,(255,255,255))],  # thermal hit frames
    warm_city=[(0,(10,10,20)),(0.5,(40,120,220)),(1,(200,240,255))],         # night lights / romance
    pastel_end=[(0,(90,70,80)),(0.5,(210,180,200)),(1,(255,250,250))])       # resolution / ending
def chapter_look(img,name,amount=0.8):
    """section colour world: gradient map blended with the original so line detail survives. Change only at phrase starts."""
    gm=gradient_map(img,PALETTES[name]).astype(np.float32); return np.clip(img.astype(np.float32)*(1-amount)+gm*amount,0,255).astype(np.uint8)
def bloom(img,amount=0.6,thresh=110):
    """clean luminous look (the reference relies on bloom, not grain): two-radius glow from a lower threshold"""
    return glow(np.clip(img,0,255).astype(np.uint8),amount,thresh)
# ---------------- colour-key masks
def hue_range_mask(img,name="red",smin=110,vmin=90,blur=1.5):
    """float HxW mask of a colour family: red, orange, yellow, green, cyan, blue, purple, pink"""
    R=dict(red=[(0,8),(170,180)],orange=[(8,22)],yellow=[(22,35)],green=[(35,85)],cyan=[(85,100)],blue=[(100,130)],purple=[(130,150)],pink=[(150,170)])[name]
    hsv=cv2.cvtColor(np.clip(img,0,255).astype(np.uint8),cv2.COLOR_BGR2HSV); m=np.zeros(hsv.shape[:2],np.float32)
    for a,b in R: m=np.maximum(m,((hsv[...,0]>=a)&(hsv[...,0]<b)&(hsv[...,1]>=smin)&(hsv[...,2]>=vmin)).astype(np.float32))
    return cv2.GaussianBlur(m,(0,0),blur) if blur else m
# ---------------- glow-only fade (picture sinks, one colour stays and glows, then trails)
def keep_hue_fade(img,k,mask=None,hue="red",color=None,glow_amt=1.6,history=None,trail=0.82):
    """k 0..1: everything fades to black except `mask` (or the hue family), which glows. Pass a list of previous outputs as
    history to leave light trails (camera/clip motion turns the glow into streaks). Cue: the last note before a silence/break."""
    m=mask if mask is not None else hue_range_mask(img,hue)
    f=img.astype(np.float32); keep=f*m[...,None]
    if color is not None: keep=np.float32(color)*m[...,None]*(0.6+0.4*f.mean(2,keepdims=True)/255)
    g=(cv2.GaussianBlur(m,(0,0),6)*1.2+cv2.GaussianBlur(m,(0,0),22)*1.4)[...,None]*(keep.max((0,1))+1e-3)/max(keep.max(),1)*255
    out=f*(1-smoothstep(k))+screen(keep,g*glow_amt*0.5)*smoothstep(k)
    if history:
        for i,h in enumerate(reversed(history)): out=np.maximum(out,h*(trail**(i+1)))
    return np.clip(out,0,255)
# ---------------- brightness-threshold reveal / hide
def luma_matte(img,k,mode="reveal",soft=0.10,blur=2.0):
    """reveal: brightest areas appear first (k 0->1). hide: darkest areas vanish first (k 0->1). Returns float HxW."""
    g=cv2.GaussianBlur(cv2.cvtColor(np.clip(img,0,255).astype(np.uint8),cv2.COLOR_BGR2GRAY),(0,0),blur).astype(np.float32)/255
    k=float(np.clip(k,0,1))
    if mode=="reveal": thr=1-k*(1+soft); return smoothstep((g-thr)/soft)
    thr=k*(1+soft)-soft; return smoothstep((g-thr)/soft)
def luma_reveal(a,b,k,bg=None):
    """transition: b appears brightest-first over a (or over bg/black). Cue: a vocal entry or melody turn after silence."""
    base=np.zeros_like(b,np.float32) if bg is None and a is None else (a if a is not None else bg).astype(np.float32)
    m=luma_matte(b,k,"reveal")[...,None]; return base*(1-m)+b.astype(np.float32)*m
def luma_hide(a,k,to=None):
    """a vanishes darkest-first (into black or `to`). Cue: end of a phrase before a pause."""
    base=np.zeros_like(a,np.float32) if to is None else to.astype(np.float32)
    m=luma_matte(a,k,"hide")[...,None]; return base*(1-m)+a.astype(np.float32)*m
# ---------------- neon / electric path lines
def neon_path(shape,pts,k_draw=1.0,color=(40,40,255),width=4,glow=(6,22),electric=0.0,seed=0,fade=1.0):
    """additive glow layer of a hand-placed polyline (pixel points), drawn on progressively (k_draw 0..1).
    electric>0 adds per-frame jagged noise (lightning/energy line; change seed every frame). Composite: screen(img, layer)."""
    H,W=shape[:2]; P=np.float32(pts)
    if len(P)<2: return np.zeros((H,W,3),np.float32)
    seg=np.hypot(*np.diff(P,axis=0).T); cum=np.r_[0,np.cumsum(seg)]; Lt=cum[-1]*float(np.clip(k_draw,0,1))
    n=max(2,int(cum[-1]/6)); s=np.linspace(0,Lt,n); xs=np.interp(s,cum,P[:,0]); ys=np.interp(s,cum,P[:,1])
    if electric>0:
        r=np.random.RandomState(seed); d=np.stack([np.gradient(ys),-np.gradient(xs)],1); d/=np.linalg.norm(d,axis=1,keepdims=True)+1e-6
        off=np.convolve(r.normal(0,1,n),np.ones(3)/3,'same')*electric; xs=xs+d[:,0]*off; ys=ys+d[:,1]*off
    L=np.zeros((H,W),np.float32); cv2.polylines(L,[np.int32(np.stack([xs,ys],1))],False,1.0,max(1,int(width)),cv2.LINE_AA)
    g=(cv2.GaussianBlur(L,(0,0),glow[0])*1.8+cv2.GaussianBlur(L,(0,0),glow[1])*1.6)
    return np.clip((g[...,None]*np.float32(color)*1.4+L[...,None]*255)*fade,0,255)
# ---------------- spin / rotational blur
def rotational_blur(img,angle_deg,center=None,steps=9):
    """blur along circles around center (spin motion). angle_deg = total sweep"""
    H,W=img.shape[:2]; c=center or (W/2,H/2); acc=np.zeros((H,W,3),np.float32)
    for a in np.linspace(-angle_deg/2,angle_deg/2,steps):
        M=cv2.getRotationMatrix2D(c,float(a),1.0); acc+=cv2.warpAffine(img,M,(W,H),borderMode=cv2.BORDER_REFLECT).astype(np.float32)
    return acc/steps
def spin_whip(a,b,k,max_deg=110,blur_deg=40):
    """a spins out with rotational blur, b spins in from the opposite side (6-10 frames). Cue: fill end / section change."""
    H,W=a.shape[:2]; e=ease_in_out(k); img,ang=(a,max_deg*e*2) if k<0.5 else (b,-max_deg*(1-e)*2)
    M=cv2.getRotationMatrix2D((W/2,H/2),float(ang),1+0.15*np.sin(np.pi*k)); r=cv2.warpAffine(img,M,(W,H),borderMode=cv2.BORDER_REFLECT)
    return rotational_blur(r,blur_deg*np.sin(np.pi*k)+0.1)
# ---------------- light-streak cross + ring, radial burst, white-out
def light_cross(shape,k,center=(0.5,0.5),color=(60,200,255),ring=True,tilt=6,thick=3):
    """anamorphic horizontal+vertical streaks with an expanding ring (k 0..1, flashes in fast then lingers). Cue: build peak, pin pull, hero reveal."""
    H,W=shape[:2]; cx,cy=center[0]*W,center[1]*H; a=np.clip(k/0.15,0,1)*(1-0.6*np.clip((k-0.15)/0.85,0,1)); L=np.zeros((H,W),np.float32)
    for ang in (tilt,90+tilt):
        dx,dy=np.cos(np.radians(ang))*W*1.2,np.sin(np.radians(ang))*W*1.2; cv2.line(L,(int(cx-dx),int(cy-dy)),(int(cx+dx),int(cy+dy)),1.0,thick,cv2.LINE_AA)
    if ring: cv2.circle(L,(int(cx),int(cy)),int(H*(0.08+0.9*ease_in_out(min(k*1.6,1)))),1.0,max(2,thick),cv2.LINE_AA)
    g=cv2.GaussianBlur(L,(0,0),5)*1.8+cv2.GaussianBlur(L,(0,0),25)*1.6+cv2.GaussianBlur(L,(0,0),70)*1.2
    core=np.exp(-((np.mgrid[0:H,0:W][1]-cx)**2+(np.mgrid[0:H,0:W][0]-cy)**2)/(2*(H*0.05)**2)).astype(np.float32)
    return np.clip(((g+core*1.5)[...,None]*np.float32(color)*1.3+L[...,None]*255)*a,0,255)
def radial_burst(shape,k,center=(0.5,0.5),color=(80,200,255),n=70,seed=0):
    """light rays exploding from a point (k 0..1). Cue: landing on a close-up (eye, object), fireworks"""
    H,W=shape[:2]; cx,cy=center[0]*W,center[1]*H; r=np.random.RandomState(seed); L=np.zeros((H,W),np.float32); a=np.sin(np.pi*np.clip(k,0,1))
    for _ in range(n):
        ang=r.rand()*6.283; r0=H*0.05*(1+3*k); ln=r.uniform(0.4,1.2)*W*(0.4+0.8*k)
        cv2.line(L,(int(cx+r0*np.cos(ang)),int(cy+r0*np.sin(ang))),(int(cx+ln*np.cos(ang)),int(cy+ln*np.sin(ang))),r.uniform(0.4,1),r.randint(1,5),cv2.LINE_AA)
    g=cv2.GaussianBlur(L,(0,0),3)+cv2.GaussianBlur(L,(0,0),18)*1.4
    return np.clip((g[...,None]*np.float32(color)*1.4+L[...,None]*200)*a,0,255)
def whiteout(img,k,leak=(200,90,255)):
    """fade to white through a coloured light leak (k 0..1). Cue: end of an intro phrase, before a new section"""
    f=img.astype(np.float32); H,W=f.shape[:2]; e=smoothstep(k)
    lk=light_leak((H,W),k*3,0.9*np.sin(np.pi*min(k*1.2,1)),colors=(leak,(255,255,255),(160,120,255)))
    return np.clip(screen(f,lk)*(1-e)+255*e,0,255)
# ---------------- kaleidoscope / silhouette
def kaleidoscope(img,segments=6,rot=0.0,center=None):
    """mirror-tiled polar kaleidoscope. Cue: hat-roll fill, psychedelic accent (0.2-0.5 s)"""
    H,W=img.shape[:2]; cx,cy=center or (W/2,H/2); yy,xx=np.mgrid[0:H,0:W].astype(np.float32); r=np.hypot(xx-cx,yy-cy)
    a=(np.arctan2(yy-cy,xx-cx)+np.radians(rot))%(2*np.pi); w=2*np.pi/segments; a=a%w; a=np.where(a>w/2,w-a,a)
    return cv2.remap(img,(cx+r*np.cos(a)).astype(np.float32),(cy+r*np.sin(a)).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
def silhouette(img,mask=None,dark_subject=True,thresh=None,fg=(250,250,250),bg=(0,0,0)):
    """flat silhouette (white on black by default). With no mask: brightness key (dark subject on light ground, or the reverse).
    Cue: final hit / emotional freeze; break after a drop"""
    if mask is None:
        g=cv2.GaussianBlur(cv2.cvtColor(np.clip(img,0,255).astype(np.uint8),cv2.COLOR_BGR2GRAY),(0,0),2).astype(np.float32)
        t=thresh if thresh is not None else float(cv2.threshold(g.astype(np.uint8),0,255,cv2.THRESH_BINARY+cv2.THRESH_OTSU)[0]); mask=smoothstep(((t-g) if dark_subject else (g-t))/18+0.5)*(g>6)   # g<=6 = letterbox bars, never subject
    m=mask[...,None]; return np.float32(bg)*(1-m)+np.float32(fg)*m
# ---------------- text with footage inside, stacked kinetic text, perspective text
def footage_text(footage,word,t,letter_times,height=None,pos=(0.5,0.5),bg=None,stretch=1.0,font=None,blur_in=0.10,
                 glitch_from=None,seed=0,outline_color=None):
    """letters of `word` appear at letter_times (one per syllable/beat), each blurred in; the letters are windows onto `footage`.
    bg None = black. glitch_from: time to start breaking the word up (RGB slices). Cue: a held vocal word, a title on a melody run."""
    H,W=footage.shape[:2]; height=height or int(H*0.3); full=text_mask(word,height,stretch,font); fw=full.shape[1]
    sc=min(1.0,W*0.9/fw); m=np.zeros((H,W),np.float32); boxes,_=word_boxes(word,height,0.10,stretch)
    for i,(a,b) in enumerate(boxes):
        if i>=len(letter_times) or t<letter_times[i]: continue
        part=np.zeros_like(full); part[:,a:b]=full[:,a:b]; dt=t-letter_times[i]; bl=max(0.0,1-dt/blur_in)
        pm=place((H,W),part,pos[0]*W,pos[1]*H,sc*(1+0.25*bl))
        if bl>0: pm=cv2.GaussianBlur(pm,(0,0),1+14*bl)
        m=np.maximum(m,pm)
    out=(np.zeros_like(footage,np.float32) if bg is None else bg.astype(np.float32))*(1-m[...,None])+footage.astype(np.float32)*m[...,None]
    if outline_color is not None:
        mb=(m>0.5).astype(np.uint8); o=(cv2.dilate(mb,K(5))-mb).astype(np.float32); out=out*(1-o[...,None])+np.float32(outline_color)*o[...,None]
    if glitch_from is not None and t>=glitch_from: out=glitch(np.clip(out,0,255).astype(np.uint8),seed+int(t*60)).astype(np.float32)
    return out
def pick_font(item,t,fps=60):
    """v1.9.0 font roulette: item "fonts":[paths] + "font_every": frames (default 2) cycles the font every N frames
    (R6 reference: one held word, fonts swap every 2 f). Without "fonts" returns item "font" (old behaviour)."""
    fl=item.get("fonts")
    if not fl: return item.get("font")
    return fl[int(t*fps/max(1,int(item.get("font_every",2))))%len(fl)]
def kinetic_stack(base,items,t,shape=None):
    """stacked kinetic text: items=[dict(word,t_on,x,y,height(frac of H),color=(b,g,r),font=None,neon=True,style='pop',t_off=None,align='left')].
    Words pop in on their syllable and stay (or leave at t_off). Mixed weights/colours per word. Cue: a vocal phrase over a calm shot."""
    H,W=base.shape[:2]; out=base.astype(np.float32)
    for it in items:
        if t<it["t_on"] or (it.get("t_off") is not None and t>it["t_off"]+0.08): continue
        h=int(H*it.get("height",0.12)); m=text_mask(it["word"],h,it.get("stretch",1.0),pick_font(it,t)); w=m.shape[1]; dt=t-it["t_on"]
        sc={"pop":1+0.35*spring(dt,6,0.06),"slam":1+0.6*np.exp(-dt/0.05)}.get(it.get("style","pop"),1.0)
        x=it["x"]*W+(w/2 if it.get("align","left")=="left" else 0); pm=place((H,W),m,x,it["y"]*H,sc)
        if it.get("t_off") is not None and t>it["t_off"]: pm*=max(0,1-(t-it["t_off"])/0.08)
        out=composite_text(out,pm,None,tuple(it.get("color",(255,255,255))),"neon" if it.get("neon",True) else "normal",False,it.get("glow",10))
    return out
def perspective_text(shape,word,quad,height=240,font=None,outline=0,stretch=1.0):
    """text mask warped onto a plane (wall, floor, sign). quad = 4 (x,y) fractions tl,tr,br,bl. Cue: a word that 'lives' in the scene"""
    H,W=shape[:2]; m=text_mask(word,height,stretch,font,outline); h,w=m.shape
    M=cv2.getPerspectiveTransform(np.float32([[0,0],[w,0],[w,h],[0,h]]),np.float32([[x*W,y*H] for x,y in quad])); return cv2.warpPerspective(m,M,(W,H))
# ---------------- 3D panel wall (collage of clips on a tilted plane, panels pop in)
def panel_wall(shape,panels,t,cam,bg=(0,0,0),pop_len=0.22,dof=0.0,focus=None,border=0.012):
    """panels=[dict(img=BGR frame (current frame of that clip), u,v,w,h (wall units, ~1 unit = frame height), pop=t_appear)]
    cam=dict(yaw,pitch,roll (deg), x,y (pan, wall units), dist (wall units), f (focal, frac of H)). Animate cam over time yourself.
    Each panel: white card -> image, scaling 0.85->1 and blurred -> sharp over pop_len. dof>0 blurs panels by depth.
    Cue: a melodic intro / memory montage; one panel per note or word."""
    H,W=shape[:2]; out=np.zeros((H,W,3),np.float32)+np.float32(bg)
    ya,pi,ro=[np.radians(cam.get(k,0)) for k in ("yaw","pitch","roll")]
    Ry=np.array([[np.cos(ya),0,np.sin(ya)],[0,1,0],[-np.sin(ya),0,np.cos(ya)]]); Rx=np.array([[1,0,0],[0,np.cos(pi),-np.sin(pi)],[0,np.sin(pi),np.cos(pi)]])
    Rz=np.array([[np.cos(ro),-np.sin(ro),0],[np.sin(ro),np.cos(ro),0],[0,0,1]]); R=Rz@Rx@Ry; f=cam.get("f",1.1)*H; dist=cam.get("dist",2.2)
    items=[]
    for p in panels:
        if t<p.get("pop",-1e9): continue
        u=min(max((t-p.get("pop",-1e9))/pop_len,0),1); s=0.85+0.15*smoothstep(u); cu,cv_=p["u"]+p["w"]/2,p["v"]+p["h"]/2
        hw,hh=p["w"]/2*s*(1-border),p["h"]/2*s*(1-border)
        C=np.array([[cu-hw,cv_-hh,0],[cu+hw,cv_-hh,0],[cu+hw,cv_+hh,0],[cu-hw,cv_+hh,0]])-np.array([cam.get("x",0),cam.get("y",0),0])
        P3=C@R.T+np.array([0,0,dist])
        if (P3[:,2]<=0.05).any(): continue
        P2=np.float32(np.stack([W/2+f*P3[:,0]/P3[:,2],H/2+f*P3[:,1]/P3[:,2]],1)); items.append((P3[:,2].mean(),p,u,P2))
    for z,p,u,P2 in sorted(items,key=lambda x:-x[0]):
        src=p["img"]; h,w=src.shape[:2]; M=cv2.getPerspectiveTransform(np.float32([[0,0],[w,0],[w,h],[0,h]]),P2)
        card=src.astype(np.float32)
        if u<1: wt=np.clip(1-u/0.45,0,1); card=card*(1-wt)+255*wt
        bl=(1-u)*10+(dof*abs(z-(focus or dist)) if dof>0 else 0)
        if bl>0.3: card=cv2.GaussianBlur(card,(0,0),bl*w/640)
        warped=cv2.warpPerspective(card,M,(W,H)); msk=cv2.warpPerspective(np.ones((h,w),np.float32),M,(W,H))[...,None]
        out=out*(1-msk)+warped*msk
    return out

def hue_blobs(img,hue="green",n=2,min_area=30,max_frac=0.02,region=None):
    """centres of the n largest small blobs of a colour family: finds anime eyes (iris colour) or a glowing object
    automatically. region=(x0,y0,x1,y1) fractions limits the search. Returns [(x,y)] in pixels, largest first."""
    H,W=img.shape[:2]; m=(hue_range_mask(img,hue,smin=70,vmin=50,blur=0)>0.5).astype(np.uint8)
    if region: x0,y0,x1,y1=region; r=np.zeros_like(m); r[int(y0*H):int(y1*H),int(x0*W):int(x1*W)]=1; m*=r
    m=cv2.morphologyEx(m,cv2.MORPH_OPEN,K(3)); k_,lab,st,cen=cv2.connectedComponentsWithStats(m)
    c=[(st[i,4],tuple(cen[i])) for i in range(1,k_) if min_area<=st[i,4]<=max_frac*H*W]
    return [p for _,p in sorted(c,reverse=True)[:n]]
def point_mask(shape,points,radius):
    H,W=shape[:2]; m=np.zeros((H,W),np.float32)
    for x,y in points: cv2.circle(m,(int(x),int(y)),max(2,int(radius)),1.0,-1,cv2.LINE_AA)
    return cv2.GaussianBlur(m,(0,0),max(1,radius/3))
