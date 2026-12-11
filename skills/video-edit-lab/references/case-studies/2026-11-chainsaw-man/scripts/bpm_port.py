"""numpy/scipy port of mokouliszt/bpm-analyzer-skill analyze_bpm.py (librosa unavailable).
Re-implements: librosa onset_strength (log-mel spectral flux), beat_track (Ellis DP + tempo prior),
tempogram, and the skill's two-stage start_bpm sweep / recall scoring / doubling correction."""
import numpy as np, scipy.io.wavfile as wf, scipy.signal as sg, json, sys
SR=22050
def mel_fb(sr,n_fft,n_mels=128,fmin=0,fmax=None):
    fmax=fmax or sr/2
    hz2m=lambda f:2595*np.log10(1+f/700); m2hz=lambda m:700*(10**(m/2595)-1)
    mp=m2hz(np.linspace(hz2m(fmin),hz2m(fmax),n_mels+2)); fr=np.linspace(0,sr/2,n_fft//2+1)
    fb=np.zeros((n_mels,len(fr)))
    for i in range(n_mels):
        l,c,r=mp[i],mp[i+1],mp[i+2]
        fb[i]=np.maximum(0,np.minimum((fr-l)/(c-l),(r-fr)/(r-c)))
    fb*=(2.0/(mp[2:]-mp[:-2]))[:,None]; return fb
def onset_strength(y,hop,n_fft=2048):
    yp=np.pad(y,n_fft//2,mode='constant')
    nfr=1+(len(yp)-n_fft)//hop; idx=np.arange(n_fft)[None,:]+hop*np.arange(nfr)[:,None]
    S=np.abs(np.fft.rfft(yp[idx]*np.hanning(n_fft+1)[:-1],axis=1))**2
    M=mel_fb(SR,n_fft)@S.T; D=10*np.log10(np.maximum(M,1e-10)); D=np.maximum(D,D.max()-80)
    oe=np.maximum(0,D[:,1:]-D[:,:-1]).mean(0); oe=np.concatenate([[0],oe])
    # librosa centers: pad lag compensation -> shift by 1 frame like librosa (center=True, lag=1)
    return oe
def tempo_prior_est(oe,hop,start_bpm,std=1.0,ac_size=8.0,max_t=320):
    fr=SR/hop; n=int(ac_size*fr); x=oe-oe.mean()
    ac=np.correlate(x,x,'full')[len(x)-1:][:n]   # global autocorrelation
    lags=np.arange(1,n); bpms=60*fr/lags
    prior=np.exp(-0.5*((np.log2(bpms)-np.log2(start_bpm))/std)**2); prior[bpms>max_t]=0
    return float(bpms[np.argmax(ac[1:]*prior)])
def beat_track(oe,hop,start_bpm,tightness=100):
    fr=SR/hop; bpm=tempo_prior_est(oe,hop,start_bpm); p=60*fr/bpm
    o=oe/ (oe.std(ddof=1)+1e-9)
    w=np.exp(-0.5*(np.arange(-p,p+1)*32/p)**2); loc=np.convolve(o,w,'same')
    C=np.zeros(len(o)); bp=np.full(len(o),-1); lo,hi=int(round(p/2)),int(round(2*p))
    for t in range(len(o)):
        a,b=t-hi,t-lo
        if b<0: C[t]=loc[t]; continue
        a=max(a,0); taus=np.arange(a,b+1); pen=-tightness*(np.log((t-taus)/p))**2
        sc=C[taus]+pen; j=np.argmax(sc); C[t]=loc[t]+sc[j]; bp[t]=taus[j]
    # last beat: local max of C above half median of local-max scores
    pk=sg.argrelmax(C)[0]; thr=0.5*np.median(C[pk]) if len(pk) else 0
    t=int(pk[C[pk]>=thr][-1]) if len(pk) else len(C)-1
    beats=[t]
    while bp[beats[-1]]>=0: beats.append(int(bp[beats[-1]]))
    beats=np.array(beats[::-1])
    # trim weak leading/trailing beats like librosa
    s=loc[beats]; th=0.5*np.sqrt((s**2).mean()); 
    keep=np.where(s>th)[0]; beats=beats[keep[0]:keep[-1]+1] if len(keep) else beats
    return bpm,beats
def analyze(y,start=0.0):
    def best(hop,starts):
        oe=onset_strength(y,hop); strong=oe>np.percentile(oe,70); bestc=(0,None,None,None); cands=[]
        for sb in starts:
            bpm,beats=beat_track(oe,hop,sb)
            if len(beats)<4: continue
            m=np.zeros_like(strong)
            for b in beats:
                for o in (-1,0,1):
                    if 0<=b+o<len(m): m[b+o]=True
            r=float((strong&m).sum()/max(strong.sum(),1)); cands.append((r,bpm,beats,sb))
            if r>bestc[0]: bestc=(r,bpm,beats,sb)
        return bestc,cands,oe
    (lr,lb,lbeats,ls),cands,oec=best(512,(60,80,100,120,140,160,180,200))
    if lb>160:
        bm=lambda bb:np.mean([oec[max(0,b-1):b+2].max() for b in bb])
        wm=bm(lbeats)
        for r,b,bb,sb in cands:
            ratio=lb/b
            if 1.7<ratio<2.3 and 70<=b<=180 and r>lr*.6 and bm(bb)>wm*1.02: lr,lb,lbeats,ls=r,b,bb,sb; break
    oef=onset_strength(y,128); fr=SR/128
    # tempogram (local autocorr, 8.9 s windows, mean over time)
    win=384; x=np.pad(oef,win//2); T=[]
    for i in range(0,len(oef),16):
        s=x[i:i+win]*np.hanning(win); ac=np.correlate(s,s,'full')[win-1:]; T.append(ac/(ac[0]+1e-9))
    tg=np.mean(T,0); lags=np.arange(1,win); tb=60*fr/lags; tgv=tg[1:]
    m=(tb>=lb*.85)&(tb<=lb*1.15)
    fine=float(tb[m][np.argmax(tgv[m])])
    _,fb=beat_track(oef,128,fine)
    d=min(abs(fine-lb),abs(fine-2*lb),abs(2*fine-lb))
    conf='high' if d<2 else 'medium' if d<5 else 'low' if d<10 else 'uncertain'
    amb=None
    for r,b,_,_ in sorted(cands,key=lambda c:-c[0])[1:]:
        if r>lr*.85 and (1.4<lb/b<1.6 or .625<lb/b<.71): amb=round(b,1); break
    bt=(fb*128/SR+start)
    return dict(bpm=round(fine,1),bpm_metric_level=round(lb,1),confidence=conf,
        stage1_candidates=sorted({(round(c[1],1),round(c[0],3)) for c in cands},key=lambda z:-z[1])[:6],
        metric_ambiguity_bpm=amb,alternatives=sorted({round(fine/2,1),round(fine,1),round(fine*2,1),round(fine*2/3,1),round(fine*1.5,1)}),
        beat_count=len(fb),beat_times=[round(float(t),3) for t in bt])
if __name__=="__main__":
    sr,y=wf.read(sys.argv[1]); y=y.astype(np.float32); y/=np.abs(y).max()+1e-9
    st=float(sys.argv[2]) if len(sys.argv)>2 else 0; du=float(sys.argv[3]) if len(sys.argv)>3 else None
    seg=y[int(st*SR):int((st+du)*SR) if du else None]
    r=analyze(seg,st); out=dict(r); out['beat_times']=r['beat_times'][:12]; print(json.dumps(out))
    json.dump(r,open(sys.argv[4] if len(sys.argv)>4 else "bpm_out.json","w"))
