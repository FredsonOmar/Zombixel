"""110 authored angular multiscale normal grain, cosmetic not mesh displacement."""
import io
import numpy as np
from PIL import Image


def heightfield():
    size=2048;rng=np.random.default_rng(110031);height=np.zeros((size,size),np.float32)
    # Jittered facets on a toroidal image; no sampled reference pixels.
    for i in range(44000):
        coarse=i>=38000;cx,cy=rng.uniform(0,size,2);rx,ry=rng.uniform(4.5,14.5,2) if coarse else rng.uniform(1.8,5.5,2);angle=rng.uniform(0,np.pi);amplitude=rng.uniform(.0014,.0045) if coarse else rng.uniform(.0005,.0022);extent=int(np.ceil(max(rx,ry)*1.5));xi=np.arange(int(cx)-extent,int(cx)+extent+1);yi=np.arange(int(cy)-extent,int(cy)+extent+1);x=xi[None,:]-cx;y=yi[:,None]-cy;c,s=np.cos(angle),np.sin(angle);u=(x*c+y*s)/rx;v=(-x*s+y*c)/ry
        # Unequal polygon planes avoid round pebble bumps and one regular grid.
        a,b,c,d=rng.uniform(.35,1.15,4);distance=np.maximum.reduce((np.abs(u),np.abs(v),np.abs(a*u+b*v),np.abs(c*u-d*v)))
        # Disturb each visible patch silhouette, rather than drawing the same
        # closed polygon plateau at every scale. All phases are local authored RNG.
        phase=rng.uniform(0,2*np.pi,3);distance+=.10*np.sin(u*4.1+phase[0])*np.sin(v*5.3+phase[1])+.045*np.sin((u+v)*9.7+phase[2]);shard=np.maximum(1-distance,0)**.82*amplitude;shard*=np.clip(1+.12*u-.09*v,.75,1.25);where=np.ix_(yi%size,xi%size);height[where]=np.maximum(height[where],shard)
    def periodic_noise(n,weight):
        grid=rng.integers(0,256,(n,n),dtype=np.uint8);p=np.pad(grid,2,mode='wrap');scale=size//n;im=Image.fromarray(p).resize((size+4*scale,size+4*scale),Image.Resampling.BILINEAR).crop((2*scale,2*scale,size+2*scale,size+2*scale));return (np.asarray(im,dtype=np.float32)/255-.5)*weight
    height+=periodic_noise(512,.00070)+periodic_noise(1024,.00030)
    # Retain the declared forward-normal budget without flattening chosen shapes.
    return height*.72


def normal_grain():
    height=heightfield();size=height.shape[0];du=(np.roll(height,-1,axis=1)-np.roll(height,1,axis=1))/(4/size);dv=(np.roll(height,-1,axis=0)-np.roll(height,1,axis=0))/(4/size);n=np.stack((-du,-dv,np.ones_like(du)),axis=2);n/=np.linalg.norm(n,axis=2)[:,:,None]
    return Image.fromarray(np.rint((n*.5+.5)*255).clip(0,255).astype(np.uint8),'RGB')


def png(im):
    b=io.BytesIO();im.save(b,format='PNG');return b.getvalue()
