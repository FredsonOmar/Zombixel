"""Closed convex pieces, complete planar interface coverage and pairwise SAT."""
import sys
import numpy as np
import geometry_common as c
import contact_common as common

EXPECTED={f'{p}{i}' for p in ('footing','post','crossbar') for i in range(2)}|{f'cord{i}' for i in range(4)}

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

def relations():
    rows=[]
    for i in range(2):rows.extend([(f'post{i}',f'footing{i}',2,-1),(f'post{i}',f'crossbar{i}',2,1)])
    for i in range(4):rows.extend([(f'cord{i}','crossbar0',0,-1),(f'cord{i}','crossbar1',0,1)])
    return rows

def inspect(nodes,sat):
    errors=[];shells=[];ground=[];interfaces=[];by=dict(nodes)
    if len(nodes)!=10 or set(by)!=EXPECTED:errors.append('wrong component inventory')
    for name,f in nodes:
        bad,v=common.shell(f);shells.append({'node':name,'bad_edges':bad,'volume':v})
        if bad or v<=1e-10:errors.append('invalid shell '+name)
        if f[:,:,2].min()<-sat.EPS:errors.append('below floor '+name)
        if name.startswith('footing'):
            lo=f.min(axis=(0,1));hi=f.max(axis=(0,1))
            for x in (lo[0]+.03,hi[0]-.03):
                for y in (lo[1]+.03,hi[1]-.03):
                    h=c.heights(f,x,y);z=float(h.min()) if len(h) else None
                    ground.append({'footing':name,'xy':[float(x),float(y)],'z':z})
                    if z is None or abs(z)>sat.EPS:errors.append('ungrounded footing '+name)
    for a,b,axis,sign in relations():
        proof=coverage(by[a],by[b],axis,sign,sat) if a in by and b in by else {'passed':False}
        interfaces.append(dict(node=a,support=b,**proof))
        if not proof['passed']:errors.append('incomplete interface '+a+' -> '+b)
    return {'passed':not errors,'errors':errors,'shells':shells,'interfaces':interfaces,'ground_samples':ground}

def run(nodes):
    sat=common.helper();r=inspect(nodes,sat);pair=sat.inspect(nodes);neg={};by=dict(nodes);mutations=[]
    if not pair['passed']:r['errors'].append('positive volume or same-facing exterior overlap')
    for a,b,axis,sign in relations():
        if a not in by or b not in by:continue
        # Each specific support is tested independently, not only inventory removal.
        d=np.zeros(3);d[axis]=sign*.002
        separation=not coverage(by[a]+d,by[b],axis,sign,sat)['passed']
        penetration=not coverage(by[a]-d,by[b],axis,sign,sat)['passed']
        lateral=np.zeros(3);lateral[(axis+1)%3]=2.0
        missing_coverage=not coverage(by[a]+lateral,by[b],axis,sign,sat)['passed']
        removed=not coverage(by[a],np.empty((0,3,3)),axis,sign,sat)['passed']
        mutations.append({'node':a,'support':b,'separated':separation,'penetrated':penetration,'lateral_loss':missing_coverage,'support_absent_from_interface':removed})
    neg['all_interface_mutations']=bool(mutations) and all(all(v for k,v in p.items() if k not in ('node','support')) for p in mutations)
    for name in EXPECTED:
        neg['missing_'+name]=not inspect([(n,f) for n,f in nodes if n!=name],sat)['passed']
    neg['whole_assembly_raised']=not inspect([(n,f+np.array([0,0,.03])) for n,f in nodes],sat)['passed']
    duplicate=sat.inspect(nodes+[('synthetic_duplicate',nodes[0][1].copy())]);neg['duplicate_piece']=not duplicate['passed'] and bool(duplicate['positive_volume_pairs'])
    if not all(neg.values()):r['errors'].append('negative observer failed')
    r.update(pairwise=pair,negative_controls=neg,interface_mutations=mutations,synthetic_controls=sat.controls(),tolerance_m=sat.EPS,limitations=['Closed convex exported prisms and full pairwise SAT within 1e-5m. Planar footprint coverage of post bottoms/tops and eight cord endcaps; not tension/load/engineering/collision certification. Ground samples finite.'])
    r['passed']=not r['errors'];return r
if __name__=='__main__':sys.exit(c.cli(run))
