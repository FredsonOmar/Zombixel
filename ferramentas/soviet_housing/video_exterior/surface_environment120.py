"""120 angular three-plane crests; same118 grain placement and detail."""
from pathlib import Path
import io,runpy
import numpy as np
from PIL import Image


def heightfield():
    size=2048;rng=np.random.default_rng(118031);height=np.zeros((size,size),np.float32)
    for i in range(23000):
        coarse=i>=14000;cx,cy=rng.uniform(0,size,2);rx,ry=rng.uniform(10,25,2) if coarse else rng.uniform(3,7,2);angle=rng.uniform(0,np.pi);amplitude=rng.uniform(.0022,.0052) if coarse else rng.uniform(.0004,.0012);extent=int(np.ceil(max(rx,ry)*1.5));xi=np.arange(int(cx)-extent,int(cx)+extent+1);yi=np.arange(int(cy)-extent,int(cy)+extent+1);x=xi[None,:]-cx;y=yi[:,None]-cy;c,s=np.cos(angle),np.sin(angle);u=(x*c+y*s)/rx;v=(-x*s+y*c)/ry;a,b,c,d=rng.uniform(.45,1.1,4);distance=np.maximum.reduce((np.abs(u),np.abs(v),np.abs(a*u+b*v),np.abs(c*u-d*v)));phase=rng.uniform(0,2*np.pi,3);distance+=.11*np.sin(u*3.7+phase[0])*np.sin(v*4.1+phase[1])+.04*np.sin((u-v)*8.3+phase[2]);inside=np.maximum(1-distance,0)
        # Intersect tilted planes rather than round mounds; no horizontal plateau.
        shape=np.maximum(np.minimum.reduce((inside,.58+.28*u-.18*v,.67-.21*u+.30*v)),0)*1.35;shard=shape*amplitude*np.clip(1+.08*u-.06*v,.80,1.20);where=np.ix_(yi%size,xi%size);height[where]=np.maximum(height[where],shard)
    # Tiny periodic grain remains, but cannot dominate the medium/coarse forms.
    grid=rng.integers(0,256,(512,512),dtype=np.uint8);p=np.pad(grid,2,mode='wrap');im=Image.fromarray(p).resize((2064,2064),Image.Resampling.BILINEAR).crop((8,8,2056,2056));height+=(np.asarray(im,dtype=np.float32)/255-.5)*.00025
    # Wrapped convolution softens subtexel cliffs, never a clamp at tile boundaries.
    height=(height*4+np.roll(height,1,0)+np.roll(height,-1,0)+np.roll(height,1,1)+np.roll(height,-1,1))/8
    fine=runpy.run_path(str(Path(__file__).with_name('surface_environment117.py')))['fields']()[1]
    return height*.70+fine*.32


def normal_grain():
    height=heightfield();size=len(height);du=(np.roll(height,-1,1)-np.roll(height,1,1))/(4/size);dv=(np.roll(height,-1,0)-np.roll(height,1,0))/(4/size);n=np.stack((-du,-dv,np.ones_like(du)),axis=2);n/=np.linalg.norm(n,axis=2)[:,:,None];return Image.fromarray(np.rint((n*.5+.5)*255).clip(0,255).astype(np.uint8),'RGB')


def png(im):
    b=io.BytesIO();im.save(b,format='PNG');return b.getvalue()
