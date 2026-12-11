#!/usr/bin/env python3
"""Render an edit from a shot list (edl.json) + music map, placing effects on musical cues automatically.
Usage:
  python3 render_edit.py edl.json --map map/ --audio music_trim.wav --out edit.mp4 [--preview] [--test 190,352]
edl.json:
{ "fps":60, "size":[1920,1080], "duration":27.0,
  "sources": {"a":"clips_a.mp4","b":"clips_b.mp4"},
  "intro": {"file":"intro.mp4","frames":183},                     # optional pre-rendered intro (frames 0..N-1)
  "phrases":[3.056,9.456,15.856,22.256], "break":25.456,          # landings + where hits stop
  "sections":[{"from":9.456,"to":12.656,"gain":0.35}],            # effect gain per section (default 1; intro 0)
  "slots":[ {"t":3.056,"src":"a","t0":380.85,"speed":[[0,1],[1,1]],"grade":"teal_orange",
             "whip":0, "mask":"mask_seq.npy", "mask_t0":28.85, "pop":"red_black"} , ... ],   # mask+pop optional
  "papercuts":[{"t0":5.477,"t1":5.856,"img":"freeze.png","mask":"freeze_mask.npy","grade":"teal_orange",
                "panels":["orange_dots","speed_lines"]}],
  "cues":{ "extra_landings":[], "melody_turns":[], "accents":[], "disable":[] },  # disable: e.g. ["kick_rolls","flares","shakes"]
  # ---- optional v2 features ----
  slot extras: "look":{"gradient":"neon_pink"} | {"neon_edges":[230,40,255]} | {"impact":"ink"},
               "outline":{"colors":[[40,200,255],[60,255,120],[40,40,255]],"width":6},   # needs "mask"; recolours on each accent
               "rim":[220,60,255], "flip_on_accents":true, "bg":"splatter"|[b,g,r] (replace background behind mask),
               "in":{"type":"light_burst"|"split_bands"|"torn_wipe"|"spin"|"card_flip"|"dissolve"|"dip"|"zoom"|"iris"|"glitch"|"flash","frames":8,"kind":"x"}
               (two-shot transitions read the PREVIOUS slot past its end for "frames" frames: its window_check must include them)
  "lyrics":[{"word":"PERKY","t_on":0.87,"t_off":1.1,"syllables":[[0.87,3],[0.97,2]],"style":"pop|slam|slide","pos":[0.5,0.5],
             "height":0.3,"color":[40,40,230],"behind":true,"mode":"normal|difference|neon","outline":0,"rgb":6,"font":"path.ttf"}],
  "sfx": true | {"gain":0.35,"bank":true,"events":[[t,"impact"],[t,"sub_drop",{"tags":"808"}]]},      # auto: impacts on landings, whooshes on whips/transitions, riser before the first landing, glitch on kick rolls
  "canvas":[1080,1920],                                      # final frame size; the edit is centred as a band (letterboxed) when aspect differs
  # ---- optional v4 features (reference-learned; see references/playbook.md) ----
  slot extras: "src":"black" (black slot, e.g. on mute gaps), "exact":true (cut on the exact frame, no 1-frame anticipation),
               "chapter":{"name":"blue_pool","amount":0.8}, "look":{"kaleido":6} | {"silhouette":true},
               "eyes":{"pts":[[0.42,0.38],[0.55,0.37]] | "auto":"green","region":[x0,y0,x1,y1],"color":[40,40,255],"from":0.0,"radius":18},  # auto = find iris blobs of that colour per frame
               "glow_fade":{"from":0.1,"to":0.4,"hue":"red"},                  # seconds into slot: picture sinks, one colour stays and trails
               "text_window":{"word":"REZE","letters":[t1,t2,...],"height":0.32,"glitch_from":t,"outline":[40,200,255]},
               "panel_wall":{"panels":[{"src":"a","t0":12.0,"u":0,"v":0,"w":1.6,"h":0.9,"pop":3.63}],
                             "cam":[[t,{"yaw":-28,"pitch":8,"roll":-6,"x":1.2,"y":0.5,"dist":2.4}],[t2,{...}]],"dof":0.6},
               "in":{"type":... + "luma_reveal"|"spin_whip"|"whiteout"|"light_cross"|"radial_burst"},
               "out":{"type":"luma_hide","frames":14}                          # last frames vanish darkest-first into black
  "neon_paths":[{"t_on":2.92,"t_off":3.3,"draw":0.12,"pts":[[0.62,0.2],[0.63,0.6],[0.61,0.95]],"color":[40,40,255],"width":4,"electric":0}],
  "stack":[{"word":"NOW","t_on":22.2,"x":0.30,"y":0.22,"height":0.14,"color":[255,170,40],"neon":true,"t_off":24.0}],
  "bursts":[{"t":46.72,"dur":1.6,"kind":"cross|radial","center":[0.55,0.45],"color":[60,200,255]}],
  lyrics extras: "quad":[[x,y]x4] puts the word in perspective on a wall/floor,
  "texture":{"grain":0.5,"dust":false,"bloom":0.35,"vignette":1.0},
  # ---- optional v5 features (fx_lab.py; when to use: references/fx-library.md) ----
  slot "in":{"type": slide_push|crash_zoom|fly_through|pendulum_swing|pre_reveal|silhouette_fill|eye_dive|path_wipe|ghost_trail|page_curl|bulge_cut|
             liquid_morph|twirl|kaleido_cut|slit_stretch|datamosh|pixel_sort|vhs_roll|halation_burn|luma_fade|shatter|pixelate|matte_wipe, "frames":10, ...params}
  slot "look":{ rack_focus|depth_parallax|tilt_shift|prism_edges|cel_bands|paint_smear|heat_haze|shockwave|caustics|smoke|ascii|hud|time_displace|
             crt|droste|color_isolate|film_frame|vhs|pixel_sort|bulge : {params} | true | number }
  # ---- v1.9.0 (EDIT Reels breakdown; fx-library.md "reference-learned") ----
  slot "in" also: flash_in|window_reveal|defocus_whip|silhouette_flash|inset_box ; "look" also: high_key|dither|color_box|screen_frame
  lyrics/stack items: "fonts":["a.ttf","b.otf",...], "font_every":2   (font roulette for a held word; never on song lyrics)
  "break_bars": false   (no closing letterbox after "break"; default true = old behaviour)
}
  # ---- optional v1.4.0 motion graphs (scripts/motion.py; guide: references/guides/motion-graphs.md) ----
  "motion":"v2", "motion_family":"aggressive|euphoric|tense|melancholic|brooding|dreamy|groovy"   # off when absent: old behaviour
  slot "bridge":{"kind":"push|zoom|punch|whip|swing|spin|none","dir":[1,0],"fo":7,"fi":9,"amp":0.22,"out":"suction","in":"razor_snap","yaw":9}
       (one speed spike across the cut INTO this slot; missing bridges are planned from the music: python3 -I motion.py plan)
  slot "cam":{"z":[1.04,1.08],"x":[a,b],"y":[a,b],"r":[a,b],"yaw":[a,b],"pitch":[a,b],"ease":"sine_drift"}, "drift":false, "hits":[[t,amp,"recoil"]],
       "ramp":{"hit":t,"avail":s,"fast":3.5,"lock":0.32,"end":0.85,"chain":false}   (3-phase velocity; >= 48 fps sources only)
  transition "ease":"seam_bridge" (default in v2: fastest ON the cut) ; in v2 the incoming clip plays live before the cut (pre-roll):
       its window_check must start (frames/2+1)/fps before t0
Every slot window must already pass window_check. Cuts are placed 1 frame early automatically."""
import argparse, json, os, subprocess, sys, time, numpy as np, cv2
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from fx import *
from fx_lab import LAB_TR, LAB_LOOKS, apply_look, lab_params      # v5 transitions/looks (fx_lab.py)
from collections import deque
import fx_lab as FXL, motion as MO
ap=argparse.ArgumentParser(); ap.add_argument("edl"); ap.add_argument("--map",required=True); ap.add_argument("--audio",required=True); ap.add_argument("--out",default="edit.mp4")
ap.add_argument("--preview",action="store_true",help="960x540, crf 23: fast check"); ap.add_argument("--test",default=None,help="comma list of frames -> PNGs only"); ap.add_argument("--range",default=None,help="a,b seconds")
A=ap.parse_args(); E=json.load(open(A.edl)); M=json.load(open(os.path.join(A.map,"music_map.json"))); EV=np.load(os.path.join(A.map,"envelopes.npz"))
FPS=E.get("fps",60); W,H=E.get("size",[1920,1080]); MV2=E.get("motion")=="v2"
if A.preview: W,H=W//2,H//2
SC=W/1920.0; DUR=E.get("duration",M["duration"]); NF=int(round(DUR*FPS)); T=np.arange(NF)/FPS; CX,CY=W/2,H/2
env=lambda k: np.interp(T,EV['t'],EV[k]); BASS=np.clip(np.maximum(env('sub'),env('b808')),0,1.2); MEL=env('melody'); HAT=env('hats')
DIS=set(E.get("cues",{}).get("disable",[])); BRK=E.get("break",DUR+1); PH=sorted(E.get("phrases",[])+E.get("cues",{}).get("extra_landings",[]))
def gain(t):
    if E.get("intro") and t*FPS<E["intro"]["frames"]: return 0.0
    if t>=BRK: return 0.25
    for s in E.get("sections",[]):
        if s["from"]<=t<s["to"]: return s["gain"]
    return 1.0
