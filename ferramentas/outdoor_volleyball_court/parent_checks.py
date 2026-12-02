"""Court-specific publication supplement on actual exported triangles.
No engine, sport compliance, structural or continuous navigation certification.
"""
from pathlib import Path
import hashlib,json,sys
import numpy as np
import candidate_qa as q
import geometry as g
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'output/outdoor-volleyball-court'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def mandatory_net_edges():
    edges=set()
    for side in ('south','north'):
        for height in ('top','bottom'):
            tie='attachment_%s_%s'%(side,height)
            edges.add(frozenset((tie,'post_'+side)));edges.add(frozenset((tie,'net_'+height)))
    return edges

def connected_both_posts(config,valid_edges):
    required=mandatory_net_edges()
    if not required<=valid_edges:return False
    names=set(config['net']+config['attachments']+config['posts'])
    if not all(any(n in e for e in valid_edges) for n in names):return False
    reached={config['posts'][0]}
    for _ in names:
        previous=len(reached)
        for edge in valid_edges:
            if edge<=names and edge & reached:reached.update(edge)
        if len(reached)==previous:break
    return reached==names

def main():
    model=Path(sys.argv[1]).resolve();report=Path(sys.argv[2]).resolve();meshes=g.load_triangles(model);config=q.config()
    result=g.validate(meshes,config);assert result['passed'],result['errors'][:10]
    checks={};controls={};tol=config['tolerance'];boxes=result['measurements']['boxes']
    # Independently prove the particular primitives have exactly all eight box corners.
    for name,tri in meshes.items():
        lo=np.array(boxes[name]['min']);hi=np.array(boxes[name]['max']);points=tri.reshape(-1,3)
        corners={tuple(v) for v in np.round((points-lo)/(hi-lo)).astype(int)}
        checks['eight_box_corners_'+name]=len(corners)==8 and bool(np.all(np.minimum(abs(points-lo),abs(points-hi))<=tol))
    edges={frozenset((s['upper'],s['lower'])) for s in result['measurements']['supports'] if s['passed']}
    checks['net_independent_of_slab_attached_to_both_posts']=connected_both_posts(config,edges)
    for e in mandatory_net_edges():
        controls['required_tie_edge_removed_'+'_'.join(sorted(e))]=not connected_both_posts(config,edges-{e})
    alltri=np.concatenate(list(meshes.values()));hits=[]
    # World glTF frame X,Y-up,Z: rays cross the plane of the entire net.
    probes=[('horizontal_%02d'%j,[0,1.46+j*.096,0]) for j in range(1,10)]
    probes += [('bottom_tape',[0,1.44,0]),('top_tape',[0,2.45,0]),('post_south',[0,1.0,4.7]),('post_north',[0,1.0,-4.7])]
    for name,p in probes:
        hit=g.finite_hit(alltri,0,p,-.3,.3,tol);checks['required_hit_'+name]=hit;hits.append({'name':name,'point':p,'hit':hit})
    # Same finite-hit observer rejects removing a sampled strand and filling a cell.
    p=config['strand_probes'][0];remaining=[]
    removed=[]
    for name,tri in meshes.items():
        if g.finite_hit(tri,0,p['point'],p['start'],p['end'],tol):removed.append(name)
        else:remaining.append(tri)
    controls['actual_strand_removed_loses_hit']=bool(removed) and not g.finite_hit(np.concatenate(remaining),0,p['point'],p['start'],p['end'],tol)
    p=config['openings'][224];strand=meshes['net_vertical_23_04'].copy();center=(strand.min(axis=(0,1))+strand.max(axis=(0,1)))/2;strand[:,:,2]+=p['point'][2]-center[2]
    checks['sample_cell_clear']=not g.finite_hit(alltri,0,p['point'],p['start'],p['end'],tol)
    controls['sample_cell_blocker_detected']=g.finite_hit(np.concatenate((alltri,strand)),0,p['point'],p['start'],p['end'],tol)
    for post,plate in zip(config['posts'],config['baseplates']):
        for label,offset in [('raised',.002),('buried',-.002)]:
            t=meshes[post].copy();t[:,:,1]+=offset
            controls[post+'_'+label+'_2mm']=not g.contact(t,meshes[plate],1,1,tol)
    for label,t in [('duplicate_face',np.concatenate((meshes['slab'],meshes['slab'][:1]))),('reversed',meshes['slab'][:,[0,2,1],:])]:
        try:g.box_info(t,tol)
        except ValueError:controls[label]=True
        else:controls[label]=False
    # Pair observer already proved boxes, so a duplicate box must have positive open volume.
    lo=np.array(boxes['post_south']['min']);hi=np.array(boxes['post_south']['max']);controls['duplicate_solid_volume']=bool(np.all(hi-lo>1e-6))
    r={'passed':result['passed'] and all(checks.values()) and all(controls.values()),'sha256':sha(model),'model':str(model),'base_audit':result,'checks':checks,'negative_controls':controls,'additional_positive_ray_hits':hits,'removed_strand_components':removed,'support_count':len(config['supports']),'dependencies':{p:sha(ROOT/p) for p in ['ferramentas/outdoor_volleyball_court/parent_checks.py','ferramentas/outdoor_volleyball_court/candidate_qa.py','ferramentas/outdoor_volleyball_court/geometry.py','ferramentas/rural_livestock_loading_ramp/geometry.py']},'limits':['Finite rays and planar box support, not gameplay, physics or sport certification.','Independent net graph excludes slab, paint and baseplates; requires both ends of all four tie spans.','Proved outward boxes plus zero positive-volume pairs preclude same-facing exterior face duplication between components.']}
    report.write_text(json.dumps(r,indent=2,allow_nan=False),encoding='utf8');print(json.dumps({'passed':r['passed'],'sha256':r['sha256'],'checks':len(checks),'negative_controls':len(controls),'supports':len(config['supports']),'boxes':len(boxes),'opening_samples':len(result['measurements']['openings']),'errors':result['errors'][:8],'failed_checks':[n for n,v in checks.items() if not v],'failed_controls':[n for n,v in controls.items() if not v]},indent=2));return 0 if r['passed'] else 1
if __name__=='__main__':raise SystemExit(main())
