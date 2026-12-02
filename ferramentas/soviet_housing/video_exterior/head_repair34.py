"""Asymmetric cosmetic mineral repair above one central window, UV1 color only.
Original authored outline, not a traced photo, new trim, shadow or physical plaster.
"""
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
POLYGON=((6.06,8.57),(6.16,8.62),(6.34,8.60),(6.48,8.57),(6.69,8.51),(6.86,8.47),(7.06,8.43),(7.26,8.34),(7.49,8.31),(7.70,8.22),(7.93,8.20),(8.17,8.15),(8.23,8.11),(7.96,8.13),(7.73,8.12),(7.48,8.16),(7.22,8.14),(6.99,8.19),(6.79,8.19),(6.59,8.26),(6.45,8.28),(6.26,8.39),(6.17,8.46))
def region(width,height):
    points=[((x+27)*width/72,(16.1-y)*height/16.1) for x,y in POLYGON]
    left=int(min(x for x,y in points))-4;top=int(min(y for x,y in points))-4
    right=int(max(x for x,y in points))+5;bottom=int(max(y for x,y in points))+5
    mask=Image.new('L',(right-left,bottom-top),0)
    ImageDraw.Draw(mask).polygon([(x-left,y-top) for x,y in points],fill=255)
    mask=mask.filter(ImageFilter.GaussianBlur(.85))
    return (left,top,right,bottom),mask
def apply(atlas,aged):
    if atlas.size!=(8192,2048) or atlas.mode!='RGB':raise ValueError('Expected original8192x2048RGBwallatlas')
    box,mask=region(*atlas.size);before=np.asarray(atlas.crop(box),dtype=np.float32)
    rng=np.random.default_rng(340613)
    coarse=Image.fromarray(np.uint8(rng.uniform(0,255,(9,16)))).resize(mask.size,Image.Resampling.BICUBIC)
    field=np.asarray(coarse,dtype=np.float32)/255
    pores=Image.fromarray(np.uint8(rng.uniform(0,255,mask.size[::-1]))).filter(ImageFilter.GaussianBlur(.55))
    pore=np.asarray(pores,dtype=np.float32)/255
    luminance=before.mean(axis=2,keepdims=True)
    tone=np.array([157,151,134] if aged else [176,170,153],dtype=np.float32)
    mineral=tone+(luminance-120)*.18+(before-luminance)*.09+(field[:,:,None]-.5)*17+(pore[:,:,None]-.5)*8
    alpha=np.asarray(mask,dtype=np.float32)/255*(.72+.28*field)*(.94 if aged else .84)
    after=np.uint8(np.clip(np.rint(before+(mineral-before)*alpha[:,:,None]),0,255))
    result=atlas.copy();result.paste(Image.fromarray(after),box[:2]);return result
