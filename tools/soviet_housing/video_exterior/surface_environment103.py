"""Local authored color and cosmetic normal grain, no reference pixels/mesh relief."""
import io
import numpy as np
from PIL import Image,ImageFilter


def png(im):
    buf=io.BytesIO();im.save(buf,format='PNG');return buf.getvalue()


def normal_grain():
    rng=np.random.default_rng(103772)
    grid=rng.integers(0,256,(256,256),dtype=np.uint8)
    padded=np.pad(grid,2,mode='wrap')
    noise=Image.fromarray(padded).resize((1040,1040),Image.Resampling.BILINEAR).filter(ImageFilter.GaussianBlur(1.2)).crop((8,8,1032,1032))
    height=(np.asarray(noise,dtype=float)/255-.5)*.004
    # Periodic derivatives make opposite normal-map borders consume wrapped neighbours.
    du=(np.roll(height,-1,axis=1)-np.roll(height,1,axis=1))/(4/1024)
    dv=(np.roll(height,-1,axis=0)-np.roll(height,1,axis=0))/(4/1024)
    n=np.stack((-du,-dv,np.ones_like(du)),axis=2);n/=np.linalg.norm(n,axis=2)[:,:,None]
    return Image.fromarray(np.rint((n*.5+.5)*255).clip(0,255).astype(np.uint8))


def layers(before):
    width=height=1024;u=(np.arange(width)+.5)/width;v=(np.arange(height)+.5)/height
    x=6+3*u[None,:];y=5.95-2.7*v[:,None];data=np.asarray(before.convert('RGB'),dtype=float)
    fx=(x+27)/72*before.width-.5;fy=(16.1-y)/16.1*before.height-.5
    ix=np.floor(fx).astype(int);iy=np.floor(fy).astype(int);ax=fx-ix;ay=fy-iy
    original=data[iy,ix]*(1-ax[:,:,None])*(1-ay[:,:,None])+data[iy,ix+1]*ax[:,:,None]*(1-ay[:,:,None])+data[iy+1,ix]*(1-ax[:,:,None])*ay[:,:,None]+data[iy+1,ix+1]*ax[:,:,None]*ay[:,:,None]
    edge=np.minimum(np.minimum((x-6)/.18,(9-x)/.18),np.minimum((y-3.25)/.18,(5.95-y)/.18));alpha=np.clip(edge,0,1);alpha=alpha*alpha*(3-2*alpha)
    rng=np.random.default_rng(103771);fine=rng.normal(0,2.5,(height,width));meso=np.asarray(Image.fromarray(rng.integers(0,256,(384,384),dtype=np.uint8)).resize((width,height),Image.Resampling.BILINEAR),float)/255-.5
    tiny=np.asarray(Image.fromarray(rng.integers(0,256,(800,800),dtype=np.uint8)).resize((width,height),Image.Resampling.BILINEAR).filter(ImageFilter.GaussianBlur(.45)),float)/255-.5
    grain=fine+meso*10+tiny*6
    target=np.array((151.,141.,122.))[None,None,:]+grain[:,:,None]
    authored=target*.90+original*.10
    final=np.rint(np.clip(original*(1-alpha[:,:,None])+authored*alpha[:,:,None],0,255)).astype(np.uint8)
    return Image.fromarray(final),original,alpha
