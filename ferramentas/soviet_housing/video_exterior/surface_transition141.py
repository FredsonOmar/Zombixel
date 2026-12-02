"""141 irregular transition trial: move a bounded fraction of140clasts, no new shapes.
Support-mask changes are artistic and explicit, not an inferred photo boundary.
"""
import copy
import numpy as np


def radius(theta,c):
    return c['support_radius']*(1+c['support_waves'][0]*np.sin(3*theta+.7)+c['support_waves'][1]*np.cos(5*theta+1.9))


def relocate(old,c):
    rng=np.random.default_rng(c['transition_seed']);x0,x1,y0,y1=c['old_position_envelope'];centers=np.asarray([row['center'] for row in old]);distance=np.minimum.reduce((centers[:,0]-x0,x1-centers[:,0],centers[:,1]-y0,y1-centers[:,1]));selected=np.argsort(distance,kind='stable')[:c['relocate_count']].tolist();new=copy.deepcopy(old);placed=[];outside_count=0;lo,hi,bot,top=c['position_envelope'];margin=c['center_safety_margin'];center=np.asarray(c['support_center'])
    for rank,index in enumerate(selected):
        require_outside=rank<c['minimum_centers_beyond_old'];accepted=False
        for attempt in range(20000):
            theta=rng.uniform(0,2*np.pi);r=radius(theta,c)*rng.uniform(*c['transition_center_radius_factors']);point=center+r*np.array([np.cos(theta),np.sin(theta)])
            if not (lo+margin<point[0]<hi-margin and bot+margin<point[1]<top-margin):continue
            beyond=point[0]<x0 or point[0]>x1 or point[1]<y0 or point[1]>y1
            if require_outside and not beyond:continue
            if placed and min(np.linalg.norm(point-p) for p in placed)<c['minimum_relocated_center_spacing']:continue
            new[index]['center']=point.tolist();placed.append(point);outside_count+=int(beyond);accepted=True;break
        if not accepted:raise RuntimeError(('Unable to populate141transition zone',rank,index))
    return new,{'selected_indices':selected,'moved_count':len(selected),'centers_beyond_old_contour':outside_count,'all_noncenter_recipe_parameters_preserved':True}


def masks(xy,c):
    ox0,ox1,oy0,oy1=c['old_position_envelope'];oldedge=np.minimum.reduce((xy[:,0]-ox0,ox1-xy[:,0],xy[:,1]-oy0,oy1-xy[:,1]));old=np.clip(oldedge/c['old_edge_fade_width'],0,1)
    dx=xy[:,0]-c['support_center'][0];dy=xy[:,1]-c['support_center'][1];theta=np.arctan2(dy,dx);rho=np.hypot(dx,dy);radial=np.clip((radius(theta,c)-rho)/c['irregular_fade_width'],0,1);x0,x1,y0,y1=c['position_envelope'];edge=np.minimum.reduce((xy[:,0]-x0,x1-xy[:,0],xy[:,1]-y0,y1-xy[:,1]));boundary=np.clip(edge/c['fine_boundary_fade_width'],0,1)
    return old,radial*boundary


def change(xy,base,records,groups129,oldchildren,c,evaluate):
    newchildren,receipt=relocate(oldchildren,c);remaining=[row for i,row in enumerate(records) if i not in set(c['removed_coarse_contributors'])];original=evaluate(xy,base,records,groups129);old=np.minimum(evaluate(xy,base,remaining+oldchildren,groups129),c['absolute_height_ceiling']);new=np.minimum(evaluate(xy,base,remaining+newchildren,groups129),c['absolute_height_ceiling']);oldmask,newmask=masks(xy,c)
    # Keep the coarse-cap replacement underneath the grain taper. Fading the
    # complete delta restores the old smooth caps wherever the new mask is low.
    background=np.minimum(evaluate(xy,base,remaining,groups129),c['absolute_height_ceiling']);x0,x1,y0,y1=c['position_envelope'];edge=np.minimum.reduce((xy[:,0]-x0,x1-xy[:,0],xy[:,1]-y0,y1-xy[:,1]));boundary=np.clip(edge/c['fine_boundary_fade_width'],0,1)
    return (background-original)*boundary+(new-background)*newmask-(old-original)*oldmask,newchildren,receipt,oldmask,newmask
