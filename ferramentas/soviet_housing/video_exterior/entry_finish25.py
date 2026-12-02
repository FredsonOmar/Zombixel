"""Local broken paint-loss albedo; no photo pixels, displacement or hidden recovery."""
import numpy as np
from PIL import Image,ImageFilter
from entry_finish17 import coordinates

def eligible(width,height):
    x,y,primary=coordinates(width,height)
    return primary&(x>.93)&(x<1.315)&(y>1.18)&(y<2.65)

def apply(image,aged):
    source=np.asarray(image.convert('RGB'));out=source.copy();height,width=source.shape[:2]
    mask=eligible(width,height);rows,cols=np.where(mask);y0,y1=rows.min(),rows.max()+1;x0,x1=cols.min(),cols.max()+1
    xall,yall,_=coordinates(width,height);x=xall[:,x0:x1];y=yall[y0:y1,:]
    h,w=y1-y0,x1-x0;rng=np.random.default_rng(250317)
    def field(size,blur):
        im=Image.fromarray(rng.integers(0,256,size,dtype=np.uint8)).resize((w,h),Image.Resampling.BICUBIC)
        return np.asarray(im.filter(ImageFilter.GaussianBlur(blur)),np.float32)/255.-.5
    medium=field((89,17),.5);fine=field((203,39),.35);broad=field((23,7),1.1)
    # Replace only the former cloudy right-side patch; do not recolor the whole entry.
    blend=np.clip((x-.93)/.025,0,1)*np.clip((1.315-x)/.025,0,1)*np.clip((y-1.18)/.07,0,1)*np.clip((2.65-y)/.07,0,1)
    tone=np.array((49,88,82) if aged else (62,107,101),np.float32)
    paint=tone[None,None,:]*(1+broad[:,:,None]*(.12 if aged else .05))+fine[:,:,None]*1.7
    # Broken neighboring loss clusters, not a continuous sine-shaped stripe.
    coverage=np.zeros((h,w),np.float32)
    for cx,cy,rx,ry in ((1.05,1.52,.032,.075),(1.025,1.70,.044,.095),
                       (1.07,1.86,.047,.095),(1.04,2.02,.043,.10),
                       (1.10,2.19,.067,.115),(1.15,2.30,.049,.065)):
        edge=1-((x-cx)/rx)**2-((y-cy)/ry)**2+medium*1.7+fine*.65
        coverage=np.maximum(coverage,np.clip(edge*4,0,1))
    coverage*=.78 if aged else .12
    under=np.array((122,133,112) if aged else (139,149,128),np.float32)+medium[:,:,None]*7
    paint=paint*(1-coverage[:,:,None])+under*coverage[:,:,None]
    old=source[y0:y1,x0:x1].astype(np.float32)
    out[y0:y1,x0:x1]=np.uint8(np.clip(old*(1-blend[:,:,None])+paint*blend[:,:,None],0,255))
    out[~mask]=source[~mask]
    return Image.fromarray(out)
