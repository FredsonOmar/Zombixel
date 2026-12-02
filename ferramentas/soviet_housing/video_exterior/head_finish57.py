"""Single bounded albedo treatment; not scan, displacement or recovered mortar."""
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
BOUNDS=(6.04,8.11,8.34,8.63)
POLYGON=((6.08,8.57),(6.25,8.60),(6.52,8.50),(6.81,8.46),(7.04,8.37),(7.34,8.33),(7.56,8.25),(7.88,8.23),(8.18,8.13),(8.20,8.11),(7.91,8.12),(7.70,8.16),(7.42,8.13),(7.19,8.18),(6.94,8.21),(6.66,8.30),(6.45,8.36),(6.16,8.50))
def apply(atlas,exposure,aged):
    if atlas.size!=(8192,2048) or atlas.mode!='RGB' or exposure.shape!=(2048,8192,3):raise ValueError('Expected53 atlas and pre-repair exposure')
    xmin,ymin,xmax,ymax=BOUNDS;w,h=atlas.size
    left=int((xmin+27)*w/72);right=int((xmax+27)*w/72)+1;top=int((16.1-ymax)*h/16.1);bottom=int((16.1-ymin)*h/16.1)+1
    size=(right-left,bottom-top);x=((np.arange(left,right)+.5)*72/w-27)[None,:];y=(16.1-(np.arange(top,bottom)+.5)*16.1/h)[:,None]
    envelope=np.clip((x-xmin)/.025,0,1)*np.clip((xmax-x)/.025,0,1)*np.clip((y-ymin)/.025,0,1)*np.clip((ymax-y)/.025,0,1)
    mask=Image.new('L',size,0);ImageDraw.Draw(mask).polygon([((px+27)*w/72-left,(16.1-py)*h/16.1-top) for px,py in POLYGON],fill=255)
    mask=mask.filter(ImageFilter.GaussianBlur(.7));shape=np.asarray(mask,dtype=np.float64)/255
    rng=np.random.default_rng(570031)
    def field(dims,blur):
        image=Image.fromarray(rng.integers(0,256,dims,dtype=np.uint8)).resize(size,Image.Resampling.BICUBIC)
        return np.asarray(image.filter(ImageFilter.GaussianBlur(blur)),dtype=np.float64)/255
    broad=field((7,23),.4);broken=field((17,67),.2);fine=field((size[1],size[0]),.25)
    # Variable coverage and feathered broken edges; no repeated sine islands,
    # painted shadow, opaque card or extra geometry.
    coverage=shape*(.70+.30*broad)*np.clip((broken-.05)*3.0,0,1)
    source=np.clip(exposure[top:bottom,left:right],0,255).astype(np.float64)
    lum=source.mean(axis=2,keepdims=True)
    tone=np.array((158,151,134) if aged else (177,169,151),dtype=np.float64)
    mineral=tone+(lum-120)*.68+(source-lum)*.18+(fine[:,:,None]-.5)*13
    target=source+(mineral-source)*coverage[:,:,None]
    before=np.asarray(atlas.crop((left,top,right,bottom)),dtype=np.float64)
    pixels=np.uint8(np.clip(np.rint(before+(target-before)*envelope[:,:,None]),0,255))
    result=atlas.copy();result.paste(Image.fromarray(pixels),(left,top));return result
