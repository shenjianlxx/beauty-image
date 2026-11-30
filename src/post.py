# film finish: grade, halation, directional smear, grain
import sys, numpy as np, json
from PIL import Image, ImageFilter
def load(p): return np.asarray(Image.open(p).convert('RGB')).astype(np.float32)/255
def blur(a, r):
    chans=[np.asarray(Image.fromarray(a[...,i],mode='F').filter(ImageFilter.GaussianBlur(r))) if False else None for i in range(0)]
    # separable FFT-free gaussian through repeated box blurs on float data
    k=max(1,int(r*.95)); out=a
    for _ in range(3):
        for ax in (0,1):
            pad=[(0,0)]*3; pad[ax]=(k+1,k); q=np.pad(out,pad,mode='edge'); c=np.cumsum(q,axis=ax,dtype=np.float64)
            n=out.shape[ax]
            hi=np.take(c,np.arange(2*k+1,2*k+1+n),axis=ax); lo=np.take(c,np.arange(0,n),axis=ax)
            out=((hi-lo)/(2*k+1)).astype(np.float32)
    return out
def levels(x, lo, hi, g=1.0): return np.clip((x-lo)/(hi-lo),0,1)**g
def sat(x, s):
    l=(x*[.2126,.7152,.0722]).sum(-1,keepdims=True); return l+(x-l)*s
def finish(src, dst, lo=.0, hi=1.0, gamma=1.0, s=1.2, scurve=.0, tint_sh=(0,0,0), tint_hi=(0,0,0), halo=.2, halo_th=.7, halo_col=(1,.82,.78), grain=.022, soft=0.0, smear=None, washes=(), seed=1, vign=0):
    x=load(src); H,W,_=x.shape; sc=W/1200 if H>W else W/1416
    x=levels(x,lo,hi,gamma)
    if scurve: x=x*(1-scurve)+(x*x*(3-2*x))*scurve
    x=sat(x,s)
    L=x.mean(-1,keepdims=True)
    x=x+np.array(tint_sh)*(1-L)**2+np.array(tint_hi)*L**2
    yy,xx=np.mgrid[0:H,0:W].astype(np.float32); u=xx/W; v=yy/H
    for (cx,cy,rx,ry,col,amt,mode) in washes:
        m=np.exp(-(((u-cx)/rx)**2+((v-cy)/ry)**2))[...,None]*amt; c=np.array(col,dtype=np.float32)
        x = x*(1-m)+c*m if mode=='mix' else (1-(1-np.clip(x,0,1))*(1-c*m) if mode=='screen' else x*(1-m+c*m))
    if smear:   # long-exposure ghost: directional trail from a masked strip
        cx,wd,length,amt=smear; n=40; acc=np.zeros_like(x); wt=0
        for k in range(n):
            sh=int(length*W*k/n); w=1-k/n; acc+=np.roll(x,-sh,axis=1)*w; wt+=w
        acc/=wt; m=(np.exp(-((u-cx)/wd)**4)*amt)[...,None]; x=x*(1-m)+acc*m
    if soft: x=x*(1-soft)+blur(x,9*sc)*soft
    if halo:
        hl=np.clip(x-halo_th,0,1)/(1-halo_th); b=blur(hl,16*sc)*.6+blur(hl,60*sc)*.6
        x=1-(1-np.clip(x,0,1))*(1-np.clip(b*halo*np.array(halo_col),0,1))
    if vign:
        d=((u-.5)**2+(v-.5)**2)[...,None]; x=x*(1-vign*d)
    rng=np.random.default_rng(seed)
    g=rng.normal(size=(H,W,1)).astype(np.float32)*.75+rng.normal(size=(H,W,3)).astype(np.float32)*.28
    g=g*.55+blur(g,1)*1.5
    L=np.clip(x.mean(-1,keepdims=True),0,1)
    x=x+g*grain*(.45+1.1*np.sqrt(np.clip(L*(1-L),0,1)))
    Image.fromarray((np.clip(x,0,1)*255+.5).astype(np.uint8)).save(dst,quality=93,subsampling=0)
