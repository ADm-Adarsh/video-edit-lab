import sys, subprocess, numpy as np, cv2
sys.path.insert(0,"intro"); sys.path.insert(0,"v5"); from mask import refine
sys.path.insert(0,'v6'); from font import word_inter, glyph_inter
cv2.setNumThreads(2)
W,H=1920,1080; CX,CY=W/2,H/2; DROP=3.056; NI=int(np.ceil((DROP-1/60)*60))  # frames 0..NI-1 are intro
NPREV=int(3.6*60)
# ---- source frames (tw #8)
T0=13.12; d=subprocess.run(["ffmpeg","-loglevel","error","-ss",str(T0),"-i","tw.mp4","-frames:v","172","-vf",f"scale={W}:{H}","-f","rawvideo","-pix_fmt","bgr24","-"],stdout=subprocess.PIPE).stdout
FR=np.frombuffer(d,np.uint8).reshape(-1,H,W,3); print("src frames",len(FR),flush=True)
u=np.linspace(0,1,400); sp=np.interp(u,[0,.5,.85,1],[.75,.8,1.0,1.6]); cum=np.concatenate([[0],np.cumsum((sp[1:]+sp[:-1])/2*np.diff(u))])
dis=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
gx,gy=np.meshgrid(np.arange(W,dtype=np.float32),np.arange(H,dtype=np.float32)); fc={}
def src_at(t):
    s=DROP*np.interp(t/DROP,u,cum)*60; i=int(s); a=s-i; i=min(i,len(FR)-2)
    if a<0.04: return FR[i],T0+i/60
    if a>0.96: return FR[i+1],T0+(i+1)/60
    if i not in fc:
        A=cv2.cvtColor(cv2.resize(FR[i],(960,540)),cv2.COLOR_BGR2GRAY); B=cv2.cvtColor(cv2.resize(FR[i+1],(960,540)),cv2.COLOR_BGR2GRAY)
        fc[i]=(cv2.resize(dis.calc(A,B,None),(W,H))*2).astype(np.float32)
    F=fc[i]; a=np.float32(a)
    Aw=cv2.remap(FR[i],gx-a*F[...,0],gy-a*F[...,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    Bw=cv2.remap(FR[i+1],gx+(1-a)*F[...,0],gy+(1-a)*F[...,1],cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    return cv2.addWeighted(Aw,float(1-a),Bw,float(a),0),T0+s/60
# ---- grade
x=np.linspace(0,1,256,dtype=np.float32)
def curve(x,st,ht):
    y=np.clip((x-0.03)/0.95,0,1)**0.90; y=y+0.16*(y-0.5)*(1-np.abs(2*y-1))*2; y=np.clip(y,0,1); return np.clip(y+st*(1-y)**2+ht*y**2,0,1)
LUT=(np.stack([curve(x,.03,-.03),curve(x,.012,0),curve(x,-.018,.03)],-1)*255).astype(np.uint8).reshape(256,1,3)
def grade(im): im=cv2.LUT(im,LUT); g=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY); return cv2.addWeighted(im,1.18,cv2.merge([g,g,g]),-0.18,0)
yy,xx=np.mgrid[0:H,0:W].astype(np.float32); vig=np.clip(1-0.30*(((xx-CX)/CX)**2+((yy-CY)/CY)**2)**1.2,0.55,1)[...,None]
# ---- door opening curve: creep during the pause, accelerate through the lift bar, fully open on the drop
def door_open(t):
    if t<0.55: return 0.0
    if t<1.456: return 0.07*((t-0.55)/(1.456-0.55))**1.6
    v=(t-1.456)/(DROP-1/60-1.456); v=min(max(v,0),1); return 0.07+0.93*v**2.6
ys=np.arange(H,dtype=np.float32)[:,None]
rngt=np.random.RandomState(7); doortex=cv2.GaussianBlur(rngt.normal(0,1,(H//4,W//4)).astype(np.float32),(0,0),6); doortex=cv2.resize(doortex,(W,H))
doortex=(14+6*doortex/np.abs(doortex).max())[...,None]*np.float32([1.0,1.0,1.08])
sub=np.load("subenv.npy")
TXT,BOX=word_inter("ADMELIODAS",110,0.14,1.35)
TXT=TXT.astype(np.float32)/255; TH,TW=TXT.shape
LET_T=[1.056+0.1*k-1/60 for k in range(10)]; SCR_T=0.756-1/60
SCR="AXZKRNVWTHEMSDLOQGBY"; GC={}
def gl(ch):
    if ch not in GC: GC[ch]=glyph_inter(ch,TH,1.35).astype(np.float32)/255
    return GC[ch]
def spring(dt,A=0.42,f=5.0,dec=0.075): return 1+A*np.exp(-dt/dec)*np.cos(2*np.pi*f*dt) if dt>=0 else 0
def text_layer(t,n):
    F=np.zeros((H,W),np.float32); x0=int(CX-TW/2)
    if t<SCR_T: return F
    gs=1.0; ga=min((t-SCR_T)/0.06,1)
    if n>=NI-6: k=(n-(NI-6))/6.0; gs=1+0.5*k**1.6; ga=1-k**1.3
    step=int((t-SCR_T)/0.05)
    for i,(a,b) in enumerate(BOX):
        dt=t-LET_T[i]
        if dt>=0: g=TXT[:,a:b]; sc=spring(dt)*gs; al=ga
        else:
            r=np.random.RandomState(1000+i*97+step); g=gl(SCR[r.randint(len(SCR))]); sc=gs; al=ga*0.75
        gh,gw=g.shape; nh,nw=max(1,int(gh*sc)),max(1,int(gw*sc)); gg=cv2.resize(g,(nw,nh),interpolation=cv2.INTER_LINEAR)
        cx=x0+(a+b)/2; cx=CX+(cx-CX)*gs; xx=int(cx-nw/2); yy=int(CY-nh/2)
        xs,xe=max(xx,0),min(xx+nw,W); ys,ye=max(yy,0),min(yy+nh,H)
        if xe>xs and ye>ys: F[ys:ye,xs:xe]=np.maximum(F[ys:ye,xs:xe],gg[ys-yy:ye-yy,xs-xx:xe-xx]*al)
    return F
def frame(n):
    t=n/60.0; src,st=src_at(t)
    z=1.0+0.025*(t/1.456) if t<1.456 else 1.025+0.06*((t-1.456)/1.6)**1.8
    pulse=0.012*sub[n] if t>1.8 else 0; z*=1+pulse
    M=np.float32([[z,0,CX-z*CX],[0,z,CY-z*CY]])
    srcw=cv2.warpAffine(src,M,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101)
    m=refine(cv2.resize(src,(960,540),interpolation=cv2.INTER_AREA),st)
    m=cv2.warpAffine(cv2.resize(m,(W,H),interpolation=cv2.INTER_LINEAR),M,(W,H))
    a=cv2.GaussianBlur(m.astype(np.float32)/255.0,(0,0),1.6)[...,None]
    G=grade(srcw).astype(np.float32)
    # background = graded frame behind the doors
    e=door_open(t); gap=e*CY
    inside=((ys>=CY-gap)&(ys<=CY+gap)).astype(np.float32)
    inside=cv2.GaussianBlur(inside,(1,0),0) if False else inside
    dt=np.maximum(ys-(CY-gap),0); db=np.maximum((CY+gap)-ys,0)
    shade=(1-0.6*np.exp(-dt/40))*(1-0.6*np.exp(-db/40))
    bg=G*(inside*shade)[...,None] + doortex*(1-inside)[...,None]
    # light seam on the door edges
    edge=(np.exp(-np.abs(ys-(CY-gap))/2.5)+np.exp(-np.abs(ys-(CY+gap))/2.5))*(1-0.6*e)
    halo=(np.exp(-np.abs(ys-(CY-gap))/30)+np.exp(-np.abs(ys-(CY+gap))/30))*0.35*(1-e)
    if t>=0.5: bg=bg+((edge*210+halo*120)[...,None]*np.float32([0.65,0.85,1.0]))*min((t-0.5)/0.3,1)
    # characters on top with rim light (backlight), fading in from black
    fin=np.clip(t/0.7,0,1)**1.4
    rim=np.clip(cv2.GaussianBlur(m.astype(np.float32)/255.0,(0,0),9)-a[...,0]*0.92,0,1)[...,None]
    rimI=(0.9*(1-e)+0.15)*fin
    fg=G*fin
    out=bg*(1-a*fin)+fg*a
    if t>=SCR_T:
        F=text_layer(t,n)
        if F.max()>0:
            Fb=(F>0.5).astype(np.uint8)
            O=cv2.dilate(Fb,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(15,15))).astype(np.float32)-Fb
            O=cv2.GaussianBlur(O,(0,0),0.9)*F.max(); Fs=cv2.GaussianBlur(F,(0,0),0.8)
            onbg=Fs[...,None]*(1-a)          # text fill sits behind the fighters
            out=out*(1-0.55*onbg)+np.float32([38,38,40])*0.35*onbg
            onch=(Fs[...,None]*a)             # where the word crosses the fighters: negative blend
            out=out*(1-0.92*onch)+np.abs(235-out)*0.92*onch
            pulse=0.55+0.9*sub[n]
            glow=cv2.GaussianBlur(O,(0,0),7)*pulse
            out=255-(255-out)*(1-np.clip(glow,0,1)[...,None]*np.float32([0.0,0.45,1.0])*0.6)
            out=out*(1-O[...,None])+np.float32([10,120,255])*O[...,None]
    out=out+rim*rimI*np.float32([170,200,235])
    out=out*vig
    # lift-bar intensity: subtle speed blur on last 8 frames
    if n>=NI-8:
        k=(n-(NI-8))/8.0; h=cv2.resize(np.clip(out,0,255).astype(np.uint8),(W//2,H//2)).astype(np.float32); acc=np.zeros_like(h)
        for s in np.linspace(0,0.05*k,6):
            zz=1+s; acc+=cv2.warpAffine(h,np.float32([[zz,0,W/4-zz*W/4],[0,zz,H/4-zz*H/4]]),(W//2,H//2),borderMode=cv2.BORDER_REFLECT_101)
        out=cv2.resize(acc/6,(W,H))
    gr=cv2.resize(np.random.RandomState(n).normal(0,1,(270,480)).astype(np.float32),(W,H))*6
    return np.clip(out+gr[...,None],0,255).astype(np.uint8)
def after(n,cache={}):
    # preview tail: drop cut into next shot with 2-frame B&W impact
    if 'fr' not in cache:
        dd=subprocess.run(["ffmpeg","-loglevel","error","-ss","380.27","-i","sc.mp4","-frames:v","20","-vf",f"scale={W}:{H}","-f","rawvideo","-pix_fmt","bgr24","-"],stdout=subprocess.PIPE).stdout
        cache['fr']=np.frombuffer(dd,np.uint8).reshape(-1,H,W,3)
    k=n-NI; im=grade(cache['fr'][min(int(k/2),len(cache['fr'])-1)])
    if k<2:
        g=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY).astype(np.float32); g=np.clip((g-95)*2.5,0,255); g=255-g if k==0 else g; im=cv2.merge([g.astype(np.uint8)]*3)
    return im
if __name__=="__main__":
    if sys.argv[1]=="test":
        for s in sys.argv[2:]: cv2.imwrite(f"v7/i4_{s}.png",frame(int(s))); print("ok",s,flush=True)
    else:
        cmd=["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","bgr24","-s",f"{W}x{H}","-r","60","-i","-","-ss","0","-t","3.6","-i","music_trim.wav",
             "-map","0:v","-map","1:a","-c:v","libx264","-preset","veryfast","-crf","12","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-shortest","-movflags","+faststart",sys.argv[2]]
        p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
        for n in range(NI):
            p.stdin.write(frame(n).tobytes())
            if n%30==0: print("frame",n,flush=True)
        p.stdin.close(); p.wait(); print("done")
