"""Find the eight-square grid inside a roughly selected board, excluding frames."""
import numpy as np
from PIL import Image

def _axis(profile):
    n=len(profile)+1
    margin=int(n*.13)
    best=None
    # Search integer pixel boundaries. Score all seven internal grid lines.
    for a in range(margin+1):
        for b in range(n-margin,n+1):
            if b-a<n*.75: continue
            lines=np.rint(a+np.arange(1,8)*(b-a)/8).astype(int)-1
            values=profile[lines]
            score=float(np.mean(values)+.5*np.median(values))
            if best is None or score>best[0]: best=(score,a,b,values)
    score,a,b,values=best
    if np.median(values)<12 or np.count_nonzero(values>8)<5:
        return 0,n,False
    return a,b,True

def fit_grid(im):
    # Work at native size for small captures; cap compute for larger ones.
    w,h=im.size
    scale=min(1,420/max(w,h)); sw,sh=round(w*scale),round(h*scale)
    arr=np.asarray(im.convert('RGB').resize((sw,sh),Image.Resampling.BILINEAR),dtype=float)
    dx=np.linalg.norm(np.diff(arr,axis=1),axis=2)
    dy=np.linalg.norm(np.diff(arr,axis=0),axis=2)
    # The median suppresses pieces, coordinates and isolated decoration.
    px=np.median(dx[sh//4:3*sh//4],axis=0)
    py=np.median(dy[:,sw//8:7*sw//8],axis=1)
    # Slight tolerance for antialiasing and fractional scaling.
    def smooth(p): return np.maximum.reduce([p,np.r_[0,p[:-1]]*.75,np.r_[p[1:],0]*.75])
    x1,x2,okx=_axis(smooth(px)); y1,y2,oky=_axis(smooth(py))
    if not(okx and oky): return (0,0,w,h)
    box=(round(x1*w/sw),round(y1*h/sh),round(x2*w/sw),round(y2*h/sh))
    if abs((box[2]-box[0])-(box[3]-box[1]))>max(w,h)*.035:return (0,0,w,h)
    return box
