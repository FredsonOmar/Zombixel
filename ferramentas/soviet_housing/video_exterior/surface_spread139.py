"""139: redistribute the SAME138clasts; no added grain count/height/shape RNG.
Farthest-point sampling is an artistic spacing proposal, not photo segmentation.
"""
import copy
import numpy as np


def redistribute(groups,c):
    old=[copy.deepcopy(child) for group in groups for child in group['children']];assert len(old)==85
    rng=np.random.default_rng(c['placement_seed']);x0,x1,y0,y1=c['center_bounds'];points=rng.uniform([x0,y0],[x1,y1],(c['placement_candidates'],2));chosen=[];distance=np.full(len(points),np.inf);index=int(rng.integers(len(points)))
    for _ in old:
        chosen.append(index);distance=np.minimum(distance,np.sum((points-points[index])**2,axis=1));distance[chosen]=-1;index=int(np.argmax(distance))
    centers=points[chosen];order=rng.permutation(len(old));new=copy.deepcopy(old)
    for row,center in zip(new,centers[order]):row['center']=center.tolist()
    return old,new


def change(xy,base,records,groups129,children138,c,evaluate):
    oldchildren,newchildren=redistribute(children138,c);selected=set(c['removed_coarse_contributors']);remaining=[row for i,row in enumerate(records) if i not in selected]
    original=evaluate(xy,base,records,groups129);old=np.minimum(evaluate(xy,base,remaining+oldchildren,groups129),original);new=evaluate(xy,base,remaining+newchildren,groups129)
    #138used a pointwise old-cap ceiling, confining relief to its four islands.
    #139allows redistribution into prior gaps while keeping the global peak budget.
    new=np.minimum(new,c['absolute_height_ceiling']);x0,x1,y0,y1=c['position_envelope'];edge=np.minimum.reduce((xy[:,0]-x0,x1-xy[:,0],xy[:,1]-y0,y1-xy[:,1]));fade=np.clip(edge/c['edge_fade_width'],0,1)
    return (new-old)*fade,oldchildren,newchildren
