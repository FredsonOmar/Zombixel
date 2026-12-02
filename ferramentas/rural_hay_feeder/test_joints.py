"""Exported convex pieces, contacts, and finite ground checks; not engineering QA."""
import collections
import sys
import types
import numpy as np
import geometry_common as c

COUNTS={'quadro0_pe':2,'quadro1_pe':2,'quadro0_travessa':1,'quadro1_travessa':1,'tabua_inferior':1,'ripa_':24,'trilho_superior_':2,'longarina_base_':2}

def helper():
    old=sys.modules.get('test_geometry');sys.modules['test_geometry']=types.ModuleType('test_geometry')
    try:return c.load('feeder_convex_observer',c.BAYS/'test_joints.py')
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
    if len(nodes)!=sum(COUNTS.values()) or len({n for n,f in nodes})!=len(nodes):errors.append('unexpected or duplicate component inventory')
    for prefix,count in COUNTS.items():
        if sum(n.startswith(prefix) for n,f in nodes)!=count:errors.append('wrong component count '+prefix)
    by=dict(nodes)
    for name,f in nodes:
        bad,volume=shell(f);shells.append({'node':name,'bad_edges':bad,'volume':volume})
        if bad or volume<=1e-9:errors.append('invalid shell '+name)
        if f[:,:,2].min()<-sat.EPS:errors.append('below ground '+name)
        if '_pe' in name:
            lo=f.min(axis=(0,1));hi=f.max(axis=(0,1))
            for x in (lo[0]+.02,hi[0]-.02):
                for y in (lo[1]+.02,hi[1]-.02):
                    h=c.heights(f,x,y);z=float(min(h)) if len(h) else None
                    ground.append({'foot':name,'xy':[float(x),float(y)],'z':z})
                    if z is None or abs(z)>sat.EPS:errors.append('ungrounded foot '+name)
    relations=[]
    for end in (0,1):
        beam='quadro%d_travessa'%end
        relations.append(('tabua_inferior',beam))
        for s in (-1,1):
            leg='quadro%d_pe%d'%(end,s)
            relations.extend([(beam,leg),('trilho_superior_%d'%s,leg),('longarina_base_%d'%s,leg)])
    for s in (-1,1):
        for i in range(12):relations.extend([('ripa_%d_%02d'%(s,i),'tabua_inferior'),('ripa_%d_%02d'%(s,i),'trilho_superior_%d'%s)])
    for a,b in relations:
        touching=a in by and b in by and contact(by[a],by[b],sat)
        contacts.append({'node':a,'support':b,'touching':bool(touching)})
        if not touching:errors.append('disconnected '+a+' -> '+b)
    return {'passed':not errors,'errors':errors,'shells':shells,'contacts':contacts,'ground_samples':ground}

def run(nodes):
    sat=helper();result=inspect(nodes,sat);pair=sat.inspect(nodes)
    if not pair['passed']:result['errors'].append('interpenetration or same-facing coplanar area')
    negatives={}
    for key,name,delta,remove in [('missing_foot','quadro0_pe-1',None,True),('raised_foot','quadro0_pe-1',[0,0,.03],False),('missing_beam','quadro1_travessa',None,True),('raised_base','tabua_inferior',[0,0,.03],False),('detached_slat','ripa_1_05',[0,0,.03],False),('detached_rail','trilho_superior_-1',[0,-.20,0],False)]:
        altered=[(n,f+np.array(delta) if n==name and delta else f) for n,f in nodes if not(remove and n==name)]
        negatives[key]=not inspect(altered,sat)['passed']
    d=sat.inspect(nodes+[('synthetic_duplicate',nodes[0][1].copy())]);negatives['duplicate_piece']=not d['passed'] and bool(d['positive_volume_pairs'])
    if not all(negatives.values()):result['errors'].append('negative observer failed')
    controls=sat.controls()
    if controls!=8:result['errors'].append('SAT controls failed')
    result.update(pairwise=pair,negative_controls=negatives,synthetic_controls=controls,tolerance_m=sat.EPS,limitations=['Finite geometry/contact/ground checks, convex SAT within 1e-5 m; not structural, livestock, ergonomic or collision certification.'])
    result['passed']=not result['errors'];return result

if __name__=='__main__':sys.exit(c.cli(run))
