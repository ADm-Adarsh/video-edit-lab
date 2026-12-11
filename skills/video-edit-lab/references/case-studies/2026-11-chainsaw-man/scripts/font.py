import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
FONT="/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
def glyph_inter(ch,H,stretch=1.35):
    f=ImageFont.truetype(FONT,int(H*1.36)); bb=f.getbbox(ch)
    im=Image.new("L",(bb[2]-bb[0]+8,int(H*1.6)),0); d=ImageDraw.Draw(im); d.text((4-bb[0],-bb[1]+int(H*0.05)),ch,font=f,fill=255)
    a=np.asarray(im); ys=np.where(a.max(1)>0)[0]; a=a[ys.min():ys.max()+1]
    a=cv2.resize(a,(max(1,int(a.shape[1]*stretch*H/a.shape[0])),H),interpolation=cv2.INTER_AREA)
    return a
def word_inter(chars,H,gap_frac=0.16,stretch=1.35):
    gl=[glyph_inter(c,H,stretch) for c in chars]; gap=int(H*gap_frac)
    pos=[];x=0
    for g in gl: pos.append(x); x+=g.shape[1]+gap
    canvas=np.zeros((H,x-gap),np.uint8)
    for p,g in zip(pos,gl): canvas[:,p:p+g.shape[1]]=np.maximum(canvas[:,p:p+g.shape[1]],g)
    return canvas,[(p,p+g.shape[1]) for p,g in zip(pos,gl)]
if __name__=="__main__":
    rows=[]
    for st in (1.25,1.45):
        m,_=word_inter("ADMELIODAS",130,0.14,st); pad=20
        mm=np.pad(m,pad); o=cv2.dilate((mm>128).astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(11,11)))-(mm>128)
        img=np.zeros(mm.shape+(3,),np.uint8); img[:]=(18,18,18); img[mm>128]=(70,70,72); img[o>0]=(0,120,255)
        rows.append(cv2.resize(img,(1800,int(img.shape[0]*1800/img.shape[1]))))
    cv2.imwrite("v6/font_test.png",np.vstack(rows)); print([r.shape for r in rows])
