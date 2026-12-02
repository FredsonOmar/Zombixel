"""117 fill sparse plaster gaps with medium angular grains; no photo pixels."""
from pathlib import Path
import io,runpy
import numpy as np
from PIL import Image


def fields():
    base=runpy.run_path(str(Path(__file__).with_name('surface_environment110.py')))['heightfield']();size=base.shape[0];fill=np.zeros_like(base);rng=np.random.default_rng(117031)
    for i in range(18000):
        cx,cy=rng.uniform(0,size,2);rx,ry=rng.uniform(5.0,12.0,2);angle=rng.uniform(0,np.pi);amplitude=rng.uniform(.0009,.0026);extent=int(np.ceil(max(rx,ry)*1.5));xi=np.arange(int(cx)-extent,int(cx)+extent+1);yi=np.arange(int(cy)-extent,int(cy)+extent+1);x=xi[None,:]-cx;y=yi[:,None]-cy;c,s=np.cos(angle),np.sin(angle);u=(x*c+y*s)/rx;v=(-x*s+y*c)/ry;a,b,c,d=rng.uniform(.45,1.05,4);distance=np.maximum.reduce((np.abs(u),np.abs(v),np.abs(a*u+b*v),np.abs(c*u-d*v)));phase=rng.uniform(0,2*np.pi,2);distance+=.07*np.sin(u*4.3+phase[0])*np.sin(v*4.7+phase[1]);shard=np.maximum(1-distance,0)**.90*amplitude;where=np.ix_(yi%size,xi%size);fill[where]=np.maximum(fill[where],shard)
    return base,np.maximum(base,fill)


def normal_grain():
    base,height=fields();size=height.shape[0];du=(np.roll(height,-1,axis=1)-np.roll(height,1,axis=1))/(4/size);dv=(np.roll(height,-1,axis=0)-np.roll(height,1,axis=0))/(4/size);n=np.stack((-du,-dv,np.ones_like(du)),axis=2);n/=np.linalg.norm(n,axis=2)[:,:,None];return Image.fromarray(np.rint((n*.5+.5)*255).clip(0,255).astype(np.uint8),'RGB')


def png(im):
    b=io.BytesIO();im.save(b,format='PNG');return b.getvalue()
