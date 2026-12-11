import numpy as np, cv2
DEN=[(418,42),(440,40),(560,58),(590,48),(608,42),(618,52),(628,72),(660,62),(720,60),(745,65),(800,59),(880,58),(935,63),(955,72),(948,85),(900,90),(820,95),(760,100),(738,105),(716,140),(716,200),(714,262),(735,295),(746,340),(745,385),(728,400),(700,412),(696,422),(660,418),(640,408),(612,402),(610,375),(615,340),(630,320),(610,305),(560,300),(520,295),(512,270),(522,245),(545,230),(560,210),(548,195),(520,210),(480,232),(455,242),(430,238),(420,245),(400,262),(360,280),(345,295),(330,282),(328,258),(345,238),(400,215),(500,182),(540,172),(548,150),(560,128),(575,112),(580,92),(560,85),(500,80),(430,72),(418,60)]
SAM=[(0,393),(100,432),(140,400),(165,362),(185,338),(205,322),(195,300),(190,265),(205,230),(235,212),(275,212),(288,235),(300,268),(322,285),(332,300),(312,316),(322,345),(345,372),(330,385),(320,440),(338,470),(330,520),(320,540),(0,540)]
B0=[(275,390),(420,418),(600,442),(705,464),(640,490),(560,500),(450,472),(330,445),(275,425)]
B1=[(315,378),(420,394),(600,410),(780,428),(720,450),(600,458),(450,445),(360,428),(315,415)]
HOLE=[(556,176),(580,190),(602,206),(614,232),(620,260),(522,264),(524,242),(546,222),(558,200)]
POLE=[(140,342),(300,222),(310,232),(150,352)]
def polymask(st):  # st = source time
    a=np.clip((st-13.12)/(15.87-13.12),0,1)
    blade=[(int(x0+(x1-x0)*a),int(y0+(y1-y0)*a)) for (x0,y0),(x1,y1) in zip(B0,B1)]
    m=np.zeros((540,960),np.uint8)
    for P in (DEN,SAM,blade,POLE): cv2.fillPoly(m,[np.array(P,np.int32)],255)
    cv2.fillPoly(m,[np.array(HOLE,np.int32)],0)
    return m
def cord(st):
    a=np.clip((st-13.12)/(15.87-13.12),0,1); m=np.zeros((540,960),np.uint8)
    cv2.line(m,(300,229),(555,64),255,3,cv2.LINE_AA); return m
def refine(img960,st):
    pm=polymask(st); k=lambda r:cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(r,r))
    sure=cv2.erode(pm,k(15)); band=cv2.dilate(pm,k(17))
    gc=np.full(pm.shape,cv2.GC_BGD,np.uint8); gc[band>0]=cv2.GC_PR_BGD; gc[pm>0]=cv2.GC_PR_FGD; gc[sure>0]=cv2.GC_FGD
    hm=np.zeros_like(pm); cv2.fillPoly(hm,[np.array(HOLE,np.int32)],255); gc[cv2.erode(hm,k(5))>0]=cv2.GC_BGD
    bg=np.zeros((1,65),np.float64); fg=np.zeros((1,65),np.float64)
    cv2.grabCut(img960,gc,None,bg,fg,3,cv2.GC_INIT_WITH_MASK)
    m=np.where((gc==cv2.GC_FGD)|(gc==cv2.GC_PR_FGD),255,0).astype(np.uint8)
    m=cv2.morphologyEx(m,cv2.MORPH_OPEN,k(3)); m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,k(5))
    n,lab,stats,_=cv2.connectedComponentsWithStats(m)
    keep=np.zeros_like(m)
    for i in range(1,n):
        if stats[i,cv2.CC_STAT_AREA]>400: keep[lab==i]=255
    keep=cv2.erode(keep,k(3))
    return np.maximum(keep,cord(st))
