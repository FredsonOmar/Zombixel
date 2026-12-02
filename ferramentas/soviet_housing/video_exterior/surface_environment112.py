"""112 coarse-granule pigment hypothesis; no reference pixels/baked directional light."""
from pathlib import Path
import io
import numpy as np
from PIL import Image


def pigment_field():
    # Controlled source-derived construction: clone the frozen110 patch layout,
    # but do not change its RNG or export its height/normal. Tonal RNG is separate.
    p=Path(__file__).with_name('surface_environment110.py');source=p.read_text()
    changes=[('size=2048;rng=np.random.default_rng(110031);height=np.zeros((size,size),np.float32)','size=2048;rng=np.random.default_rng(110031);height=np.zeros((size,size),np.float32);pigment=np.zeros((size,size),np.float32);tones=np.zeros(44000);tones[38000:]=np.random.default_rng(112031).uniform(-.18,.18,6000)'),('where=np.ix_(yi%size,xi%size);height[where]=np.maximum(height[where],shard)','where=np.ix_(yi%size,xi%size);winning=shard>height[where];value=tones[i]*np.clip((1-distance)/.45,0,1);pigment[where]=np.where(winning,value,pigment[where]);height[where]=np.maximum(height[where],shard)'),('return height*.72','return pigment')]
    for old,new in changes:assert source.count(old)==1,old;source=source.replace(old,new,1)
    ns={'__file__':str(p),'__name__':'coarse_pigment112_source_construction'};exec(compile(source,str(p),'exec'),ns);return ns['heightfield']()


def layers(before):
    assert before.mode=='RGB' and before.size==(1024,1024)
    h,w=1024,1024;u=(np.arange(w)[None,:]+.5)/w;v=(np.arange(h)[:,None]+.5)/h;x=6+3*u;y=5.95-2.7*v;allowed=(x>6.18)&(x<8.82)&(y>4.10)&(y<5.77)
    edge=np.minimum.reduce((np.broadcast_to((x-6.18)/.18,(h,w)),np.broadcast_to((8.82-x)/.18,(h,w)),np.broadcast_to((y-4.10)/.18,(h,w)),np.broadcast_to((5.77-y)/.18,(h,w))));alpha=np.clip(edge,0,1);alpha=alpha*alpha*(3-2*alpha)*allowed
    field=pigment_field();U=3+1.5*u;V=2.975-1.35*v;px=(U%1)*2048-.5;py=(V%1)*2048-.5;ix=np.floor(px).astype(int);iy=np.floor(py).astype(int);ax=px-ix;ay=py-iy
    sample=field[iy%2048,ix%2048]*(1-ax)*(1-ay)+field[iy%2048,(ix+1)%2048]*ax*(1-ay)+field[(iy+1)%2048,ix%2048]*(1-ax)*ay+field[(iy+1)%2048,(ix+1)%2048]*ax*ay
    sample-=float((sample*alpha).sum()/alpha.sum());gain=1+sample*alpha;assert gain.min()>.80 and gain.max()<1.20
    result=np.rint(np.asarray(before,float)*gain[:,:,None]).clip(0,255).astype(np.uint8)
    return Image.fromarray(result,'RGB'),gain,allowed


def png(im):
    b=io.BytesIO();im.save(b,format='PNG');return b.getvalue()
