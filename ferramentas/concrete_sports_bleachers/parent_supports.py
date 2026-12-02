"""Supplementary exported-box joint and rail-support checks; no engine."""
from pathlib import Path
import importlib.util,json
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'output/concrete-sports-bleachers'
spec=importlib.util.spec_from_file_location('bleacher_resource',ROOT/'ferramentas/concrete_sports_bleachers/validate.py')
v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
TOL=2e-5

def collect(path):
    doc,blob,raw=v.base.load_glb(path);groups={}
    for _,node,m in v.base.instances(doc):
        chunks=[]
        for prim in doc['meshes'][node['mesh']]['primitives']:
            p=v.base.accessor(doc,blob,prim['attributes']['POSITION']).astype(float)
            world=(np.c_[p,np.ones(len(p))]@m.T)[:,:3]
            idx=v.base.accessor(doc,blob,prim['indices']).ravel().astype(int).reshape(-1,3)
            chunks.append(world[idx])
        groups[node['name']]=np.concatenate(chunks)
    return groups

def bounds(tri):return tri.reshape(-1,3).min(axis=0),tri.reshape(-1,3).max(axis=0)

def audit(groups):
    platform=groups['Rear platform'];lo,hi=bounds(platform)
    assert np.allclose(lo,[-5,0,-4.7],atol=TOL) and np.allclose(hi,[5,2.1,-4],atol=TOL)
    # Use the actual triangle roof for all post supports, not its solid AABB.
    post_names=[n for n in groups if 'post' in n.lower()]
    samples=[]
    for name in post_names:
        post=groups[name];a,b=bounds(post);x=float((a[0]+b[0])/2);d=float(-(a[2]+b[2])/2);bottom=float(a[1])
        if name.startswith('Side post '):
            side=name.split()[2];row=int(name.split()[3])+1
            support=groups[f'Seat row {row} {side}']
        else:support=platform
        hit=v.hit_height(support,x,d,bottom+.01)
        assert hit is not None and abs(hit-bottom)<=TOL,(name,bottom,hit)
        samples.append({'post':name,'bottom_y':bottom,'support_hit_y':hit})
    assert len(samples)==27
    for x in (-4,-2,0,2,4):
        for d in (4.1,4.35,4.55):
            hit=v.hit_height(platform,x,d,2.11);assert hit is not None and abs(hit-2.1)<TOL
    concrete={n:t for n,t in groups.items() if n.startswith(('Seat row ','Support row ','Aisle step ')) or n=='Rear platform'}
    # AABB overlap is exact here only after establishing axis-aligned box corners.
    for name,t in concrete.items():
        a,b=bounds(t);p=t.reshape(-1,3)
        assert np.all(np.logical_or(np.abs(p-a)<TOL,np.abs(p-b)<TOL)),name
    pairs=0
    names=list(concrete)
    for i,n in enumerate(names):
        a,b=bounds(concrete[n])
        for other in names[i+1:]:
            c,d=bounds(concrete[other]);pairs+=1
            overlap=np.minimum(b,d)-np.maximum(a,c)
            assert not np.all(overlap>TOL),(n,other,overlap.tolist())
    # Bounds plus physical support checks do not certify containment, safety or an unobstructed full swept volume.
    return {'rail_posts_sampled':samples,'rear_platform_rays':15,'nonoverlap_concrete_pairs':pairs,'tolerance':TOL,'limitations':'Axis-aligned concrete boxes only; post center samples, not structural certification. Rail-bar overlaps at joins are intentional and not tested as concrete defects.'}

def main():
    path=ROOT/'assets/environment_3d/concrete_sports_bleachers/arquibancada_concreto.glb';groups=collect(path)
    result=audit(groups)
    moved={**groups};name=next(n for n in groups if n.startswith('Side post '));moved[name]=groups[name]+[0,.1,0]
    try:audit(moved)
    except AssertionError:pass
    else:raise AssertionError('Raised post negative control accepted')
    holed={**groups};t=groups['Rear platform'];holed['Rear platform']=t[~np.all(np.abs(t[:,:,1]-2.1)<TOL,axis=1)]
    try:audit(holed)
    except AssertionError:pass
    else:raise AssertionError('Platform without top accepted')
    result.update({'passed':True,'negative_controls_rejected':['raised post','removed platform top'],'model_sha256':v.hashlib.sha256(path.read_bytes()).hexdigest()})
    (OUT/'parent-supports.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k!='rail_posts_sampled'},indent=2))
if __name__=='__main__':main()
