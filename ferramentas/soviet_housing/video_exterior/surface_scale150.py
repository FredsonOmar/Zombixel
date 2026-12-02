"""150: similar smaller grains, conserved nominal area,149macro unchanged."""
from pathlib import Path
import copy,runpy
import numpy as np


def recipes(parents,c):
    rng=np.random.default_rng(c['seed']);result=[]
    for index,parent in enumerate(parents):
        for child in range(c['children_per_parent']):
            row=copy.deepcopy(parent);rho=np.sqrt(rng.random());theta=rng.uniform(0,2*np.pi);co,si=np.cos(parent['angle']),np.sin(parent['angle']);dx=c['center_jitter_fraction']*parent['radii'][0]*rho*np.cos(theta);dy=c['center_jitter_fraction']*parent['radii'][1]*rho*np.sin(theta);row['center']=[parent['center'][0]+co*dx-si*dy,parent['center'][1]+si*dx+co*dy];row['radii']=[v*c['radius_scale'] for v in parent['radii']];row['height']=parent['height']*c['height_scale'];row['parent150']=index;row['child150']=child;result.append(row)
    return result


def compose(original,substrate,macro,rows,c,profile):
    kernel=runpy.run_path(str(Path(__file__).with_name('surface_profile144.py')))['field'];height,grain,checked_substrate=kernel(original[:,:,:2],rows,profile);assert np.array_equal(substrate,checked_substrate)
    base=4.5+substrate.astype(float);low=base+c['grain_gain']*(height.astype(float)-base);candidate=original.copy();candidate[:,:,2]=(low+macro).astype('<f4');return candidate,height,grain
