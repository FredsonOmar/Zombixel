"""121 mixed-scale mineral grain: fine base plus separated angular aggregates.
Procedural artistic hypothesis, not scanned/measured material or mesh relief.
"""
import io
import numpy as np
from PIL import Image


def periodic_noise(rng, resolution, size=2048):
    grid=rng.integers(0,256,(resolution,resolution),dtype=np.uint8)
    padding=2;factor=size//resolution
    source=Image.fromarray(np.pad(grid,padding,mode='wrap'))
    im=source.resize(((resolution+padding*2)*factor,)*2,Image.Resampling.BILINEAR)
    return np.asarray(im.crop((padding*factor,padding*factor,(padding+resolution)*factor,(padding+resolution)*factor)),dtype=np.float32)/255-.5


def shards(rng,count,radii,amplitudes,size=2048):
    height=np.zeros((size,size),np.float32)
    for _ in range(count):
        cx,cy=rng.uniform(0,size,2);rx,ry=rng.uniform(*radii,2);angle=rng.uniform(0,np.pi);amplitude=rng.uniform(*amplitudes);extent=int(np.ceil(max(rx,ry)*1.5));xi=np.arange(int(cx)-extent,int(cx)+extent+1);yi=np.arange(int(cy)-extent,int(cy)+extent+1);x=xi[None,:]-cx;y=yi[:,None]-cy;c,s=np.cos(angle),np.sin(angle);u=(x*c+y*s)/rx;v=(-x*s+y*c)/ry
        a,b,c,d=rng.uniform(.45,1.1,4);distance=np.maximum.reduce((np.abs(u),np.abs(v),np.abs(a*u+b*v),np.abs(c*u-d*v)));phase=rng.uniform(0,2*np.pi,2);distance+=.06*np.sin(u*5.3+phase[0])*np.sin(v*6.1+phase[1]);inside=np.maximum(1-distance,0)
        # Intersect non-horizontal facets. Each aggregate has its own tilt/cut.
        px,py=rng.uniform(-.26,.26,2);cut1,cut2=rng.uniform(.42,.76,2);shape=np.maximum(np.minimum.reduce((inside,cut1+px*u+.23*v,cut2-.27*u+py*v)),0);fragment=shape*amplitude;where=np.ix_(yi%size,xi%size);height[where]=np.maximum(height[where],fragment)
    return height


def fields():
    rng=np.random.default_rng(121031)
    base=periodic_noise(rng,1024)*.00032+periodic_noise(rng,512)*.00024+periodic_noise(rng,256)*.00012
    fine=shards(rng,26000,(1.5,4.5),(.00035,.0010))
    medium=shards(rng,5500,(4,10),(.0007,.0020))
    coarse=shards(rng,2600,(10,27),(.0030,.0070))
    height=(base+fine*.70)*1.8+medium*.75+coarse
    # Wrapped tiny anti-alias filter, retaining grain hierarchy and facets.
    height=(height*12+np.roll(height,1,0)+np.roll(height,-1,0)+np.roll(height,1,1)+np.roll(height,-1,1))/16
    return height,coarse


def normal_grain():
    height=fields()[0];size=len(height);du=(np.roll(height,-1,1)-np.roll(height,1,1))/(4/size);dv=(np.roll(height,-1,0)-np.roll(height,1,0))/(4/size);n=np.stack((-du,-dv,np.ones_like(du)),axis=2);n/=np.linalg.norm(n,axis=2)[:,:,None];return Image.fromarray(np.rint((n*.5+.5)*255).clip(0,255).astype(np.uint8),'RGB')


def png(im):
    b=io.BytesIO();im.save(b,format='PNG');return b.getvalue()
