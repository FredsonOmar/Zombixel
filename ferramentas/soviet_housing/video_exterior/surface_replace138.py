"""138 replace selected coarse contributors with smaller clast groups, not add on caps.
Artistic visible surface trial only. No photo-derived height or hidden geometry.
"""
import copy
import numpy as np


def records_for_trial(records,c):
    rng=np.random.default_rng(c['seed']);selected=set(c['coarse_record_indices']);result=[copy.deepcopy(row) for i,row in enumerate(records) if i not in selected];groups=[]
    for index in c['coarse_record_indices']:
        parent=records[index];cx,cy=parent['center'];rx,ry=parent['radii'];s,co=np.sin(parent['angle']),np.cos(parent['angle']);children=[]
        for vv in np.arange(-.8,.81,c['normalized_spacing']):
            for uu in np.arange(-.8,.81,c['normalized_spacing']):
                u,v=np.asarray([uu,vv])+rng.uniform(-.09,.09,2);distance=max((u*np.cos(a)+v*np.sin(a))/den for a,den in zip(parent['phases'],parent['denominators']))
                if distance>.90:continue
                center=[float(cx+co*u*rx-s*v*ry),float(cy+s*u*rx+co*v*ry)];radius=np.asarray([rx,ry])*rng.uniform(*c['child_radius_factors'],2);height=parent['height']*rng.uniform(*c['child_height_factors']);angle=parent['angle']+rng.uniform(-np.pi,np.pi);sides=int(rng.integers(5,8));phases=np.linspace(0,2*np.pi,sides,endpoint=False)+rng.uniform(-.20,.20,sides);denoms=rng.uniform(.72,1.1,sides);tilt=rng.uniform(-.22,.22,4)
                child={'role':'fracture138','center':center,'radii':radius.tolist(),'height':float(height),'angle':float(angle),'phases':phases.tolist(),'denominators':denoms.tolist(),'tilt':tilt.tolist()};children.append(child);result.append(child)
        groups.append({'source_record':index,'source_parent':copy.deepcopy(parent),'children':children,'generated_count':len(children)})
    return result,groups


def change(xy,base,records,groups129,c,evaluate):
    modified,groups=records_for_trial(records,c);old=evaluate(xy,base,records,groups129);new=evaluate(xy,base,modified,groups129)
    # New children can only retain height inside the previous upper envelope.
    # This is a subtraction/replacement study, not higher debris or an extra layer.
    new=np.minimum(new,old);x0,x1,y0,y1=c['position_envelope'];edge=np.minimum.reduce((xy[:,0]-x0,x1-xy[:,0],xy[:,1]-y0,y1-xy[:,1]));blend=np.clip(edge/c['edge_fade_width'],0,1)
    return (new-old)*blend,groups
