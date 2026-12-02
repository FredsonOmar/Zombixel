"""Original dusty rose paint derivative for existing primary plinth faces.
No source-video pixels, physical color measurement or geometric damage.
"""
import numpy as np
from PIL import Image,ImageFilter
from materials import tinted_scan
NEW='primary_front_faded_rose_plinth'

def selected(face):
    return all(-.0001<=p[0]<=15.0001 and .5499<=p[1]<=1.8501 and 4.5054<=p[2]<=4.5306 for p in face)

def paint(aged):
    image=tinted_scan('concrete_floor_worn_001',(150,98,80) if aged else (162,107,88),.16).convert('RGB')
    data=np.asarray(image,dtype=np.float32);height,width=data.shape[:2];rng=np.random.default_rng(220913)
    low=Image.fromarray(rng.integers(0,256,(21,23),dtype=np.uint8),'L').resize((width,height),Image.Resampling.BICUBIC).filter(ImageFilter.GaussianBlur(7))
    fine=Image.fromarray(rng.integers(0,256,(73,87),dtype=np.uint8),'L').resize((width,height),Image.Resampling.BICUBIC).filter(ImageFilter.GaussianBlur(2))
    a=np.asarray(low,dtype=np.float32)/255;b=np.asarray(fine,dtype=np.float32)/255
    faded=np.clip((a-.49)*1.8,0,.30)*(1 if aged else .30)
    exposed=np.array((176,130,107) if aged else (183,136,112),dtype=np.float32)
    result=data*(1-faded[:,:,None])+exposed*faded[:,:,None]
    grime=np.clip((.44-b)*1.3,0,.18)*(1 if aged else .25)
    result*=1-grime[:,:,None]
    return Image.fromarray(np.uint8(np.clip(result,0,255)),'RGB')
