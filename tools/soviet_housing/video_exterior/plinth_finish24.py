"""World-mapped cosmetic fading, not recovered paint damage or measured albedo."""
import numpy as np
from PIL import Image,ImageFilter
NAME='primary_front_faded_rose_plinth'
def uv(p):return (p[0]/15.,(1.85-p[1])/1.30)
def paint(aged):
    w,h=2048,256;rng=np.random.default_rng(240611)
    def noise(size,blur):
        im=Image.fromarray(rng.integers(0,256,size,dtype=np.uint8)).resize((w,h),Image.Resampling.BICUBIC)
        return np.asarray(im.filter(ImageFilter.GaussianBlur(blur)),dtype=np.float32)/255.-.5
    broad=noise((5,33),14);medium=noise((13,105),3);fine=noise((h,w),.6)
    x=np.linspace(0,15,w)[None,:];y=np.linspace(1.85,.55,h)[:,None]
    base=np.array((150,98,80) if aged else (162,107,88),dtype=np.float32)
    data=np.empty((h,w,3),np.float32);data[:]=base
    strength=1 if aged else .28
    data+=((broad*11+medium*3)*strength)[:,:,None]
    # Broad, broken faded footprints, no decorative repeated tiles or invented text.
    field=np.zeros((h,w),np.float32)
    for cx,cy,rx,ry in ((4.6,.92,1.0,.21),(6.15,1.30,.42,.39),(9.25,1.08,.75,.29),(11.7,.77,.90,.16),(1.9,1.49,.64,.19)):
        d=((x-cx)/rx)**2+((y-cy)/ry)**2
        field=np.maximum(field,np.clip((1-d+medium*.65)*1.4,0,1))
    alpha=field*(.23 if aged else .045)
    faded=np.array((179,137,115),np.float32)
    data=data*(1-alpha[:,:,None])+faded*alpha[:,:,None]
    # Very restrained runoff and fine mineral variation, not geometric relief.
    runoff=(np.sin(x*4.3)+np.sin(x*9.7+.8))*.5
    data-=np.maximum(0,runoff)[:,:,None]*np.clip((1.45-y)/.9,0,1)[:,:,None]*(3 if aged else .6)
    data+=fine[:,:,None]*1.1
    return Image.fromarray(np.uint8(np.clip(data,0,255)))