# ---------------- slots
S=sorted(E["slots"],key=lambda s:s["t"]); starts=np.array([int(round(s["t"]*FPS)) if s.get("exact") else cut_frame(s["t"],FPS) for s in S])
for i,s in enumerate(S):
    s["n0"]=int(starts[i]); s["n1"]=int(starts[i+1]) if i+1<len(S) else NF; s["D"]=(s["n1"]-s["n0"])/FPS
    s["tab"]=speed_table(s.get("speed",[[0,1],[1,1]]))
    if s.get("mask"): s["mseq"]=np.load(s["mask"])
def slot_of(n): return max(0,int(np.searchsorted(starts,n,side='right')-1))
class Reader:                                                    # streams a slot's frames (whole-slot caching ran out of memory on long shots)
    def __init__(self,src,t0,n,w,h):
        self.p=subprocess.Popen(["ffmpeg","-loglevel","error","-ss",f"{max(0,t0-0.0005):.4f}","-i",src,"-frames:v",str(n),"-vf",f"scale={w}:{h}","-f","rawvideo","-pix_fmt","bgr24","-"],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
        self.w,self.h,self.max,self.next,self.buf=w,h,n,0,{}
    def get(self,i):
        i=min(max(int(i),0),self.max-1)
        while self.next<=i:
            b_=self.p.stdout.read(self.w*self.h*3)
            if len(b_)<self.w*self.h*3: self.max=self.next; break
            self.buf[self.next]=np.frombuffer(b_,np.uint8).reshape(self.h,self.w,3)
            for o_ in [x for x in self.buf if x<self.next-4]: del self.buf[o_]
            self.next+=1
        if not self.buf: return np.zeros((self.h,self.w,3),np.uint8)
        return self.buf[i] if i in self.buf else self.buf[max(self.buf)]
    def close(self):
        try: self.p.kill(); self.p.stdout.close()
        except Exception: pass
_FPS={}
def src_fps(src):
    if src not in _FPS: _FPS[src]=eval(subprocess.run(["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=r_frame_rate","-of","csv=p=0",src],capture_output=True,text=True).stdout.strip())
    return _FPS[src]
for i,s in enumerate(S):                                        # v1.4.0 velocity ramps (needs src_fps)
    if MV2 and s.get("ramp") and s.get("src")!="black":                       # v1.4.0: eased 3-phase velocity, fitted to the source
        rp=s["ramp"]; r_=MO.ramp(s["D"],src_fps(E["sources"][s["src"]]),rp.get("avail",s["D"]*1.5),hit_u=min(max((rp.get("hit",s["t"]+0.22*s["D"])-s["t"])/max(s["D"],1e-3),0.05),0.9),
                     fast=rp.get("fast",3.5),lock=rp.get("lock",0.32),end=rp.get("end",0.85),chain=rp.get("chain",False),fps=FPS)
        if r_: s["speed"]=r_["speed"]; print(f"ramp slot {i} t={s['t']:.2f}: source {r_['source_s']} s (fits {r_['fits']}) -> window_check t0..t0+{r_['source_s']}")
        s["tab"]=speed_table(s.get("speed",[[0,1],[1,1]]))

CAP={}
def reader_for(k):
    if k in CAP: return CAP[k]
    s=S[k]; src=E["sources"][s["src"]]; fs=src_fps(src); L=s["D"]*s["tab"][2][-1]; pre=min(s.get("pre",0),s["t0"]) if MV2 else 0
    CAP[k]=(Reader(src,max(s["t0"]-pre,0),int(np.ceil((L+pre)*fs))+8,W,H),fs)
    for o_ in [x for x in CAP if x<k-1]: CAP[o_][0].close(); del CAP[o_]
    return CAP[k]
def source(k,n):
    s=S[k]
    if s.get("src")=="black": return np.zeros((H,W,3),np.uint8),0.0,min((n-s["n0"])/max(s["D"]*FPS,1),1)
    R,fs=reader_for(k); tau=max(n-s["n0"],0)/FPS; u=min(tau/max(s["D"],1e-6),1); ut,sp,cum=s["tab"]
    srel=s["D"]*np.interp(u,ut,cum); speed=float(np.interp(u,ut,sp)); pre=min(s.get("pre",0),s["t0"]) if MV2 else 0
    if pre and n<s["n0"]: srel=max((n-s["n0"])/FPS*speed,-pre)                 # v2 pre-roll: live frames before the cut
    f=(srel+pre)*fs; i0=int(f); a=f-i0
    A0=R.get(i0); A1=R.get(i0+1)
    img=flow_interp(A0,A1,a) if (speed<0.9 and 0.04<a<0.96) else (A0 if a<0.5 else A1)
    return img,s["t0"]+srel,u
PW={}                                                           # panel-wall readers (small, one per panel)
def panel_frame(k,j,p,t):
    key=(k,j)
    if key not in PW:
        src=E["sources"][p["src"]]; PW[key]=(Reader(src,p["t0"],int(np.ceil((S[k]["D"]+1)*src_fps(src)))+8,640,360),src_fps(src))
        for o_ in [x for x in PW if x[0]<k]: PW[o_][0].close(); del PW[o_]
    R,fs=PW[key]; return R.get(max(t-max(p.get("pop",S[k]["t"]),S[k]["t"]),0)*fs*p.get("speed",1.0))
def cam_at(keys,t):
    if t<=keys[0][0]: return dict(keys[0][1])
    if t>=keys[-1][0]: return dict(keys[-1][1])
    for (ta,ca),(tb,cb) in zip(keys[:-1],keys[1:]):
        if ta<=t<=tb:
            e=ease_in_out((t-ta)/max(tb-ta,1e-6)); return {k_:ca.get(k_,0)*(1-e)+cb.get(k_,0)*e for k_ in set(ca)|set(cb)}
# ---------------- cues from the music map
att=[]                                                          # 808 attacks from the envelope
b=np.maximum(EV['b808'],EV['sub']); o=np.maximum(0,np.diff(np.log(b+1e-3),prepend=0))
import scipy.signal as sg
pk,_=sg.find_peaks(o,height=0.15,distance=8)
for i in pk:
    v=float(b[i:i+8].max())
    if v>0.6 and EV['t'][i]>0.5: att.append((float(EV['t'][i]),v))
ZS=spring_track(NF,att,lambda v,t:0.075*min(v,1.1)**1.6*gain(t),fps=FPS)
ATT=decay_env(NF,[(t,v*gain(t)) for t,v in att],3,FPS)
beat=M["beat"]; bar=M["bar"]; db=M["downbeat"]; half="half" in M["feel"]
snares=[db+bar*k+(2*beat if half else beat) for k in range(int(DUR/bar)+1)]+([] if half else [db+bar*k+3*beat for k in range(int(DUR/bar)+1)])
snares=[t for t in snares if 0<t<DUR and gain(t)>=0.9]
if "shakes" in DIS: snares=[]
shk=[(t,(60 if any(abs(t-p)<0.05 for p in PH) else 36)*SC,0 if i%2 else 180,1.6 if any(abs(t-p)<0.05 for p in PH) else 0.9) for i,t in enumerate(sorted(snares+PH))]
SNAP=decay_env(NF,[(t,1) for t in snares],1.5,FPS)
rolls=[] if "kick_rolls" in DIS else [r for r in M.get("turnaround_rolls",[]) if r.get("kicks") and gain(r["kicks"][0])>=0.9]   # v1.9.0: no roll strobes in calm/low-gain sections (SUKUNA intro bug)
for r in rolls:
    for i,k in enumerate(r["kicks"]): shk.append((k,22*SC,0 if i%2 else 180,1.4))
for t0 in M.get("snare_roll_beats",[]):
    if gain(t0)>=0.9:
        for q in range(4): shk.append((t0+q*beat/4,12*SC,90*(q%2),0.35))
SX,SY,ROT=shake_track(NF,shk,FPS)
KR={}
for ri,r in enumerate(rolls):
    for i,k in enumerate(r["kicks"]):
        for j in range(4): KR[cut_frame(k,FPS)+j]=(i,j)
RELAND={}
for r in rolls:
    nxt=db+bar*np.ceil((r["kicks"][-1]-db)/bar+1e-3)
    for j in range(16): RELAND[cut_frame(nxt,FPS)+j]=j
NEG={}
for p in PH: NEG[cut_frame(p,FPS)]=True; NEG[cut_frame(p,FPS)+1]=False
ECHO={}
for p in PH:
    for j in range(22): ECHO[cut_frame(p,FPS)+j]=0.95*(1-j/22)
for n0 in RELAND:
    if RELAND[n0]<12: ECHO[n0]=max(ECHO.get(n0,0),0.7*(1-RELAND[n0]/12))
FLARE=np.zeros(NF)
def addfl(t,s,tau):
    for j in range(14):
        n=cut_frame(t,FPS)+j
        if n<NF: FLARE[n]=max(FLARE[n],s*np.exp(-j/tau))
if "flares" not in DIS:
    for p in PH: addfl(p,1.3,7)
    for t,v in att:
        if gain(t)>=1: addfl(t,0.4,3)
    for t in E.get("cues",{}).get("melody_turns",[]): addfl(t,0.5,5)
HTB={cut_frame(p,FPS)+j:0.42*(1-j/9) for p in PH for j in range(9)}
WH={}
for s in S:
    if s.get("whip") is not None and s is not S[0] and s.get("whip_on",False): WH.update(whip_frames(s["n0"],s["whip"],100*SC))
DIVES=[n["t"] for n in M.get("bass_notes",[]) if n["kind"]=="dive" and gain(n["t"])>=0.9]
FALL=np.zeros(NF)
for t in DIVES:
    end=min([r["kicks"][0] for r in rolls if r["kicks"][0]>t]+[t+0.4])
    for n in range(cut_frame(t,FPS),min(cut_frame(end,FPS),NF)): FALL[n]=((n-cut_frame(t,FPS))/max(cut_frame(end,FPS)-cut_frame(t,FPS),1))**1.4
PC=[]
for p in E.get("papercuts",[]):
    img=cv2.resize(cv2.imread(p["img"]),(W,H)); img=grade(img,p.get("grade","teal_orange")); m=cv2.resize(np.load(p["mask"]),(W,H)).astype(np.float32)/255
    q=papercut_assets(img,cv2.GaussianBlur(m,(0,0),1.2)); q.update(n0=cut_frame(p["t0"],FPS),n1=cut_frame(p["t1"],FPS),bgs=[panel((H,W,3),k) for k in p.get("panels",["orange_dots","speed_lines"])]); PC.append(q)
ACC=sorted(set([round(t,3) for t,v in att if v>0.8]+E.get("cues",{}).get("accents",[])+PH))
def acc_index(t,t0): return sum(1 for a in ACC if t0-1e-3<=a<=t)
TR={}
for i,s_ in enumerate(S):
    tr=s_.get("in")
    if tr and i>0:
        L=int(tr.get("frames",8))
        st0=s_["n0"] if (tr.get("type") in ("luma_reveal","light_cross","radial_burst") or "at_cut" in LAB_TR.get(tr.get("type"),(0,0,()))[2]) else s_["n0"]-L//2
        if MV2 and st0<s_["n0"]: s_["pre"]=max(s_.get("pre",0),(s_["n0"]-st0+1)/FPS)   # v2: incoming plays live before the cut (pre-roll, no frozen frame)
        for j in range(L): TR[st0+j]=(i,j/(L-1),tr)
OUT={}
for i,s_ in enumerate(S):
    if s_.get("out"):
        L=int(s_["out"].get("frames",14))
        for j in range(L): OUT[s_["n1"]-L+j]=(j+1)/L
for s_ in S:
    if isinstance(s_.get("bg"),str) and s_["bg"]=="splatter": s_["bgimg"]=splatter_bg((H,W,3),int(s_["t"]*100))
    elif isinstance(s_.get("bg"),list): s_["bgimg"]=np.zeros((H,W,3),np.float32)+np.float32(s_["bg"])
# ---------------- v1.4.0 camera rig (one camera across cuts: drift, keyframed moves, bridges, hits)
RIG=SPD=None
if MV2:
    FAMD=dict(MO.FAM.get(E.get("motion_family","aggressive"),MO.FAM["aggressive"])); FAMD.update(E.get("motion_defaults",{}))
    if any("bridge" not in s_ for s_ in S[1:]):
        MO.plan({"slots":S},(EV['t'],EV['rms'] if 'rms' in EV.files else np.maximum(EV['b808'],EV['sub'])),E.get("motion_family","aggressive"),{"motion":E.get("motion_defaults",{})},FPS,landings=PH)
    RIG=MO.Rig(NF,FPS,W,H)
    for i,s_ in enumerate(S):
        if s_.get("cam"): RIG.move(s_["n0"],s_["n1"],s_["cam"])
        if s_.get("drift",True) and s_.get("src")!="black": RIG.drift(s_["n0"],s_["n1"],FAMD["zoom_drift"],FAMD["drift_px"],seed=i)
        for h_ in s_.get("hits",[]): RIG.hit(cut_frame(h_[0],FPS),h_[1] if len(h_)>1 else FAMD["hit_amp"],h_[2] if len(h_)>2 else FAMD["hit"])
        b_=s_.get("bridge")
        if i>0 and b_ and b_.get("kind","none")!="none":
            RIG.bridge(s_["n0"],b_.get("kind"),tuple(b_.get("dir",(1,0))),b_.get("fo",FAMD["fo"]),b_.get("fi",FAMD["fi"]),b_.get("amp",FAMD["amp"]),
                       b_.get("out",FAMD["out"]),b_.get("in",FAMD["in"]),b_.get("yaw",FAMD["yaw"]))
    SPD=RIG.speed(); BRF=set(n_ for g_ in RIG.cuts for n_ in range(g_["cut_frame"]-g_["fo"],g_["cut_frame"]+g_["fi"]))
    print(f"motion v2: {len(RIG.cuts)} bridges, family {E.get('motion_family','aggressive')}, peak {SPD[0].max():.0f} px/f")
LY=E.get("lyrics",[])
SL=[speed_lines((H,W),40+i) for i in range(3)]; SPL=set()
for p in PH: SPL|=set(range(cut_frame(p,FPS)+2,cut_frame(p,FPS)+6))
rn=np.random.RandomState(21); RX=np.convolve(rn.normal(0,1,NF),np.ones(3)/3,'same'); RY=np.convolve(rn.normal(0,1,NF),np.ones(3)/3,'same')
# ---------------- slot looks (v2)
EDGE={}; GFH={}; EYES_LAST={}; LAB_STATE={}
def slot_mask(k,st_t):
    s=S[k]
    if s.get("mseq") is None: return None
    i=int(round((st_t-s.get("mask_t0",s["t0"]))*60)); m=cv2.resize(s["mseq"][min(max(i,0),len(s["mseq"])-1)],(W,H)).astype(np.float32)/255; return cv2.GaussianBlur(m,(0,0),1.5)
def slot_look(k,n,src,img,st_t):
    s=S[k]; lk=s.get("look",{}); t=n/FPS; m=slot_mask(k,st_t) if (s.get("outline") or s.get("rim") or s.get("bg")) else None
    if s.get("flip_on_accents"): img=colour_flip(src,acc_index(t,s["t"]))
    if "gradient" in lk: img=gradient_map(src,PALETTES[lk["gradient"]])
    if "neon_edges" in lk:
        f,e=neon_edges(img,tuple(lk["neon_edges"]),EDGE.get(k)); EDGE[k]=e; img=np.clip(f,0,255).astype(np.uint8)
    if "impact" in lk: img=impact_frame(src,lk["impact"],n)
    if m is not None and s.get("bgimg") is not None: img=np.clip(s["bgimg"]*(1-m[...,None])+img.astype(np.float32)*m[...,None],0,255).astype(np.uint8)
    if m is not None and s.get("rim"): img=np.clip(rim_light(img,m,tuple(s["rim"])),0,255).astype(np.uint8)
    if m is not None and s.get("outline"):
        o=s["outline"]; cols=o.get("colors",[[40,200,255]]); c=cols[acc_index(t,s["t"])%len(cols)]
        img=np.clip(neon_outline(img,m,tuple(c),o.get("width",6)),0,255).astype(np.uint8)
    # ---- v4 looks
    if s.get("chapter"): img=chapter_look(img,s["chapter"]["name"],s["chapter"].get("amount",0.8))
    if "kaleido" in lk: img=kaleidoscope(img,int(lk["kaleido"]),rot=40*(t-s["t"]))
    if lk.get("silhouette"): img=np.clip(silhouette(img,m),0,255).astype(np.uint8)
    for nm_,v_ in lk.items():                                      # v5 fx_lab looks
        if nm_ in LAB_LOOKS:
            mm_=m if m is not None else (slot_mask(k,st_t) if "mask" in LAB_LOOKS[nm_][1] else None)
            img=apply_look(nm_,img,t-s["t"],mask=mm_,state=LAB_STATE.setdefault(("look",k,nm_),{}),value=v_)
    ts_=t-s["t"]
    EYEM=None
    if s.get("eyes") and ts_>=s["eyes"].get("from",0):
        ey=s["eyes"]; a_=min((ts_-ey.get("from",0))/0.06,1)
        if ey.get("auto"):                                   # find the iris blobs of that colour on each frame
            pts=hue_blobs(src,ey["auto"],ey.get("n",2),int(20*SC*SC),region=ey.get("region"))
            pts=pts or EYES_LAST.get(k,[]); EYES_LAST[k]=pts
        else: pts=[(x*W,y*H) for x,y in ey["pts"]]
        rr=int(ey.get("radius",18)*SC)
        img=np.clip(eye_glow(img,pts,tuple(ey.get("color",(40,40,255))),rr,a_*ey.get("strength",1.0)),0,255).astype(np.uint8)
        EYEM=point_mask(img.shape,pts,rr*1.6)
    if s.get("glow_fade") and ts_>=s["glow_fade"]["from"]:
        gf=s["glow_fade"]; kk=(ts_-gf["from"])/max(gf["to"]-gf["from"],1e-3); hq=GFH.setdefault(k,deque(maxlen=5))
        out_=keep_hue_fade(img,min(kk,1),mask=EYEM,hue=gf.get("hue","red"),color=tuple(s["eyes"].get("color",(40,40,255))) if EYEM is not None else None,history=list(hq) if kk>0.5 else None); hq.append(out_); img=np.clip(out_,0,255).astype(np.uint8)
    return img
def lyrics_layer(f,n):
    t=n/FPS
    for L in LY:
        if L["t_on"]-0.01<=t<=L["t_off"]+0.1:
            hh=int(H*L.get("height",0.28))
            if L.get("quad"): mk=perspective_text((H,W),L["word"],L["quad"],hh,L.get("font"),L.get("outline",0))*(1.0 if t<=L["t_off"] else max(0,1-(t-L["t_off"])/0.1))
            else: mk=kinetic_word((H,W,3),L["word"],t,L["t_on"],L["t_off"],[tuple(x) for x in L.get("syllables",[])] or None,hh,tuple(L.get("pos",(0.5,0.5))),L.get("style","pop"),L.get("outline",0),pick_font(L,t,FPS))
            ca=None
            if L.get("behind",True):
                k=slot_of(n); st_t=S[k]["t0"]+(n-S[k]["n0"])/FPS; mm=slot_mask(k,st_t); ca=mm[...,None] if mm is not None else None
            f=composite_text(f,mk,ca,tuple(L.get("color",(255,255,255))),L.get("mode","normal"),True,L.get("glow",0),int(L.get("rgb",0)*SC))
    return f
# ---------------- frame
hist=deque(maxlen=6); st={'tx':0,'ty':0,'z':1}
def render(n):
    t=n/FPS; k=slot_of(n); s=S[k]; g=gain(t)
    img=None
    for q in PC:
        if q["n0"]<=n<q["n1"]:
            u=(n-q["n0"])/max(q["n1"]-q["n0"],1); sw=int(u*len(q["bgs"])); sw=min(sw,len(q["bgs"])-1); dt=(n-q["n0"]-sw*(q["n1"]-q["n0"])/len(q["bgs"]))/FPS
            sc,ro,dx,dy=papercut_dive_pose(u,dt,sw); img=np.clip(papercut_over(q["bgs"][sw]*(1-0.25*u),q,sc,ro,dx,dy*SC),0,255).astype(np.uint8)
    if img is None:
        src,st_t,u=source(k,n); img=grade(src,s.get("grade","teal_orange"))
        if s.get("panel_wall"):
            pw=s["panel_wall"]; pans=[dict(p_,img=grade(panel_frame(k,j,p_,t),p_.get("grade",s.get("grade","teal_orange")))) for j,p_ in enumerate(pw["panels"])]
            img=np.clip(panel_wall((H,W),pans,t,cam_at(pw["cam"],t),dof=pw.get("dof",0.0)),0,255).astype(np.uint8)
        if s.get("text_window"):
            tw=s["text_window"]; img=np.clip(footage_text(img,tw["word"],t,tw["letters"],int(H*tw.get("height",0.32)),tuple(tw.get("pos",(0.5,0.5))),
                 None,tw.get("stretch",1.0),tw.get("font"),glitch_from=tw.get("glitch_from"),outline_color=tuple(tw["outline"]) if tw.get("outline") else None),0,255).astype(np.uint8)
        if s.get("mseq") is not None:
            i=int(round((st_t-s.get("mask_t0",s["t0"]))*60)); m=cv2.resize(s["mseq"][min(max(i,0),len(s["mseq"])-1)],(W,H)).astype(np.float32)/255; m=cv2.GaussianBlur(m,(0,0),1.5)[...,None]
            img=np.clip(img.astype(np.float32)*m+grade(src,s.get("pop","red_black")).astype(np.float32)*(1-m),0,255).astype(np.uint8)
        img=slot_look(k,n,src,img,st_t)
        for q in PC:
            if q["n1"]<=n<q["n1"]+8: img=np.clip(papercut_flyoff(img,q,(n-q["n1"])/8),0,255).astype(np.uint8)
    else: u=0
    img=audio_grade(img,BASS[n],ATT[n],SNAP[n]*g,g,drain=0.45*FALL[n])
    push=0 if MV2 else (0.04 if s["D"]>=1.5 else 0.015)*u; z=(1+push)*(1+ZS[n]+0.012*BASS[n]*g)*(1-0.02*FALL[n])
    if n in RELAND: j=RELAND[n]; z*=1+0.28*np.exp(-j/4)*np.cos(2*np.pi*4.5*j/60)
    rum=3.5*SC*max(BASS[n]-0.3,0)*g; tx=SX[n]+rum*RX[n]; ty=SY[n]+rum*RY[n]; rot=ROT[n]+FALL[n]
    sp=float(np.clip(((0.5+5*max(BASS[n]-0.35,0)/0.65)*g+90*max(ZS[n],0)+3*SNAP[n]+10*FALL[n]+(14*np.exp(-RELAND[n]/4) if n in RELAND else 0))*SC,0,22*SC))
    img=transform_rgb_split(img,z,rot,tx,ty,sp)
    vx,vy,dz=tx-st['tx'],ty-st['ty'],z-st['z']; st.update(tx=tx,ty=ty,z=z); vm=np.hypot(vx,vy)
    if vm>2.5*SC and n not in WH and not (MV2 and n in BRF): img=directional_blur(img,min(vm*0.45,24*SC),np.degrees(np.arctan2(vy,vx)))
    if abs(dz)>0.004: img=zoom_blur(img,min(abs(dz)*2.5,0.05))
    if n in TR:
        i,kk,tr=TR[n]; ty_=tr.get("type")
        if ty_=="light_burst": img=np.clip(apply_light_burst(img,kk,tr.get("kind","x"),tuple(tr.get("color",(40,180,255)))),0,255).astype(np.uint8)
        elif ty_ in ("split_bands","torn_wipe","spin","card_flip","dissolve","dip","zoom","iris"):
            if MV2 and n<S[i]["n0"]: pa=img; img=grade(source(i,n)[0],S[i].get("grade","teal_orange"))
            else: pa,_,_=source(i-1,n); pa=grade(pa,S[i-1].get("grade","teal_orange"))
            if MV2: kk=float(MO.curve(tr.get("ease","seam_bridge"))(kk))
            if ty_=="split_bands": img=np.clip(split_bands(pa,img,kk,center_accent=tr.get("accent")),0,255).astype(np.uint8)
            elif ty_=="torn_wipe": img=np.clip(torn_wipe(pa,img,kk,tr.get("angle",-30)),0,255).astype(np.uint8)
            elif ty_=="spin": img=spin_transition(pa,img,kk)
            elif ty_=="card_flip": img=np.clip(card_flip(img,kk),0,255).astype(np.uint8)
            elif ty_=="dissolve": img=dissolve(pa,img,kk)
            elif ty_=="dip": img=dip(pa,img,kk,tuple(tr.get("color",(0,0,0))))
            elif ty_=="zoom": img=zoom_transition(pa,img,kk,tr.get("peak",0.35))
            elif ty_=="iris": img=iris_wipe(pa,img,kk,tr.get("shape","circle"),tuple(tr.get("center",(0.5,0.5))))
        elif ty_=="luma_reveal":
            pa=None
            if tr.get("from_prev"): pa,_,_=source(i-1,n); pa=grade(pa,S[i-1].get("grade","teal_orange"))
            img=np.clip(luma_reveal(pa,img,min(kk*1.0,1)),0,255).astype(np.uint8)
        elif ty_=="spin_whip":
            pa,_,_=source(i-1,n); pa=grade(pa,S[i-1].get("grade","teal_orange")); img=np.clip(spin_whip(pa,img,kk,tr.get("deg",110)),0,255).astype(np.uint8)
        elif ty_=="whiteout": w_=1-abs(2*kk-1); img=np.clip(whiteout(img,w_,tuple(tr.get("color",(200,90,255)))),0,255).astype(np.uint8)
        elif ty_=="light_cross": img=np.clip(screen(img,light_cross(img.shape,kk,tuple(tr.get("center",(0.5,0.5))),tuple(tr.get("color",(60,200,255))))),0,255).astype(np.uint8)
        elif ty_=="radial_burst": img=np.clip(screen(img,radial_burst(img.shape,kk,tuple(tr.get("center",(0.5,0.5))),tuple(tr.get("color",(80,200,255))),seed=i)),0,255).astype(np.uint8)
        elif ty_=="glitch" and kk<0.6: img=glitch(img,n)
        elif ty_=="flash": w_=np.sin(np.pi*kk); img=np.clip(img*(1-w_)+255*w_,0,255).astype(np.uint8)
        elif ty_ in LAB_TR:                                        # v5 fx_lab transitions
            fn_,two_,nd_=LAB_TR[ty_]; kw_=lab_params(tr)
            if n<S[i]["n0"]: pa=img; inc_,ist_,_=source(i,n); inc_=grade(inc_,S[i].get("grade","teal_orange"))   # before the cut: hold the incoming first frame
            else: pa,_,_=source(i-1,n); pa=grade(pa,S[i-1].get("grade","teal_orange")); inc_=img; _,ist_,_=source(i,n)
            if "mask_in" in nd_: kw_["mask_in"]=slot_mask(i,ist_)
            if "mask_out" in nd_: kw_["mask_out"]=slot_mask(i-1,S[i-1]["t0"]+(n-S[i-1]["n0"])/FPS)
            if "state" in nd_: kw_["state"]=LAB_STATE.setdefault(("tr",i),{})
            if MV2: FXL._EASE=MO.curve(tr.get("ease","seam_bridge"))
            img=fn_(pa,inc_,kk,**kw_); FXL._EASE=None
    if MV2: img=RIG.apply(img,n,spd=SPD)                        # camera over the whole frame (both clips during a transition)
    if n in NEG: img=negative_frame(img,NEG[n])
    elif n in KR: i,j=KR[n]; img=kick_roll_look(img,i,j,4000+n)
    elif n in WH and not (MV2 and n in BRF): a,Ln=WH[n]; img=directional_blur(img,Ln,a)
    f=img.astype(np.float32)
    if n in ECHO and hist: f=echo(f,list(hist),ECHO[n])
    hist.append(img.astype(np.float32))
    f=glow(np.clip(f,0,255).astype(np.uint8),(0.07+0.38*BASS[n]*g)+3*max(ZS[n],0)+0.15*ATT[n]*g)
    if FLARE[n]>0.02: px,py=brightest_point(f); f=lens_flare(f,px,py,FLARE[n]*(0.7+0.5*MEL[n]))
    if n in HTB: f=halftone_overlay(f,HTB[n],max(8,int(16*SC)))
    if n in SPL: f=255-(255-f)*(1-SL[n%3][...,None]*0.75)
    if LY: f=lyrics_layer(f,n)
    for npth in E.get("neon_paths",[]):
        if npth["t_on"]<=t<=npth["t_off"]:
            kd=min((t-npth["t_on"])/max(npth.get("draw",0.15),1e-3),1); fd=1-max(0,(t-(npth["t_off"]-0.12))/0.12)
            f=screen(f,neon_path((H,W),[(x*W,y*H) for x,y in npth["pts"]],kd,tuple(npth.get("color",(40,40,255))),npth.get("width",4)*SC,
                 (6*SC,22*SC),npth.get("electric",0)*SC,seed=n,fade=fd))
    if E.get("stack"): f=kinetic_stack(f,E["stack"],t)
    for bu in E.get("bursts",[]):
        if bu["t"]<=t<=bu["t"]+bu.get("dur",1.0):
            kk=(t-bu["t"])/bu.get("dur",1.0); fn=light_cross if bu.get("kind","cross")=="cross" else radial_burst
            f=screen(f,fn((H,W),kk,tuple(bu.get("center",(0.5,0.5))),tuple(bu.get("color",(60,200,255)))))
    if n in OUT: f=luma_hide(np.clip(f,0,255),OUT[n])
    TX=E.get("texture",{})
    if TX.get("bloom"): f=bloom(f,TX["bloom"])
    f=vignette(f,(0.30+0.12*BASS[n]*g)*TX.get("vignette",1.0)); f=grain(f,n+77,(5.5+3*min(HAT[n],1))*SC*TX.get("grain",1.0))
    if t>=BRK and E.get("break_bars",True): f=letterbox(f,int(150*SC*min(max((t-BRK-0.15)/1.2,0),1)**1.5))   # v1.9.0: "break_bars":false = no closing bars
    if TX.get("dust",True): f=dust(np.clip(f,0,255).astype(np.uint8),n).astype(np.float32)
    if t>=DUR-1: f=f*max(0,DUR-t)**1.3
    return np.clip(f,0,255).astype(np.uint8)
if __name__=="__main__":
    if A.test:
        for x in A.test.split(","):
            n=int(x); hist.clear()                                        # v1.9.0: no echo ghosts carried between unrelated stills
            for m_ in range(max(0,n-7),n): render(m_)
            cv2.imwrite(f"test_{n}.png",render(n)); print("wrote",f"test_{n}.png")
        sys.exit()
    a,b=(0,NF) if not A.range else tuple(int(float(v)*FPS) for v in A.range.split(","))
    CW,CH=E.get("canvas",[W*(2 if A.preview else 1),H*(2 if A.preview else 1)]); CW,CH=(CW//2,CH//2) if A.preview else (CW,CH)
    def to_canvas(fr):
        if (CW,CH)==(W,H): return fr
        sc_=min(CW/W,CH/H); nw,nh=int(W*sc_),int(H*sc_); c=np.zeros((CH,CW,3),np.uint8); y0=(CH-nh)//2; x0=(CW-nw)//2; c[y0:y0+nh,x0:x0+nw]=cv2.resize(fr,(nw,nh)); return c
    audio=A.audio
    if E.get("sfx"):
        cfg=E["sfx"] if isinstance(E["sfx"],dict) else {}; ev=[(e_[0],e_[1],dict(e_[2]) if len(e_)>2 else {}) for e_ in cfg.get("events",[])]   # [t, kind] or [t, kind, {name|tags|gain_db}]
        if not cfg.get("events"):
            ev+=[(p,"impact",{}) for p in PH]; ev+=[(S[i]["t"],"whoosh",{}) for i in range(1,len(S)) if S[i].get("whip_on") or S[i].get("in")]
            if PH: ev.append((PH[0],"riser",{"dur":min(1.6,PH[0])}))
            ev+=[(r["kicks"][0],"glitch",{}) for r in rolls]
        mix_sfx(A.audio,ev,A.out+".sfx.wav",cfg.get("gain",0.35),bank=cfg.get("bank")); audio=A.out+".sfx.wav"   # "bank": true = scripts/sfx_bank (opt-in)
    NI=E["intro"]["frames"] if E.get("intro") else 0
    intro=subprocess.Popen(["ffmpeg","-loglevel","error","-i",E["intro"]["file"],"-frames:v",str(NI),"-vf",f"scale={W}:{H}","-f","rawvideo","-pix_fmt","bgr24","-"],stdout=subprocess.PIPE) if NI else None
    cmd=["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","bgr24","-s",f"{CW}x{CH}","-r",str(FPS),"-i","-","-ss",str(a/FPS),"-t",str((b-a)/FPS),"-i",audio,"-map","0:v","-map","1:a",
         "-c:v","libx264","-preset","veryfast","-crf","23" if A.preview else "17","-pix_fmt","yuv420p","-c:a","aac","-b:a","256k","-shortest","-movflags","+faststart",A.out]
    p=subprocess.Popen(cmd,stdin=subprocess.PIPE); t0=time.time()
    for n in range(0,b):
        fr=intro.stdout.read(W*H*3) if (intro and n<NI) else None
        if n<a: continue
        p.stdin.write(to_canvas(np.frombuffer(fr,np.uint8).reshape(H,W,3)).tobytes() if fr else to_canvas(render(n)).tobytes())
        if n%60==0: print(f"frame {n}/{b} {time.time()-t0:.0f}s",flush=True)
    p.stdin.close(); p.wait(); print("done",time.time()-t0)
    if MV2: RIG.save(A.out+".motion.npz"); print("QA: python3 -I motion.py check",A.out,"--edl",A.edl,"--out",A.out+"_motion/")
