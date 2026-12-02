"""Closed boxes, all slat end footprints, floor datum and complete pairwise SAT."""
import itertools
import sys
import numpy as np
import geometry_common as c
import contact_common as common
from planar_common import coverage

POSTS={f'post_{x}_{y}' for x in (-.705,.705) for y in (-.605,.605)}
BOARDS={f'base_front_rear_{y}' for y in (-.605,.605)}|{f'base_side_{x}' for x in (-.705,.705)}|{f'rear_slat_{i}' for i in range(5)}|{f'side_slat_{x}_{i}' for x in (-.705,.705) for i in range(5)}|{f'front_retainer_{i}' for i in range(2)}
EXPECTED=POSTS|BOARDS

def relations():
    rows=[]
    for y in (-.605,.605):
        for x in (-.705,.705):rows.append((f'base_front_rear_{y}',f'post_{x}_{y}',0,1 if x>0 else -1))
    for x in (-.705,.705):
        for y in (-.605,.605):rows.append((f'base_side_{x}',f'post_{x}_{y}',1,1 if y>0 else -1))
    for i in range(5):
        for x in (-.705,.705):
            rows.append((f'rear_slat_{i}',f'post_{x}_0.605',0,1 if x>0 else -1))
            for y in (-.605,.605):rows.append((f'side_slat_{x}_{i}',f'post_{x}_{y}',1,1 if y>0 else -1))
    for i in range(2):
        for x in (-.705,.705):rows.append((f'front_retainer_{i}',f'post_{x}_-0.605',0,1 if x>0 else -1))
    return rows

def inspect(nodes,sat):
    errors=[];shells=[];ground=[];interfaces=[];by=dict(nodes)
    if len(nodes)!=25 or set(by)!=EXPECTED:errors.append('wrong component inventory')
    for name,f in nodes:
        bad,v=common.shell(f);lo=f.min(axis=(0,1));hi=f.max(axis=(0,1));p=np.unique(np.round(f.reshape(-1,3),5),axis=0)
        corners=set(itertools.product(*zip(np.round(lo,5),np.round(hi,5))))
        is_box=len(p)==8 and set(map(tuple,p))==corners and abs(v-np.prod(hi-lo))<1e-6
        shells.append({'node':name,'bad_edges':bad,'volume':v,'box_proven':bool(is_box)})
        if bad or v<=1e-10 or not is_box:errors.append('invalid box '+name)
        if lo[2]<-sat.EPS:errors.append('below ground '+name)
        if name in POSTS or name.startswith('base_'):
            for x in (lo[0]+.015,hi[0]-.015):
                for y in (lo[1]+.015,hi[1]-.015):
                    h=c.heights(f,x,y);z=float(h.min()) if len(h) else None
                    ground.append({'node':name,'xy':[float(x),float(y)],'z':z})
                    if z is None or abs(z)>sat.EPS:errors.append('ungrounded '+name)
    for a,b,axis,sign in relations():
        proof=coverage(by[a],by[b],axis,sign,sat) if a in by and b in by else {'passed':False}
        interfaces.append(dict(node=a,support=b,**proof))
        if not proof['passed']:errors.append('incomplete interface '+a+' -> '+b)
    return {'passed':not errors,'errors':errors,'shells':shells,'interfaces':interfaces,'ground_samples':ground}

def run(nodes):
    sat=common.helper();r=inspect(nodes,sat);by=dict(nodes);pair=sat.inspect(nodes);mutations=[]
    if not pair['passed']:r['errors'].append('positive volume or same-facing exterior overlap')
    for a,b,axis,sign in relations():
        if a not in by or b not in by:continue
        d=np.zeros(3);d[axis]=sign*.002;lateral=np.zeros(3);lateral[(axis+1)%3]=2
        mutations.append({'node':a,'support':b,'separated':not coverage(by[a]+d,by[b],axis,sign,sat)['passed'],'penetrated':not coverage(by[a]-d,by[b],axis,sign,sat)['passed'],'lateral_loss':not coverage(by[a]+lateral,by[b],axis,sign,sat)['passed'],'support_removed':not coverage(by[a],np.empty((0,3,3)),axis,sign,sat)['passed']})
    neg={'all_interface_mutations':len(mutations)==42 and all(all(v for k,v in row.items() if k not in ('node','support')) for row in mutations)}
    for name in sorted(EXPECTED):neg['missing_'+name]=not inspect([(n,f) for n,f in nodes if n!=name],sat)['passed']
    neg['whole_assembly_raised']=not inspect([(n,f+np.array([0,0,.03])) for n,f in nodes],sat)['passed']
    neg['whole_assembly_buried']=not inspect([(n,f-np.array([0,0,.03])) for n,f in nodes],sat)['passed']
    duplicate=sat.inspect(nodes+[('synthetic_duplicate',nodes[0][1].copy())]);neg['duplicate_piece']=not duplicate['passed'] and bool(duplicate['positive_volume_pairs'])
    if not all(neg.values()):r['errors'].append('negative observer failed')
    r.update(pairwise=pair,negative_controls=neg,interface_mutations=mutations,synthetic_controls=sat.controls(),tolerance_m=sat.EPS,limitations=['Box solids and pairwise SAT, full slat/base end-face coverage within 1e-5m positional tolerance, not fastener/structural/load/composting certification. Ground samples finite.'])
    r['passed']=not r['errors'];return r
if __name__=='__main__':sys.exit(c.cli(run))
