"""152 same recipe evaluated finer, versus actual triangle subdivision control."""
from pathlib import Path
import runpy
import numpy as np


def subdivide(array):
    a=np.asarray(array,dtype=float);shape=(a.shape[0]*2-1,a.shape[1]*2-1)+a.shape[2:];fine=np.empty(shape,float);fine[::2,::2]=a;fine[::2,1::2]=(a[:,:-1]+a[:,1:])*.5;fine[1::2,::2]=(a[:-1,:]+a[1:,:])*.5;fine[1::2,1::2]=(a[:-1,:-1]+a[1:,1:])*.5;return fine.astype(np.asarray(array).dtype)


def fields(source,macro,rows,c,profile):
    control=subdivide(source);macro_fine=subdivide(macro);height,grain,substrate=runpy.run_path(str(Path(__file__).with_name('surface_profile144.py')))['field'](control[:,:,:2],rows,profile);base=4.5+substrate.astype(float);candidate=control.copy();candidate[:,:,2]=(base+c['grain_gain']*(height.astype(float)-base)+macro_fine.astype(float)).astype('<f4');assert np.array_equal(candidate[::2,::2],source);return control,candidate,macro_fine,height,grain,substrate
