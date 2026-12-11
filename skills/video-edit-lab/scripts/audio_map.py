#!/usr/bin/env python3
"""Music map for an edit: tempo, beat grid, downbeat, sections, 808 notes/slides/dives,
kick rolls, hat rolls, melody onsets, per-frame band envelopes + a graph.
Usage: python3 audio_map.py track.mp3 --start 61 --dur 27 --fps 60 --out map/
numpy/scipy/matplotlib only (no librosa). Times in output are relative to --start."""
import argparse, json, os, subprocess, numpy as np, scipy.signal as sg
ap=argparse.ArgumentParser(); ap.add_argument("audio"); ap.add_argument("--start",type=float,default=0); ap.add_argument("--dur",type=float,default=None)
ap.add_argument("--fps",type=int,default=60); ap.add_argument("--out",default="map"); a=ap.parse_args(); os.makedirs(a.out,exist_ok=True)
SR=48000
cmd=["ffmpeg","-loglevel","error","-ss",str(a.start)]+(["-t",str(a.dur)] if a.dur else [])+["-i",a.audio,"-ac","1","-ar",str(SR),"-f","f32le","-"]
y=np.frombuffer(subprocess.run(cmd,stdout=subprocess.PIPE).stdout,np.float32).copy(); y/=np.abs(y).max()+1e-9; D=len(y)/SR
OFF=-0.021                                   # STFT-centred onsets come out ~21 ms late
# ---- 1 ms band envelopes (for precise timing)
def env1ms(lo,hi,sm=0.004):
    b,c=sg.butter(4,hi,'low',fs=SR) if lo==0 else sg.butter(4,[lo,hi],'band',fs=SR)
    e=np.abs(sg.filtfilt(b,c,y)); n=int(sm*SR); return np.convolve(e,np.ones(n)/n,'same')[::SR//1000]
K,S,Hh=env1ms(0,110),env1ms(1500,5000),env1ms(8000,15000)
def att(e,pct,gap):
    le=np.log(e+1e-4); d=np.convolve(np.maximum(0,np.diff(le,prepend=le[0])),np.ones(3)/3,'same')
    p,_=sg.find_peaks(d,height=np.percentile(d,pct),distance=gap); return p/1000.0,d
kt,_=att(K,97,60); st,_=att(S,95,60); ht,hd=att(Hh,94,25)
# ---- tempo: autocorrelation of the combined onset envelope (100 Hz), broad prior, octave check, fine phase fit
_,dk=att(K,97,60); _,ds=att(S,95,60)
oe=(dk/(dk.std()+1e-9)+ds/(ds.std()+1e-9)+hd/(hd.std()+1e-9)); oe=oe[:len(oe)//10*10].reshape(-1,10).sum(1); oe-=oe.mean()
ac=np.correlate(oe,oe,'full')[len(oe)-1:]; lags=np.arange(1,len(ac)); bp=6000/lags
ok=(bp>=60)&(bp<=200); prior=np.exp(-0.5*(np.log2(bp/125)/1.1)**2)
cand=sorted(zip(ac[1:][ok]*prior[ok],bp[ok]),reverse=True)
bpm=float(cand[0][1])
for mult in (2,0.5,1.5,2/3):            # metric-level check: keep the level whose autocorr peak is strong
    alt=bpm*mult
    if 60<=alt<=200:
        la=int(round(6000/alt)); 
        if 1<=la<len(ac) and ac[la]>0.85*ac[int(round(6000/bpm))] and abs(alt-125)<abs(bpm-125): bpm=alt
# fine tempo: sharpest fold of the hat+snare attack curve onto one beat (steady hats = best clock)
dsum=np.zeros(len(hd)); dsum[:len(hd)]+=hd/(hd.std()+1e-9)
dsum[:len(ds)]+=ds[:len(dsum)]/(ds.std()+1e-9)
best=(0,bpm)
for b_ in np.arange(bpm*0.98,bpm*1.02,0.02):
    L=int(round(60/b_*1000)); n_=len(dsum)//L
    if n_<4: continue
    idx=(np.arange(n_*L)%L) if False else None
    fd=np.zeros(L); pos=(np.arange(len(dsum))*1.0)%(60/b_*1000)
    fd=np.bincount(pos.astype(int)%L,weights=dsum,minlength=L)[:L]
    fd=np.convolve(fd,np.ones(5)/5,'same'); sc=fd.max()/(fd.mean()+1e-9)
    if sc>best[0]: best=(sc,b_)
bpm=best[1]
beat=60/bpm
# ---- beat phase: fold hat+snare attack derivative onto one beat
L=int(beat*1000); pos=(np.arange(len(dsum))%(beat*1000)).astype(int)%L
fold=np.convolve(np.bincount(pos,weights=dsum,minlength=L)[:L],np.ones(3)/3,'same')
phase=np.argmax(fold)/1000.0
# ---- downbeat + feel from the SNARE position (the low band is shared by kick and 808 and doesn't mark beat 1)
def env_band(lo,hi):
    b_,c_=sg.butter(4,[lo,hi],'band',fs=SR); e=np.abs(sg.filtfilt(b_,c_,y)); e=np.convolve(e,np.ones(192)/192,'same')[::SR//1000]
    le=np.log(e+1e-4); return np.convolve(np.maximum(0,np.diff(le,prepend=le[0])),np.ones(5)/5,'same')
def at_beats(d):
    v=np.zeros(4); c=np.zeros(4)
    for k in range(int((D-phase)/beat)+1):
        i=int((phase+k*beat)*1000)
        if 15<=i<len(d)-25: v[k%4]+=d[i-15:i+25].max(); c[k%4]+=1
    v=v/np.maximum(c,1); return v/(v.max()+1e-9)
sn=at_beats(env_band(1500,5000)); body=at_beats(env_band(150,400))
p=int(np.argmax(sn)); others=np.delete(sn,p); dom=float(sn[p]/(others.mean()+1e-9))
opp=sn[(p+2)%4]
if dom>=1.4 and opp<0.75:            # one snare per bar -> half-time, snare on beat 3
    db_off=(p-2)%4; feel="half-time (kick on 1, snare on 3; felt pulse = BPM/2)"
elif opp>=0.75:                     # snares on two opposite beats -> backbeat on 2 & 4; beat 1 = the stronger body hit between them
    c1,c2=(p+1)%4,(p+3)%4; db_off=c1 if body[c1]>=body[c2] else c2; feel="backbeat (snare on 2 & 4)"
else:
    db_off=int(np.argmax(body)); feel="unclear (no dominant snare): check the 16th grid"
bar=4*beat; downbeat=(phase+db_off*beat)%bar
grid_conf=round(float(fold.max()/(fold.mean()+1e-9)),2); db_conf=round(dom,2)
# ---- per-frame bands (video clock)
hop=SR//a.fps; f,t,Z=sg.stft(y,SR,nperseg=2048,noverlap=2048-hop,boundary=None); M=np.abs(Z); t=t+OFF
def band(lo,hi): x=M[(f>=lo)&(f<hi)].sum(0); return x/(np.percentile(x,99)+1e-9)
B=dict(sub=band(30,60),b808=band(60,130),lowmid=band(130,400),melody=band(400,2200),snare=band(1500,5000),hats=band(7000,15000))
rms=np.sqrt((M**2).sum(0)); B['rms']=rms/(np.percentile(rms,99)+1e-9)
T=np.arange(int(D*a.fps))/a.fps; env={k:np.interp(T,t,v) for k,v in B.items()}
np.savez(os.path.join(a.out,"envelopes.npz"),t=T,**env)
# ---- 808 notes: pitch, slides, dives
N=16384; f2,t2,Z2=sg.stft(y,SR,nperseg=N,noverlap=N-hop); M2=np.abs(Z2); m=(f2>=28)&(f2<=140); fm=f2[m]; Mm=M2[m]
pk=np.argmax(Mm,0); amp=Mm.max(0)/(np.percentile(Mm.max(0),99)+1e-9); pitch=fm[pk].astype(float)
midi=69+12*np.log2(np.maximum(pitch,1)/440); o=np.maximum(0,np.diff(np.log(amp+1e-3),prepend=0)); on,_=sg.find_peaks(o,height=0.12,distance=6)
notes=[]; names=['A','A#','B','C','C#','D','D#','E','F','F#','G','G#']
on=list(on)+[len(t2)-1]
for s0,s1 in zip(on[:-1],on[1:]):
    s=s0+2; e=min(s1-2,s0+40)
    if e-s<3 or amp[s]<0.2: continue
    p0=float(np.median(midi[s:s+3])); p1=float(np.median(midi[e-2:e+1]))
    # refine attack on the 1 ms <140 Hz envelope
    c=t2[s0]-0.17; w=K[max(0,int((c-0.25)*1000)):int((c+0.25)*1000)]
    if len(w)>20: dd=np.convolve(np.diff(np.log(w+1e-4)),np.ones(15)/15,'same'); c=max(0,c-0.25)+np.argmax(dd)/1000
    notes.append(dict(t=round(float(c),3),note=names[int(round(p0))%12],slide=round(p1-p0,1),kind="dive" if p1-p0<=-4.5 else "slide_up" if p1-p0>1.5 else "slide_down" if p1-p0<-1.5 else "note"))
notes=[n for k_,n in enumerate(notes) if k_==0 or n['t']-notes[k_-1]['t']>0.03 or abs(n['slide'])>abs(notes[k_-1]['slide'])]
# ---- kick rolls (>=4 kicks 50-130 ms apart), hat rolls (>=6 hat onsets in a beat)
rolls=[]; i=0
while i<len(kt):
    j=i
    while j+1<len(kt) and 0.04<kt[j+1]-kt[j]<0.145: j+=1
    ch=list(kt[i:j+1]); best=None
    for p0 in range(len(ch)):                      # densest sub-window of <= 1.1 beat inside the chain
        p1=p0
        while p1+1<len(ch) and ch[p1+1]-ch[p0]<=beat*1.1: p1+=1
        if best is None or p1-p0>best[1]-best[0]: best=(p0,p1)
    if best and best[1]-best[0]+1>=4:
        sub=ch[best[0]:best[1]+1]; bp=((sub[0]-downbeat)/bar)%1
        rolls.append(dict(start=round(float(sub[0]),3),kicks=[round(float(x),3) for x in sub],turnaround=bool(0.68<=bp<=0.97)))
    i=j+1
hatroll=[]
for k in range(int((D-phase)/beat)+1):
    b0=phase+k*beat; c=int(((ht>=b0-0.02)&(ht<b0+beat-0.02)).sum())
    if c>=6: hatroll.append([round(b0,3),c])
# snare rolls: >=3 snare attacks per beat over >=2 consecutive beats
sr_=[]; 
for k in range(int((D-phase)/beat)+1):
    b0=phase+k*beat; c=int(((st>=b0-0.02)&(st<b0+beat-0.02)).sum())
    if c>=3: sr_.append(round(b0,3))
# ---- sections: per-bar features + novelty; drop = biggest jump in hats+snare+bass
nb=int((D-downbeat)/bar); feats=[]
for q in range(nb):
    m_=(T>=downbeat+q*bar)&(T<downbeat+(q+1)*bar); feats.append([float(env[k][m_].mean()) for k in ('rms','sub','b808','melody','snare','hats')])
F=np.array(feats) if feats else np.zeros((0,6))
# drop = first bar where the full kit arrives: hats at least 2x the average of the bars before it
drop=None
for q in range(1,len(F)):
    prev=F[:q,5].mean()
    if F[q,5]>2.0*prev+0.05 and F[q,5]>0.6*F[:,5].max(): drop=round(downbeat+q*bar,3); break
# melody note onsets (400-2200 Hz)
mo=np.maximum(0,np.diff(np.log(B['melody']+1e-3),prepend=0)); mp,_=sg.find_peaks(mo,height=np.percentile(mo,90),distance=6)
out=dict(duration=round(D,3),bpm=round(bpm,2),grid_confidence=grid_conf,snare_dominance=db_conf,confidence_note="grid_confidence < 3 or snare_dominance < 1.4 = uncertain: check the 16th grid and ask the user to tap/confirm",beat=round(beat,4),bar=round(bar,4),beat_phase=round(phase,3),downbeat=round(downbeat,3),feel=feel,
 candidate_drop=drop,drop_note="CONFIRM BY EAR with the user: the felt drop is where the full kit enters, often one bar after the first bass swell",
 beats=[round(phase+k*beat,3) for k in range(int((D-phase)/beat)+1)],downbeats=[round(downbeat+q*bar,3) for q in range(nb+1)],
 bar_features=dict(cols=['rms','sub','b808','melody','snare','hats'],rows=[[round(x,2) for x in r] for r in F.tolist()]),
 kicks=[round(float(x),3) for x in kt],snares=[round(float(x),3) for x in st],turnaround_rolls=[r for r in rolls if r['turnaround']],kick_rolls=rolls,hat_rolls=hatroll,snare_roll_beats=sr_,
 bass_notes=notes,melody_onsets=[round(float(t[i]),3) for i in mp])
json.dump(out,open(os.path.join(a.out,"music_map.json"),"w"),indent=1)
# ---- graph
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
fig,ax=plt.subplots(4,1,figsize=(24,11),sharex=True)
ax[0].plot(np.arange(len(y))[::40]/SR,y[::40],lw=.3,color='k'); ax[0].set_ylabel('wave')
for k,c in (('sub','purple'),('b808','b'),('rms','k')): ax[1].plot(T,env[k],lw=.8,label=k,color=c)
ax[1].legend(loc='upper left')
for k,c in (('snare','r'),('hats','g'),('melody','orange')): ax[2].plot(T,env[k],lw=.6,label=k,color=c)
ax[2].legend(loc='upper left')
for n_ in notes: ax[3].text(n_['t'],0.5,n_['note']+('↘' if n_['kind']=='dive' else '↗' if n_['kind']=='slide_up' else ''),fontsize=8,rotation=90)
for r in rolls: ax[3].axvspan(r['kicks'][0],r['kicks'][-1],color='r' if r['turnaround'] else 'gray',alpha=.3)
for h in hatroll: ax[3].axvspan(h[0],h[0]+beat,color='g',alpha=.15)
ax[3].set_ylabel('808 notes / rolls'); ax[3].set_ylim(0,1)
for x in ax:
    for d_ in out['downbeats']: x.axvline(d_,color='r',lw=.6,alpha=.5)
    if drop: x.axvline(drop,color='c',lw=2)
plt.tight_layout(); plt.savefig(os.path.join(a.out,"music_graph.png"),dpi=55)
print(json.dumps({k:out[k] for k in ('duration','bpm','grid_confidence','beat_phase','downbeat','snare_dominance','feel','candidate_drop')}),"| kick rolls",len(rolls),"| 808 dives",sum(n['kind']=='dive' for n in notes))
