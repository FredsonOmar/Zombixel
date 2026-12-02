"""Actual exported closed convex boxes and explicit apiary support graph."""
import itertools
import sys
import numpy as np
import geometry_common as c
import contact_common as common


def relations():
    links=[]
    for end in (0,1):
        for side in (0,1):
            links.append((f'trestle{end}_crossbar',f'trestle{end}_foot{side}'))
            links.append((f'longitudinal_beam{side}',f'trestle{end}_crossbar'))
    for i in range(3):
        p=f'hive{i}_'
        for side in (0,1):links.append((p+'landing',f'longitudinal_beam{side}'))
        for part in ('lower_back','lower_front_left','lower_front_right'):links.append((p+part,p+'landing'))
        for part in ('lower_front_left','lower_front_right','lower_front_above'):links.append((p+part,p+'lower_back'))
        for part in ('lower_front_left','lower_front_right'):links.append((p+'lower_front_above',p+part))
        for part in ('lower_back','lower_front_above'):links.append((p+'upper_box',p+part))
        links.append((p+'painted_cap',p+'upper_box'))
    return links

EXPECTED={f'trestle{e}_{p}' for e in (0,1) for p in ('foot0','foot1','crossbar')}|{f'longitudinal_beam{s}' for s in (0,1)}|{f'hive{i}_{p}' for i in range(3) for p in ('landing','lower_back','lower_front_left','lower_front_right','lower_front_above','upper_box','painted_cap')}

def inspect(nodes,sat):
    errors=[];shells=[];ground=[];contacts=[]
    if len(nodes)!=29 or set(dict(nodes))!=EXPECTED:errors.append('wrong component inventory')
    for name,f in nodes:
        bad,volume=common.shell(f);lo=f.min(axis=(0,1));hi=f.max(axis=(0,1));points=np.unique(np.round(f.reshape(-1,3),5),axis=0)
        expected=np.array(list(itertools.product(*zip(np.round(lo,5),np.round(hi,5)))))
        is_box=len(points)==8 and {tuple(p) for p in points}=={tuple(p) for p in expected} and abs(volume-np.prod(hi-lo))<1e-6
        shells.append({'node':name,'bad_edges':bad,'volume':volume,'box_proven':bool(is_box)})
        if bad or volume<=1e-9 or not is_box:errors.append('invalid closed box '+name)
        if lo[2]<-sat.EPS:errors.append('below floor '+name)
        if '_foot' in name:
            for x in (lo[0]+.02,hi[0]-.02):
                for y in (lo[1]+.02,hi[1]-.02):
                    h=c.heights(f,x,y);z=float(h.min()) if len(h) else None
                    ground.append({'foot':name,'xy':[float(x),float(y)],'z':z})
                    if z is None or abs(z)>sat.EPS:errors.append('ungrounded foot '+name)
    by=dict(nodes)
    for a,b in relations():
        touching=a in by and b in by and common.contact(by[a],by[b],sat)
        contacts.append({'node':a,'support':b,'touching':bool(touching)})
        if not touching:errors.append('disconnected '+a+' -> '+b)
    return {'passed':not errors,'errors':errors,'shells':shells,'contacts':contacts,'ground_samples':ground}

def run(nodes):
    sat=common.helper();r=inspect(nodes,sat);pair=sat.inspect(nodes);neg={}
    if not pair['passed']:r['errors'].append('positive volume or same-facing exterior overlap')
    for name in ('trestle0_foot0','trestle1_crossbar','longitudinal_beam0','hive1_landing','hive2_lower_back','hive0_lower_front_above','hive1_upper_box','hive2_painted_cap'):
        neg['missing_'+name]=not inspect([(n,f) for n,f in nodes if n!=name],sat)['passed']
        neg['raised_'+name]=not inspect([(n,f+np.array([0,0,.03]) if n==name else f) for n,f in nodes],sat)['passed']
    duplicate=sat.inspect(nodes+[('synthetic_duplicate',nodes[0][1].copy())]);neg['duplicate_piece']=not duplicate['passed'] and bool(duplicate['positive_volume_pairs'])
    neg['whole_assembly_raised']=not inspect([(n,f+np.array([0,0,.03])) for n,f in nodes],sat)['passed']
    if not all(neg.values()):r['errors'].append('negative observer failed')
    controls=sat.controls()
    r.update(pairwise=pair,negative_controls=neg,synthetic_controls=controls,tolerance_m=sat.EPS,limitations=['Closed convex boxes and pairwise SAT within 1e-5m; specific interfaces require opposed coplanar area, not complete load/engineering/bee husbandry certification. Finite ground samples.'])
    r['passed']=not r['errors'];return r
if __name__=='__main__':sys.exit(c.cli(run))
