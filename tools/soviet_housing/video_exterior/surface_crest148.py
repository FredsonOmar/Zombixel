"""148: interrupt narrow steep sections, retaining connected cap plateaux."""
import numpy as np
from PIL import Image


def compose(wide,narrow,c):
    assert wide.shape==narrow.shape and np.array_equal(wide[:,:,:2],narrow[:,:,:2])
    n,m=wide.shape[:2];rng=np.random.default_rng(c['seed']);field=np.zeros((n,m),float)
    for size,weight in zip(c['gate_sizes'],c['gate_weights']):
        source=Image.fromarray(rng.random((size,size)).astype('<f4'))
        field+=weight*np.asarray(source.resize((m,n),Image.Resampling.BILINEAR),dtype=float)
    lo,hi=c['gate_thresholds'];t=np.clip((field-lo)/(hi-lo),0,1);gate=t*t*(3-2*t)
    zwide=wide[:,:,2].astype(float);znarrow=narrow[:,:,2].astype(float)
    candidate=narrow.copy();candidate[:,:,2]=(zwide+gate*(znarrow-zwide)).astype('<f4')
    boundary=zwide!=znarrow
    assert np.array_equal(candidate[~boundary],narrow[~boundary])
    return candidate,gate,field,boundary
