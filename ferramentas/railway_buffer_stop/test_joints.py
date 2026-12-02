"""Actual convex exported buffer-stop joints, closure and negative controls."""
import sys,types,collections
import numpy as np
import geometry_common as c

COUNTS={'footing_':4,'base_':2,'frame_front_':2,'frame_rear_':2,'beam':1,'plate_':2,'pad_':2,'bolt_':8,'cross_tie_':2}
def helper():
    old=sys.modules.get('test_geometry');sys.modules['test_geometry']=types.ModuleType('test_geometry')
    try:return c.load('buffer_stop_convex_observer',c.BAYS/'test_joints.py')
    finally:
        if old is None:del sys.modules['test_geometry']
        else:sys.modules['test_geometry']=old

def shell(faces):
    edges=collections.Counter()
    for face in faces:
        pts=[tuple(p) for p in np.round(face,5)]
        for a,b in zip(pts,pts[1:]+pts[:1]):edges[(a,b)]+=1
    bad=sum(n!=1 or edges[(b,a)]!=1 for (a,b),n in edges.items())
    vol=float(np.einsum('ij,ij->i',faces[:,0],np.cross(faces[:,1],faces[:,2])).sum()/6)
    return bad,vol

def contact(a,b,sat):
    _,na,_=sat.data(a);_,nb,_=sat.data(b)
    for i,ta in enumerate(a):
        for j,tb in enumerate(b):
            if float(na[i]@nb[j])>-1+1e-6 or np.max(np.abs((tb-ta[0])@na[i]))>sat.EPS:continue
            drop=int(np.argmax(np.abs(na[i])));axes=[k for k in range(3) if k!=drop]
            if sat.intersection_area(ta[:,axes],tb[:,axes])/abs(na[i,drop])>sat.AREA_EPS:return True
    return False

def inspect(nodes,sat):
    errors=[];contacts=[];ground=[];shells=[]
    for prefix,count in COUNTS.items():
        matches=[(n,f) for n,f in nodes if n.startswith(prefix)]
        if len(matches)!=count:errors.append('wrong component count '+prefix)
    for name,f in nodes:
        bad,vol=shell(f);shells.append({'node':name,'bad_edges':bad,'volume':vol})
        if bad or vol<=1e-9:errors.append('invalid closed shell '+name)
        if name.startswith('footing_'):
            lo=f.min(axis=(0,1));hi=f.max(axis=(0,1))
            for x in (lo[0]+.1,hi[0]-.1):
                for y in (lo[1]+.1,hi[1]-.1):
                    zs=c.heights(f,x,y);z=float(min(zs)) if len(zs) else None
                    ground.append({'footing':name,'z':z})
                    if z is None or abs(z)>sat.EPS:errors.append('ground support '+name)
    relations=[('base_',('footing_',),2),('frame_front_',('base_',),1),('frame_rear_',('base_',),1),
               ('frame_front_',('beam',),1),('frame_rear_',('beam',),1),('plate_',('beam',),1),
               ('pad_',('plate_',),1),('bolt_',('plate_',),1),('cross_tie_',('base_',),2)]
    for prefix,targets,needed in relations:
        for name,a in nodes:
            if not name.startswith(prefix):continue
            touching=[]
            for other,b in nodes:
                if name==other or not other.startswith(targets):continue
                if np.any(np.minimum(a.max(axis=(0,1)),b.max(axis=(0,1)))<np.maximum(a.min(axis=(0,1)),b.min(axis=(0,1)))-sat.EPS):continue
                if contact(a,b,sat):touching.append(other)
            contacts.append({'node':name,'targets':targets,'touching':touching,'minimum_contacts':needed})
            if len(touching)<needed:errors.append('disconnected '+name+' -> '+str(targets))
    return {'passed':not errors,'errors':errors,'shells':shells,'contacts':contacts,'ground_samples':ground}

def run(nodes):
    sat=helper();result=inspect(nodes,sat);pair=sat.inspect(nodes)
    if not pair['passed']:result['errors'].append('interpenetration or same-facing exterior overlap')
    negatives={}
    for key,name,delta,remove in [('missing_base','base_left',None,True),('raised_frame','frame_front_left',[0,0,.03],False),('separated_pad','pad_left',[0,-.03,0],False),('beam_lifted','beam',[0,0,.03],False)]:
        modified=[(n,f+np.array(delta) if n==name and delta else f) for n,f in nodes if not(remove and n==name)]
        negatives[key]=not inspect(modified,sat)['passed']
    duplicate=sat.inspect(nodes+[('synthetic_duplicate',nodes[0][1].copy())])
    negatives['duplicate_piece']=not duplicate['passed'] and bool(duplicate['positive_volume_pairs'])
    if not all(negatives.values()):result['errors'].append('negative observer failed')
    result.update(pairwise=pair,negative_controls=negatives,synthetic_controls=sat.controls(),tolerance_m=sat.EPS,
                  limitations=['Convex closed components, contact by opposed triangle area within 1e-5 m, not engineering or physical impact certification.','Ground and aperture coverage finite; no collision, stress or moving mechanism claims.'])
    result['passed']=not result['errors'];return result

if __name__=='__main__':sys.exit(c.cli(run))
