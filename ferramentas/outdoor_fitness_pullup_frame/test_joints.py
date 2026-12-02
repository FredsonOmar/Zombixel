"""Closed convex exported pull-up components and explicit support graph."""
import collections
import sys
import types
import numpy as np
import geometry_common as c

COUNTS={'plinth_':4,'footplate_':4,'post_':4,'cap_':4,'bar_':3}

def helper():
    old=sys.modules.get('test_geometry');sys.modules['test_geometry']=types.ModuleType('test_geometry')
    try:return c.load('pullup_convex_observer',c.BAYS/'test_joints.py')
    finally:
        if old is None:del sys.modules['test_geometry']
        else:sys.modules['test_geometry']=old

def shell(faces):
    edges=collections.Counter()
    for face in faces:
        pts=[tuple(p) for p in np.round(face,5)]
        for a,b in zip(pts,pts[1:]+pts[:1]):edges[(a,b)]+=1
    bad=sum(n!=1 or edges[(b,a)]!=1 for (a,b),n in edges.items())
    volume=float(np.einsum('ij,ij->i',faces[:,0],np.cross(faces[:,1],faces[:,2])).sum()/6)
    return bad,volume

def contact(a,b,sat):
    _,na,_=sat.data(a);_,nb,_=sat.data(b)
    for i,ta in enumerate(a):
        for k,tb in enumerate(b):
            if float(na[i]@nb[k])>-1+1e-6 or np.max(np.abs((tb-ta[0])@na[i]))>sat.EPS:continue
            drop=int(np.argmax(np.abs(na[i])));axes=[v for v in range(3) if v!=drop]
            if sat.intersection_area(ta[:,axes],tb[:,axes])/abs(na[i,drop])>sat.AREA_EPS:return True
    return False

def inspect(nodes,sat):
    errors=[];shells=[];contacts=[];ground=[]
    if len(nodes)!=sum(COUNTS.values()) or len({n for n,f in nodes})!=len(nodes):errors.append('unexpected or duplicate inventory')
    for prefix,count in COUNTS.items():
        if sum(n.startswith(prefix) for n,f in nodes)!=count:errors.append('wrong component count '+prefix)
    for name,f in nodes:
        bad,volume=shell(f);shells.append({'node':name,'bad_edges':bad,'volume':volume})
        if bad or volume<=1e-9:errors.append('invalid shell '+name)
        if name.startswith('plinth_'):
            lo=f.min(axis=(0,1));hi=f.max(axis=(0,1))
            for x in (lo[0]+.08,hi[0]-.08):
                for y in (lo[1]+.08,hi[1]-.08):
                    values=c.heights(f,x,y);z=float(min(values)) if len(values) else None
                    ground.append({'plinth':name,'xy':[float(x),float(y)],'z':z})
                    if z is None or abs(z)>sat.EPS:errors.append('ungrounded '+name)
    relations=[]
    for i in range(4):relations.extend([('footplate_%d'%i,'plinth_%d'%i),('post_%d'%i,'footplate_%d'%i),('cap_%d'%i,'post_%d'%i)])
    for i in range(3):relations.extend([('bar_%d'%i,'post_%d'%i),('bar_%d'%i,'post_%d'%(i+1))])
    by_name=dict(nodes)
    for name,other in relations:
        touching=name in by_name and other in by_name and contact(by_name[name],by_name[other],sat)
        contacts.append({'node':name,'support':other,'touching':bool(touching)})
        if not touching:errors.append('disconnected '+name+' -> '+other)
    return {'passed':not errors,'errors':errors,'shells':shells,'contacts':contacts,'ground_samples':ground}

def run(nodes):
    sat=helper();result=inspect(nodes,sat);pair=sat.inspect(nodes)
    if not pair['passed']:result['errors'].append('interpenetration or same-facing exterior overlap')
    negatives={}
    for key,name,delta,remove in [('missing_plinth','plinth_0',None,True),('missing_footplate','footplate_1',None,True),('raised_post','post_2',[0,0,.03],False),('missing_cap','cap_3',None,True),('raised_bar','bar_0',[0,0,.25],False),('shortened_bar_endpoint','bar_2',None,False)]:
        modified=[]
        for n,f in nodes:
            if remove and n==name:continue
            faces=f.copy()
            if n==name and delta:faces+=np.array(delta)
            if n==name and key=='shortened_bar_endpoint':
                # Move one endpoint only; the far endpoint stays attached.
                mask=np.isclose(faces[:,:,0],faces[:,:,0].min(),atol=1e-7)
                faces[:,:,0][mask]+=.03
            modified.append((n,faces))
        negatives[key]=not inspect(modified,sat)['passed']
    duplicate=sat.inspect(nodes+[('synthetic_duplicate',nodes[0][1].copy())])
    negatives['duplicate_piece']=not duplicate['passed'] and bool(duplicate['positive_volume_pairs'])
    if not all(negatives.values()):result['errors'].append('negative observer failed')
    result.update(pairwise=pair,negative_controls=negatives,synthetic_controls=sat.controls(),tolerance_m=sat.EPS,
                  limitations=['Convex closed exported solids; pairwise SAT and same-facing coplanar area check within 1e-5 m. Opposed planar contact is allowed.','Ground/contact checks finite, not safety, ergonomics, load capacity, structural, collision or physics certification.'])
    result['passed']=not result['errors'];return result

if __name__=='__main__':sys.exit(c.cli(run))
