"""142 whole-sample study; no interior patch mask or photographic height sampling.
Control resamples actual140 triangles; candidate reuses140 grain shapes over the whole unit.
"""
import copy
import numpy as np


def grid(c):
    i0,i1,j0,j1=c['global_quarter_grid_bounds'];ii,jj=np.meshgrid(np.arange(i0,i1+1),np.arange(j0,j1+1));return ii,jj


def control_grid(source_positions,c):
    ii,jj=grid(c);flat=source_positions.reshape(-1,3);q=np.rint((flat[:,:2]-[8.18,4.38])/.000375).astype(int);i0,i1,j0,j1=c['global_quarter_grid_bounds'];keep=(q[:,0]>=i0-4)&(q[:,0]<=i1+4)&(q[:,1]>=j0-4)&(q[:,1]<=j1+4);keys=q[keep];vals=flat[keep];unique,first=np.unique(keys,axis=0,return_index=True);lookup={tuple(k):v for k,v in zip(unique,vals[first])};result=np.empty(ii.shape+(3,),float);witnesses=0;source_ids=np.empty(ii.shape,np.int32);tq=q.reshape(-1,3,2);low=tq.min(axis=1);high=tq.max(axis=1);selected=np.flatnonzero((low[:,0]>=i0-4)&(high[:,0]<=i1+4)&(low[:,1]>=j0-4)&(high[:,1]<=j1+4));triangle_lookup={}
    for ti in selected:
        x,y=low[ti];step=int(high[ti,0]-x);diagonal=0 if np.any(np.all(tq[ti]==[x+step,y],axis=1)) else 1;triangle_lookup[(int(x),int(y),step,diagonal)]=int(ti)
    for j in range(ii.shape[0]):
        for i in range(ii.shape[1]):
            x,y=int(ii[j,i]),int(jj[j,i]);key=(x,y);step=1 if 864<=x<1024 and 864<=y<1024 else 4;tx,ty=(x//step)*step,(y//step)*step;source_ids[j,i]=triangle_lookup[(tx,ty,step,0 if x-tx>=y-ty else 1)]
            if key in lookup:result[j,i]=lookup[key];witnesses+=1;continue
            x0,y0=(x//4)*4,(y//4)*4;u,v=(x-x0)/4,(y-y0)/4;a=lookup[(x0,y0)].astype(float);d=lookup[(x0+4,y0+4)].astype(float)
            if u>=v:result[j,i]=a*(1-u)+lookup[(x0+4,y0)].astype(float)*(u-v)+d*v
            else:result[j,i]=a*(1-v)+d*u+lookup[(x0,y0+4)].astype(float)*(v-u)
    return result.astype('<f4'),{'actual_source_vertex_witnesses':witnesses,'total_grid_vertices':int(ii.size),'others':'Barycentric subdivision of the actual source coarse triangles, then FLOAT32 export. Normals recomputed, not old-render-byte equivalence.'},source_ids


def grain_recipe(prototypes,c):
    rng=np.random.default_rng(c['grain_seed']);x0,x1,y0,y1=c['tile_bounds'];area=(x1-x0)*(y1-y0);mean=float(np.mean([r['radii'][0]*r['radii'][1] for r in prototypes]));margin=max(max(r['radii']) for r in prototypes)*1.6;expanded=(x1-x0+2*margin)*(y1-y0+2*margin);count=int(np.ceil(c['nominal_overlap_budget']*expanded/(np.pi*mean)));rows=[];order=[]
    while len(order)<count:order.extend(rng.permutation(len(prototypes)).tolist())
    for index in order[:count]:
        row=copy.deepcopy(prototypes[index]);row['center']=[float(rng.uniform(x0-margin,x1+margin)),float(rng.uniform(y0-margin,y1+margin))];row['angle']=float(row['angle']+rng.uniform(-np.pi,np.pi));rows.append(row)
    return rows,{'prototype_count':len(prototypes),'generated_count':count,'nominal_overlap_budget':c['nominal_overlap_budget'],'margin':margin,'tile_area_artistic':area,'expanded_area_artistic':expanded,'mean_prototype_rxry':mean,'budget_limit':'Nominal sum of ellipse areas, not union, visible grains, physical coverage or photographic measurement.'}


def candidate_grid(xy,base,rows,c):
    # The imported prototype algorithm already defines caps and ramps. Evaluate it
    # at every grid vertex; use the source substrate but no legacy medium/coarse caps.
    xx,yy=xy[:,:,0].astype(float),xy[:,:,1].astype(float);xaxis=np.linspace(c['tile_bounds'][0],c['tile_bounds'][1],xx.shape[1]);yaxis=np.linspace(c['tile_bounds'][2],c['tile_bounds'][3],xx.shape[0]);grain=np.zeros_like(xx)
    for row in rows:
        cx,cy=row['center'];rx,ry=row['radii'];extent=max(rx,ry)*1.6;ix=np.flatnonzero(abs(xaxis-cx)<=extent+.000002);iy=np.flatnonzero(abs(yaxis-cy)<=extent+.000002)
        if not len(ix) or not len(iy):continue
        x=xx[np.ix_(iy,ix)]-cx;y=yy[np.ix_(iy,ix)]-cy;s,co=np.sin(row['angle']),np.cos(row['angle']);u=(x*co+y*s)/rx;v=(-x*s+y*co)/ry;distance=np.full_like(x,-100.)
        for a,den in zip(row['phases'],row['denominators']):distance=np.maximum(distance,(u*np.cos(a)+v*np.sin(a))/den)
        a,b,cc,d=row['tilt'];shape=np.maximum(np.minimum(.74+a*u+b*v,.80+cc*u+d*v),0)*np.clip((1-distance)*5,0,1);where=np.ix_(iy,ix);grain[where]=np.maximum(grain[where],row['height']*shape)
    gx=np.clip((xx-8.18)/.0015,0,400);gy=np.clip((yy-4.38)/.0015,0,400);ix=np.minimum(gx.astype(int),399);iy=np.minimum(gy.astype(int),399);u,v=gx-ix,gy-iy;substrate=base[iy,ix]*(1-u)*(1-v)+base[iy,ix+1]*u*(1-v)+base[iy+1,ix]*(1-u)*v+base[iy+1,ix+1]*u*v;height=4.5+(substrate+np.logaddexp(0,(grain-substrate)/.00013)*.00013);return height.astype('<f4'),grain.astype('<f4'),substrate.astype('<f4')


def triangles(position):
    ny,nx=position.shape[:2];j,i=np.indices((ny-1,nx-1));a=j.ravel()*nx+i.ravel();b=a+1;cc=a+nx;d=cc+1;indices=np.stack((a,b,d,a,d,cc),axis=1).reshape(-1,3);return position.reshape(-1,3)[indices].reshape(-1,3),indices
