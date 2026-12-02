"""Authored97 cabinet diffuse/roughness only; no reference pixels or text.
Local deterministic grain and restrained edge scuffs, not scanned materials.
"""
import io
from PIL import Image,ImageDraw,ImageFilter
import numpy as np
SIZE=1024


def png(image):
    stream=io.BytesIO();image.save(stream,format='PNG',compress_level=9);return stream.getvalue()


def srgb(linear):
    x=np.asarray(linear);return np.where(x<=.0031308,12.92*x,1.055*np.power(x,1/2.4)-.055)*255


def artwork(role):
    rng=np.random.default_rng({'brown':9701,'plate':9702,'paper':9703}[role]);size=SIZE
    color={'brown':(.245,.105,.032),'plate':(.43,.46,.43),'paper':(.73,.73,.65)}[role]
    base=srgb(color);grain=rng.normal(0,1.5,(size,size,1))
    coarse=Image.fromarray(rng.integers(90,166,(32,32),dtype=np.uint8)).resize((size,size),Image.Resampling.BICUBIC).filter(ImageFilter.GaussianBlur(11))
    slow=(np.asarray(coarse,dtype=float)-128)/128
    arr=np.clip(base[None,None,:]*(1+slow[:,:,None]*.035)+grain,0,255).astype(np.uint8);image=Image.fromarray(arr);draw=ImageDraw.Draw(image)
    rough=np.full((size,size),{'brown':232,'plate':207,'paper':250}[role],dtype=np.uint8);roughimage=Image.fromarray(rough);rd=ImageDraw.Draw(roughimage)
    point=lambda x,y:((x-5.36)/.64*size,(2.58-y)/1.08*size)
    if role=='brown':
        # Small chips cluster near the visible frame edges and bottom panel;
        # no large cloudy islands, no structural fractures or rust mechanism claim.
        for side in ('left','bottom','header'):
            for j in range(35):
                if side=='left':x,y=5.363+rng.uniform(0,.015),rng.uniform(1.51,2.57)
                elif side=='bottom':x,y=rng.uniform(5.37,5.965),1.513+rng.uniform(0,.014)
                else:x,y=rng.uniform(5.37,5.965),2.565+rng.uniform(-.008,.008)
                px,py=point(x,y);w,h=rng.uniform(1,5),rng.uniform(1,6);tone=(91,73,48) if j%3 else (159,114,63)
                draw.polygon([(px,py),(px+w,py-1),(px+w*.7,py+h),(px-1,py+h*.5)],fill=tone);rd.rectangle((px-1,py-1,px+w+1,py+h+1),fill=244)
        for j in range(25):
            x,y=rng.uniform(5.39,5.95),rng.uniform(1.54,1.80);px,py=point(x,y);draw.line((px,py,px+rng.uniform(-1,2),py+rng.uniform(3,15)),fill=(127,88,49),width=1)
    elif role=='plate':
        for lo,hi in (((5.384,1.86),(5.976,2.20)),((5.396,2.39),(5.58,2.548)),((5.594,2.245),(5.976,2.382))):
            x0,y1=point(lo[0],lo[1]);x1,y0=point(hi[0],hi[1]);draw.rectangle((x0+2,y0+2,x1-2,y1-2),outline=(151,155,146),width=2)
        for j in range(120):
            x,y=rng.uniform(5.39,5.96),rng.uniform(1.87,2.54);px,py=point(x,y);draw.line((px,py,px+rng.uniform(3,13),py+rng.uniform(-1,1)),fill=(173,177,168),width=1)
    else:
        # Subtle yellowing around the physical paper edge, not fake readable text.
        lo,hi=point(5.407,2.166),point(5.592,1.908)
        draw.rectangle((lo[0]+1,lo[1]+1,hi[0]-1,hi[1]-1),outline=(194,193,173),width=3)
    white=Image.new('L',(size,size),255)
    rgbrough=Image.merge('RGB',(white,roughimage,white))
    return image,rgbrough
