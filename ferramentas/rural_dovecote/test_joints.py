"""Closed convex pieces, grounded support graph and actual planar coverage."""
import sys
import numpy as np
import geometry_common as c
import contact_common as common
from planar_common import coverage


def slope_coverage(a,b,normal,sat):
    normal=np.asarray(normal,float);normal/=np.linalg.norm(normal)
    _,na,_=sat.data(a);_,nb,_=sat.data(b)
    plane=float(np.max(a@normal));aa=[t for t,n in zip(a,na) if n@normal>1-1e-6 and np.max(np.abs(t@normal-plane))<=sat.EPS]
    bb=[t for t,n in zip(b,nb) if n@normal<-1+1e-6 and np.max(np.abs(t@normal-plane))<=sat.EPS]
    drop=int(np.argmax(abs(normal)));axes=[i for i in range(3) if i!=drop]
    area=sum(float(np.linalg.norm(np.cross(t[1]-t[0],t[2]-t[0]))/2) for t in aa)
    covered=sum(sat.intersection_area(t[:,axes],u[:,axes])/abs(normal[drop]) for t in aa for u in bb)
    p=np.concatenate(aa) if aa else np.zeros((1,3));span=np.ptp(p,axis=0);tol=max(1e-10,float(2*span.sum())*sat.EPS)
    return {'passed':bool(area>1e-8 and covered>0 and abs(area-covered)<=tol),'required_area_m2':area,'covered_area_m2':covered,'residue_m2':area-covered,'area_tolerance_m2':tol}


def required_interfaces():
    rows=[('single_pedestal','mineral_plinth',2,-1),('single_pedestal','house_floor',2,1),('house_core','house_floor',2,-1)]
    for face,sign in (('front',1),('rear',-1)):
        for i in range(2):rows.append((f'{face}_landing_{i}',f'{face}_lower',1,sign))
    return rows


def inspect(nodes,sat):
    errors=[];shells=[];by=dict(nodes);ground=[];interfaces=[]
    if len(nodes)!=24 or len(by)!=len(nodes):errors.append('wrong final component inventory')
    for name,f in nodes:
        bad,v=common.shell(f);shells.append({'node':name,'bad_edges':bad,'volume':v})
        if bad or v<=1e-10:errors.append('invalid shell '+name)
        if f[:,:,2].min()<-sat.EPS:errors.append('below floor '+name)
    if 'mineral_plinth' in by:
        f=by['mineral_plinth']
        for x in (-.15,0,.15):
            for y in (-.15,0,.15):
                h=c.heights(f,x,y);z=float(h.min()) if len(h) else None;ground.append({'xy':[x,y],'z':z})
                if z is None or abs(z)>sat.EPS:errors.append('ungrounded plinth')
    else:errors.append('plinth missing')
    for a,b,axis,sign in required_interfaces():
        proof=coverage(by[a],by[b],axis,sign,sat) if a in by and b in by else {'passed':False}
        interfaces.append(dict(node=a,support=b,kind='planar_footprint',**proof))
        if not proof['passed']:errors.append('incomplete interface '+a+' -> '+b)
    for face in ('front','rear'):
        for side,normal in (('left',[-.5,0,1]),('right',[.5,0,1])):
            a,b='gable_'+face,'roof_'+side
            proof=slope_coverage(by[a],by[b],normal,sat) if a in by and b in by else {'passed':False}
            interfaces.append(dict(node=a,support=b,kind='full_gable_slope',**proof))
            if not proof['passed']:errors.append('uncovered gable slope '+a+' -> '+b)
    # Every physical component must be attached by positive opposed contact area.
    graph={n:set() for n in by};edges=[]
    for i,(n,f) in enumerate(nodes):
        for other,g in nodes[i+1:]:
            if np.any(np.minimum(f.max(axis=(0,1)),g.max(axis=(0,1)))-np.maximum(f.min(axis=(0,1)),g.min(axis=(0,1)))<-sat.EPS):continue
            if common.contact(f,g,sat):graph[n].add(other);graph[other].add(n);edges.append([n,other])
    reached={'mineral_plinth'} if 'mineral_plinth' in by else set();queue=list(reached)
    while queue:
        for n in graph[queue.pop()]-reached:reached.add(n);queue.append(n)
    detached=sorted(set(by)-reached)
    if detached:errors.append('detached from grounded support: '+','.join(detached))
    return {'passed':not errors,'errors':errors,'shells':shells,'interfaces':interfaces,'ground_samples':ground,'contact_edges':edges,'detached_nodes':detached}


def run(nodes):
    sat=common.helper();r=inspect(nodes,sat);by=dict(nodes);pair=sat.inspect(nodes);mutations=[];neg={}
    if not pair['passed']:r['errors'].append('positive volume or same-facing exterior overlap')
    for a,b,axis,sign in required_interfaces():
        if a not in by or b not in by:continue
        d=np.zeros(3);d[axis]=sign*.002;l=np.zeros(3);l[(axis+1)%3]=2
        mutations.append({'node':a,'support':b,'separated':not coverage(by[a]+d,by[b],axis,sign,sat)['passed'],'penetrated':not coverage(by[a]-d,by[b],axis,sign,sat)['passed'],'lateral_loss':not coverage(by[a]+l,by[b],axis,sign,sat)['passed'],'support_removed':not coverage(by[a],np.empty((0,3,3)),axis,sign,sat)['passed']})
    for face in ('front','rear'):
        for side,normal in (('left',[-.5,0,1]),('right',[.5,0,1])):
            a,b='gable_'+face,'roof_'+side
            if a not in by or b not in by:continue
            d=np.asarray(normal,float);d=d/np.linalg.norm(d)*.002
            mutations.append({'node':a,'support':b,'separated':not slope_coverage(by[a]+d,by[b],normal,sat)['passed'],'penetrated':not slope_coverage(by[a]-d,by[b],normal,sat)['passed'],'lateral_loss':not slope_coverage(by[a]+[0,2,0],by[b],normal,sat)['passed'],'support_removed':not slope_coverage(by[a],by[b]+[0,2,0],normal,sat)['passed']})
    neg['all_interface_mutations']=len(mutations)==11 and all(all(v for k,v in row.items() if k not in ('node','support')) for row in mutations)
    for name in ('mineral_plinth','single_pedestal','house_floor','house_core','front_lower','rear_lower','roof_left','roof_right','gable_front','gable_rear'):
        neg['missing_'+name]=not inspect([(n,f) for n,f in nodes if n!=name],sat)['passed']
    neg['assembly_raised']=not inspect([(n,f+[0,0,.03]) for n,f in nodes],sat)['passed']
    duplicate=sat.inspect(nodes+[('synthetic_duplicate',nodes[0][1].copy())]);neg['duplicate_piece']=not duplicate['passed'] and bool(duplicate['positive_volume_pairs'])
    if not all(neg.values()):r['errors'].append('negative observer failed')
    r.update(pairwise=pair,interface_mutations=mutations,negative_controls=neg,synthetic_controls=sat.controls(),tolerance_m=sat.EPS,limitations=['Full selected footprint and gable slope coverage within perimeter-times-1e-5m area tolerance, convex pairwise SAT and contact connectivity. Not nesting, fasteners, wind/weatherproofing/load/engineering certification. Overhangs intentional.'])
    r['passed']=not r['errors'];return r
if __name__=='__main__':sys.exit(c.cli(run))
