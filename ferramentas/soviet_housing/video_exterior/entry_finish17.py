"""Original cosmetic panel patina in existing UV1; no photo pixels or relief.
Only the primary entrance's panel-coordinate bands are eligible. Depth faces
share UV1 with their fronts; no independently reconstructed hidden side finish.
"""
import numpy as np
from PIL import Image,ImageFilter

def coordinates(width,height):
    u=(np.arange(width,dtype=np.float32)+.5)/width*3
    x=(np.mod(u,1)*3-1.5)[None,:]
    y=(3.3-(np.arange(height,dtype=np.float32)+.5)/height*3.3)[:,None]
    eligible=(np.floor(u)[None,:]==1)&(np.abs(x)>.90)&(np.abs(x)<1.325)&(y>0)&(y<2.94)
    return x,y,eligible

def apply_entry_patina(image,aged):
    im=image.convert('RGB');before=np.asarray(im);height,width=before.shape[:2]
    x,y,eligible=coordinates(width,height);rng=np.random.default_rng(170219)
    def field(size):
        raw=Image.fromarray(rng.integers(0,256,size=size,dtype=np.uint8),'L')
        return np.asarray(raw.resize((width,height),Image.Resampling.BICUBIC).filter(ImageFilter.GaussianBlur(.65)),dtype=np.float32)/255
    broad=field((33,71));mid=field((112,257));grain=field((512,1024))
    # Low-chroma faded paint, not a uniform shadow or blue/green palette swap.
    tone=np.array((49,88,82) if aged else (62,107,101),dtype=np.float32)
    modulation=1+(broad-.5)*(.15 if aged else .065)+(mid-.5)*(.045 if aged else .025)
    paint=tone[None,None,:]*modulation[:,:,None]+(grain[:,:,None]-.5)*3.0
    # Broken connected patches: broader irregular body on right, sparse rubbing
    # on left, dirty neutral losses near feet. No equally spaced vertical chips.
    right=np.maximum.reduce([np.exp(-((x-1.16)/.15)**2-((y-2.22)/.23)**2),
                             np.exp(-((x-1.055)/.11)**2-((y-1.80)/.18)**2)*.78,
                             np.exp(-((x-1.19)/.09)**2-((y-1.47)/.22)**2)*.67])
    left=np.exp(-((x+1.12)/.18)**2-((y-1.45)/.43)**2)*.33
    foot_left=np.exp(-((x+1.13)/.22)**2-((y-.13)/.34)**2)
    foot_right=np.exp(-((x-1.16)/.19)**2-((y-.06)/.23)**2)*.46
    body=right+left
    # Mesoscale field fragments the irregular patch, without a solid decal shape.
    loss=np.clip((body*(.62+.38*broad)+(.5-mid)*.36-.40)*3.0,0,1)*.78
    foot=np.clip(((foot_left+foot_right)*(.65+.35*mid)+(.5-broad)*.40-.34)*2.5,0,1)
    if not aged:loss*=.16;foot*=.12
    undercoat=np.array((116,126,106) if aged else (141,146,128),dtype=np.float32)+(grain[:,:,None]-.5)*9
    dirty=np.array((115,112,97),dtype=np.float32)+(mid[:,:,None]-.5)*16
    faded=np.clip(body*(.55+broad)*.20,0,.30)*(1 if aged else .25)
    pale=np.array((84,111,101),dtype=np.float32)
    paint=paint*(1-faded[:,:,None])+pale*faded[:,:,None]
    paint=paint*(1-loss[:,:,None])+undercoat*loss[:,:,None]
    paint=paint*(1-foot[:,:,None])+dirty*foot[:,:,None]
    # Blend within the eligible panel band and preserve every outside pixel.
    transition=np.clip((np.abs(x)-.90)/.035,0,1)*np.clip((2.94-y)/.08,0,1)
    amount=transition*eligible
    out=np.uint8(np.clip(before.astype(np.float32)*(1-amount[:,:,None])+paint*amount[:,:,None],0,255))
    out[~eligible]=before[~eligible]
    return Image.fromarray(out,'RGB')
