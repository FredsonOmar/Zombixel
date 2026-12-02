"""149: broad irregular compound bodies carrying preserved144 fine relief."""
from pathlib import Path
import runpy
import numpy as np
from PIL import Image


def compose(original,substrate,c):
    n,m=substrate.shape;xx,yy=np.meshgrid(np.linspace(0,1,m),np.linspace(0,1,n));rng=np.random.default_rng(c['boundary_seed']);maps=[]
    for size in c['boundary_noise_sizes']:maps.append(np.asarray(Image.fromarray(rng.random((size,size)).astype('<f4')).resize((m,n),Image.Resampling.BILINEAR),dtype=float)-.5)
    jitter=c['boundary_jitter']*(.7*maps[0]+.3*maps[1]);signed=runpy.run_path(str(Path(__file__).with_name('surface_connected146.py')))['signed_polygon'];patches=[];weights=[]
    for polygon,height,slopes in zip(c['patch_polygons'],c['heights'],c['top_slopes']):
        distance=signed(xx,yy,polygon)+jitter;t=np.clip(.5+distance/c['edge_width'],0,1);weight=t*t*(3-2*t);center=np.mean(polygon,axis=0);top=1+slopes[0]*(xx-center[0])+slopes[1]*(yy-center[1]);patches.append(height*weight*top);weights.append(weight)
    macro=np.maximum.reduce(patches);base=4.5+substrate.astype(float);low=base+c['grain_gain']*(original[:,:,2].astype(float)-base);control=original.copy();candidate=original.copy();control[:,:,2]=low.astype('<f4');candidate[:,:,2]=(low+macro).astype('<f4')
    return control,candidate,macro,np.array(patches),np.array(weights)
