"""All convex boxes, grounded contact graph and declared bearing footprints."""
import sys
import numpy as np
import geometry_common as c
import contact_common as common
from planar_common import coverage


def relations():
    rows=[]
    for edge in ('near','far'):
        for side in ('l','r'):rows.append((f'support_{side}_{edge}',f'landing_crossbeam_{edge}',2,1))
        rows.append((f'landing_crossbeam_{edge}','shared_landing',2,1))
        for side in ('l','r'):
            for i in range(1,4):rows.append((f'stringer_{side}_{i}_{edge}',f'tread_{side}_{i}',2,1))
    return rows


def inspect(nodes,sat):
    errors=[];by=dict(nodes);shells=[];ground=[];interfaces=[];graph={n:set() for n in by};edges=[]
    if len(nodes)!=26 or len(by)!=26:errors.append('wrong assembly inventory')
    for n,f in nodes:
        bad,v=common.shell(f);shells.append({'node':n,'bad_edges':bad,'volume':v})
        if bad or v<=1e-10:errors.append('invalid shell '+n)
        if f[:,:,2].min()<-sat.EPS:errors.append('below ground '+n)
        if n.startswith('support_'):
            lo=f.min(axis=(0,1));hi=f.max(axis=(0,1))
            for x in (lo[0]+.015,hi[0]-.015):
                for y in (lo[1]+.02,hi[1]-.02):
                    h=c.heights(f,x,y);z=float(h.min()) if len(h) else None;ground.append({'node':n,'xy':[float(x),float(y)],'z':z})
                    if z is None or abs(z)>sat.EPS:errors.append('ungrounded support '+n)
    for a,b,axis,sign in relations():
        proof=coverage(by[a],by[b],axis,sign,sat) if a in by and b in by else {'passed':False}
        interfaces.append(dict(node=a,support=b,**proof))
        if not proof['passed']:errors.append('uncovered bearing '+a+' -> '+b)
    for i,(n,f) in enumerate(nodes):
        for other,g in nodes[i+1:]:
            if np.any(np.minimum(f.max(axis=(0,1)),g.max(axis=(0,1)))-np.maximum(f.min(axis=(0,1)),g.min(axis=(0,1)))<-sat.EPS):continue
            if common.contact(f,g,sat):graph[n].add(other);graph[other].add(n);edges.append([n,other])
    reached={n for n in by if n.startswith('support_')};queue=list(reached)
    while queue:
        for n in graph[queue.pop()]-reached:reached.add(n);queue.append(n)
    detached=sorted(set(by)-reached)
    if detached:errors.append('unattached pieces '+','.join(detached))
    if 'handhold_post' not in by or 'shared_landing' not in graph.get('handhold_post',set()):errors.append('handhold not attached to landing')
    return {'passed':not errors,'errors':errors,'shells':shells,'ground_samples':ground,'interfaces':interfaces,'contact_edges':edges,'detached_nodes':detached}


def run(nodes):
    sat=common.helper();r=inspect(nodes,sat);by=dict(nodes);pair=sat.inspect(nodes);mut=[];neg={}
    if not pair['passed']:r['errors'].append('positive volume or same-facing exterior overlap')
    for a,b,axis,sign in relations():
        if a not in by or b not in by:continue
        d=np.zeros(3);d[axis]=sign*.002;l=np.zeros(3);l[(axis+1)%3]=2
        mut.append({'node':a,'support':b,'separated':not coverage(by[a]+d,by[b],axis,sign,sat)['passed'],'penetrated':not coverage(by[a]-d,by[b],axis,sign,sat)['passed'],'lateral_loss':not coverage(by[a]+l,by[b],axis,sign,sat)['passed'],'support_removed':not coverage(by[a],np.empty((0,3,3)),axis,sign,sat)['passed']})
    neg['all_interface_mutations']=len(mut)==18 and all(all(v for k,v in row.items() if k not in ('node','support')) for row in mut)
    for name in ('shared_landing','handhold_post','landing_crossbeam_near','support_l_far','tread_r_2','stringer_l_2_near'):
        neg['missing_'+name]=not inspect([(n,f) for n,f in nodes if n!=name],sat)['passed']
    neg['raised_assembly']=not inspect([(n,f+[0,0,.03]) for n,f in nodes],sat)['passed']
    neg['buried_assembly']=not inspect([(n,f-[0,0,.03]) for n,f in nodes],sat)['passed']
    dup=sat.inspect(nodes+[('synthetic_duplicate',nodes[0][1].copy())]);neg['duplicate']=not dup['passed'] and bool(dup['positive_volume_pairs'])
    if not all(neg.values()):r['errors'].append('negative observer failed')
    r.update(pairwise=pair,interface_mutations=mut,negative_controls=neg,synthetic_controls=sat.controls(),tolerance_m=sat.EPS,limitations=['Full support tops and stringer tops are the declared bearing regions, tread/landing overhang outside them intentional. Contact graph is geometric, not structural/cantilever/load/fastener certification. Four central supports grounded, stringers joined by opposed area contacts.'])
    r['passed']=not r['errors'];return r
if __name__=='__main__':sys.exit(c.cli(run))
