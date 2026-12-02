"""Bounded authored dark-value hypothesis, not recovered stain/shadow causality."""
import io
import numpy as np
from PIL import Image,ImageFilter


def layers(before):
    assert before.mode=='RGB' and before.size==(1024,1024)
    h,w=before.height,before.width;y=5.95-2.7*(np.arange(h)[:,None]+.5)/h;x=6+3*(np.arange(w)[None,:]+.5)/w
    allowed=(x>6.73)&(x<8.27)&(y>3.43)&(y<4.015)
    rng=np.random.default_rng(107031)
    def noise(nx,ny,blur):
        im=Image.fromarray(rng.integers(0,256,(ny,nx),dtype=np.uint8)).resize((w,h),Image.Resampling.BILINEAR)
        return np.asarray(im.filter(ImageFilter.GaussianBlur(blur)),float)/255
    broad=noise(31,29,2.5);broken=noise(179,157,.7)
    # Non-periodic, softened irregular footprint. Lower extent is an artistic fade,
    # not an observed stain termination beyond the cropped reference.
    edge=np.minimum.reduce([np.broadcast_to((x-6.73)/.19,(h,w)),np.broadcast_to((8.27-x)/.18,(h,w)),np.broadcast_to((y-3.43)/.25,(h,w)),np.broadcast_to((4.015-y)/.025,(h,w))])
    edge=np.clip(edge+(broad-.5)*.40,0,1);edge=edge*edge*(3-2*edge)
    alpha=.46*edge*np.clip(.68+broad*.40+(broken-.5)*.32,0,1)*allowed
    base=np.asarray(before,float);result=np.rint(base*(1-alpha[:,:,None])).clip(0,255).astype(np.uint8)
    return Image.fromarray(result,'RGB'),alpha,allowed


def png(im):
    b=io.BytesIO();im.save(b,format='PNG');return b.getvalue()
