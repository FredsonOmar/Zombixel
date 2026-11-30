import numpy as np

def coverage(a,b,axis,sign,sat):
    normal=np.zeros(3);normal[axis]=sign
    _,na,_=sat.data(a)
    nb=sat.data(b)[1] if len(b) else np.empty((0,3))
    plane=float(a[:,:,axis].max() if sign>0 else a[:,:,axis].min())
    aa=[t for t,n in zip(a,na) if float(n@normal)>1-1e-6 and np.max(np.abs(t[:,axis]-plane))<=sat.EPS]
    bb=[t for t,n in zip(b,nb) if float(n@normal)<-1+1e-6 and np.max(np.abs(t[:,axis]-plane))<=sat.EPS]
    axes=[i for i in range(3) if i!=axis]
    area=sum(float(np.linalg.norm(np.cross(t[1]-t[0],t[2]-t[0]))/2) for t in aa)
    covered=sum(sat.intersection_area(t[:,axes],u[:,axes]) for t in aa for u in bb)
    vertices=np.concatenate(aa) if aa else np.zeros((1,3));span=vertices[:,axes].max(axis=0)-vertices[:,axes].min(axis=0)
    tolerance=max(1e-10,float(2*span.sum())*sat.EPS)
    return {'passed':bool(area>1e-8 and covered>0 and abs(area-covered)<=tolerance),'required_area_m2':area,'covered_area_m2':covered,'residue_m2':area-covered,'area_tolerance_m2':tolerance,'required_triangles':len(aa),'support_triangles':len(bb),'axis':axis,'sign':sign,'plane':plane}

