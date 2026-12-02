"""140: decompose139clasts into a size hierarchy at conserved nominal rx*ry budget.
Area sums are recipe proxies, not union/projected/physical coverage measurements.
"""
import copy
import numpy as np


def decompose(old,c):
    rng=np.random.default_rng(c['hierarchy_seed']);center_rng=np.random.default_rng(c['center_seed']);new=[];families=[]
    for index,parent in enumerate(old):
        if index%c['retain_every']==0:
            child=copy.deepcopy(parent);new.append(child);families.append({'parent_index':index,'parent':copy.deepcopy(parent),'retained':True,'children':[child]});continue
        n=int(rng.integers(c['children_min'],c['children_max']+1));scales=rng.uniform(.8,1.2,(n,2))/np.sqrt(n);scales/=np.sqrt(np.sum(scales[:,0]*scales[:,1]));phase=rng.uniform(0,2*np.pi);children=[];co,s=np.cos(parent['angle']),np.sin(parent['angle']);rx,ry=parent['radii'];cx,cy=parent['center']
        centers=[center_rng.uniform(-.10,.10,2)]
        for attempt in range(1000):
            if len(centers)==n:break
            candidate=center_rng.uniform(-c['center_extent'],c['center_extent'],2)
            if np.linalg.norm(candidate)>c['center_extent']:continue
            if min(np.linalg.norm(candidate-prior) for prior in centers)<c['center_min_distance']:continue
            centers.append(candidate)
        if len(centers)!=n:raise RuntimeError('Unable to place irregular child centers within140budget')
        for j,scale in enumerate(scales):
            # Consume the old orbit draws so all later sizes/heights/angles stay exact.
            legacy_theta=phase+j*2*np.pi/n+rng.uniform(-.25,.25);legacy_radius=c['child_center_radius']*rng.uniform(.8,1.15);u,v=centers[j];child=copy.deepcopy(parent);child['center']=[float(cx+co*u*rx-s*v*ry),float(cy+s*u*rx+co*v*ry)];child['radii']=(np.asarray(parent['radii'])*scale).tolist();child['height']=float(parent['height']*np.sqrt(scale[0]*scale[1]));child['angle']=float(parent['angle']+rng.uniform(-.55,.55));children.append(child);new.append(child)
        families.append({'parent_index':index,'parent':copy.deepcopy(parent),'retained':False,'children':children})
    return new,families


def change(xy,base,records,groups129,oldchildren,c,evaluate):
    newchildren,families=decompose(oldchildren,c);remaining=[row for i,row in enumerate(records) if i not in set(c['removed_coarse_contributors'])];old=evaluate(xy,base,remaining+oldchildren,groups129);new=evaluate(xy,base,remaining+newchildren,groups129);old=np.minimum(old,c['absolute_height_ceiling']);new=np.minimum(new,c['absolute_height_ceiling']);x0,x1,y0,y1=c['position_envelope'];edge=np.minimum.reduce((xy[:,0]-x0,x1-xy[:,0],xy[:,1]-y0,y1-xy[:,1]));fade=np.clip(edge/c['edge_fade_width'],0,1)
    return (new-old)*fade,newchildren,families
