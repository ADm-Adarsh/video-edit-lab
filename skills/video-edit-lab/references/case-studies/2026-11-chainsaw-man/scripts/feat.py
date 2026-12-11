import numpy as np, subprocess, sys, cv2
name,fps=sys.argv[1],int(sys.argv[2]); w,h=320,180
p=subprocess.Popen(["ffmpeg","-loglevel","error","-i",name+".mp4","-vf",f"scale={w}:{h}","-f","rawvideo","-pix_fmt","bgr24","-"],stdout=subprocess.PIPE)
prev=None; ph=None; pe=None; F=[]
while True:
    b=p.stdout.read(w*h*3)
    if len(b)<w*h*3: break
    f=np.frombuffer(b,np.uint8).reshape(h,w,3)
    hsv=cv2.cvtColor(f,cv2.COLOR_BGR2HSV); hist=cv2.calcHist([hsv],[0,1,2],None,[16,8,8],[0,180,0,256,0,256]).ravel(); hist/=hist.sum()+1e-9
    g=cv2.cvtColor(f,cv2.COLOR_BGR2GRAY); e=cv2.Canny(g,80,160)>0
    luma=g.mean()
    if prev is None: F.append((0,0,0,luma))
    else:
        d=np.abs(g.astype(np.int16)-prev.astype(np.int16)).mean()
        hd=0.5*np.abs(hist-ph).sum()
        # edge change ratio
        de=cv2.dilate(e.astype(np.uint8),np.ones((5,5),np.uint8))>0; dp=cv2.dilate(pe.astype(np.uint8),np.ones((5,5),np.uint8))>0
        ein=(e&~dp).sum()/max(e.sum(),1); eout=(pe&~de).sum()/max(pe.sum(),1)
        F.append((d,hd,max(ein,eout),luma))
    prev,ph,pe=g,hist,e
np.save(f"seg/{name}_feat.npy",np.array(F,np.float32)); print(name,len(F))
