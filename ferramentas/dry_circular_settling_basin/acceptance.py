"""Read-only convex/planar acceptance of the dry circular settling basin, source Z-up metres.
A specification independent of the authoring recipe fixes surfaces and contact patches.
CLI requires explicit owned model and exclusive report path; does not publish models.
"""
from pathlib import Path
import argparse, hashlib, importlib.util, itertools, json, sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/'ferramentas/dry_circular_settling_basin'
OUT=ROOT/'output/dry-circular-settling-basin'
T=2e-5

def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
reader=module('lighthouse_actual_reader',ROOT/'ferramentas/small_concrete_casemate/audit.py')
c=module('lighthouse_convex',ROOT/'ferramentas/ground_solar_panel_array/qa_convex_coverage.py')

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def encode(x):
    if isinstance(x,np.generic):return x.item()
    if isinstance(x,np.ndarray):return x.tolist()
    raise TypeError(type(x).__name__)
def guard():
    d=json.loads((SOURCE/'ownership.json').read_text(encoding='utf8'))
    if (d.get('id'),d.get('owner'))!=('dry_circular_settling_basin','fountain-follow-on-settling-basin'):raise ValueError('Foreign ownership')
    return d

def triangles(vertices,faces):
    v=np.asarray(vertices,float);rows=[];center=v.mean(0)
    for f in faces:
        p=v[f]
        for i in range(1,len(f)-1):
            t=np.array([p[0],p[i],p[i+1]])
            if np.dot(np.cross(t[1]-t[0],t[2]-t[0]),t.mean(0)-center)<0:t=t[[0,2,1]]
            rows.append(t)
    return np.asarray(rows)

def box(lo,hi):
    x,y,z=lo;X,Y,Z=hi
    return triangles([[x,y,z],[X,y,z],[X,Y,z],[x,Y,z],[x,y,Z],[X,y,Z],[X,Y,Z],[x,Y,Z]],[[0,3,2,1],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]])

def project(t,n):
    x=c.unit(np.cross(n,np.eye(3)[np.argmin(abs(n))]));y=np.cross(n,x)
    return np.stack((t@x,t@y),axis=-1)
def unique_normals(t):
    rows=[]
    for tri in t:
        n=c.unit(np.cross(tri[1]-tri[0],tri[2]-tri[0]))
        if n is not None and not any(n@k>1-1e-8 for k in rows):rows.append(n)
    return rows

def patch(a,b,n):
    u,uh=c.face(a,-n);v,vh=c.face(b,n)
    ps=[c.clip(f,g) for f in project(u,n) for g in project(v,n)]
    ps=[p for p in ps if c.area(p)>1e-12]
    return ps,-uh-vh,-uh,vh,u,v

def nominal_jobs(nominal):
    jobs=[]
    for a,b in itertools.combinations(sorted(nominal),2):
        for n in unique_normals(nominal[b]):
            try:ps,gap,plane,_,_,_=patch(nominal[a],nominal[b],n)
            except ValueError:continue
            area=sum(c.area(p) for p in ps)
            if abs(gap)>1e-9 or area<1e-9:continue
            perimeter=sum(sum(np.linalg.norm(x-y) for x,y in zip(p,np.roll(p,-1,axis=0))) for p in ps)
            jobs.append(dict(part=a,support=b,normal=n,plane=plane,patches=ps,area=area,budget=perimeter*T))
    return jobs

def contact(m,j):
    try:
        ps,gap,ap,bp,u,v=patch(m[j['part']],m[j['support']],j['normal'])
        area=sum(c.area(p) for p in ps)
        ac=sum(c.area(c.clip(p,f)) for p in j['patches'] for f in project(u,j['normal']))
        bc=sum(c.area(c.clip(p,f)) for p in j['patches'] for f in project(v,j['normal']))
        ok=abs(gap)<=T and abs(ap-j['plane'])<=T and abs(bp-j['plane'])<=T and all(abs(x-j['area'])<=j['budget'] for x in (area,ac,bc))
        return dict(passed=bool(ok),gap_m=gap,covered_m2=area,part_fixed_patch_m2=ac,support_fixed_patch_m2=bc,required_m2=j['area'],budget_m2=j['budget'])
    except (ValueError,KeyError) as e:return dict(passed=False,error=str(e))

def surface_proof(actual,expected):
    # Same corners + closed convex shell + coverage of every prescribed planar face.
    p=np.unique(actual.reshape(-1,3),axis=0);q=np.unique(expected.reshape(-1,3),axis=0)
    delta=max(np.min(np.linalg.norm(p[:,None]-q[None,:],axis=2),axis=1).max(),np.min(np.linalg.norm(q[:,None]-p[None,:],axis=2),axis=1).max())
    c.shape(actual)
    center=p.mean(0)
    outward=all(np.dot(np.cross(t[1]-t[0],t[2]-t[0]),t.mean(0)-center)>1e-12 for t in actual)
    faces=[]
    for n in unique_normals(expected):
        f,h=c.face(expected,n)
        try:g,k=c.face(actual,n)
        except ValueError:return dict(passed=False,error='nominal planar face missing')
        target=sum(c.area(t) for t in project(f,n));budget=T*sum(np.linalg.norm(a-b) for t in f for a,b in zip(t,np.roll(t,-1,axis=0)))
        coverage=sum(c.area(c.clip(a,b)) for a in project(f,n) for b in project(g,n))
        actual_area=sum(c.area(t) for t in project(g,n))
        faces.append(abs(h-k)<=T and abs(target-coverage)<=budget and abs(target-actual_area)<=budget)
    return dict(passed=bool(delta<=T and outward and all(faces)),max_corner_deviation_m=delta,outward=outward,nominal_faces=len(faces))

def interface_controls(m,j):
    a,b,n=j['part'],j['support'],j['normal'];t=m[a]
    tan=c.unit(np.cross(n,np.eye(3)[np.argmin(abs(n))]));distance=np.ptp(m[a].reshape(-1,3)@tan)+np.ptp(m[b].reshape(-1,3)@tan)+1
    cases={'support_removed':{k:v for k,v in m.items() if k!=b},'separated_2mm':{**m,a:t+n*.002},'embedded_2mm':{**m,a:t-n*.002},'lateral_loss':{**m,a:t+tan*distance}}
    results={k:not contact(mm,j)['passed'] for k,mm in cases.items()}
    # Contraction preserves the mounting planes but shrinks their fixed nominal coverage.
    center=np.concatenate(list(j['patches'])).mean(0)
    x=c.unit(np.cross(n,np.eye(3)[np.argmin(abs(n))]));y=np.cross(n,x);p=x*center[0]+y*center[1]+n*j['plane']
    shrink=lambda tt:tt-.5*((tt-p)-np.einsum('...i,i->...',tt-p,n)[...,None]*n)
    sm=contact({**m,a:shrink(m[a]),b:shrink(m[b])},j)
    results['positive_partial_fixed_patch_loss']=not sm['passed'] and 0<sm.get('covered_m2',0)<j['area']-j['budget']
    removals=[]
    for name in (a,b):
        for i in range(len(m[name])):
            r=contact({**m,name:np.delete(m[name],i,axis=0)},j)
            loss=j['area']-r.get('covered_m2',0)
            if loss>j['budget']:removals.append(dict(part=name,triangle=i,lost_m2=loss,rejected=not r['passed']))
    return dict(passed=bool(all(results.values()) and {r['part'] for r in removals}=={a,b} and all(r['rejected'] for r in removals)),cases=results,contributing_triangle_removals=removals)

def clearance(m,volumes):
    shapes={k:c.shape(t) for k,t in m.items()};rows=[]
    for v in volumes:
        t=box(v['min'],v['max']);s=c.shape(t)
        blockers=[k for k,p in shapes.items() if c.overlap(p,s)[0]]
        mid=(np.array(v['min'])+v['max'])/2;r=np.minimum((np.array(v['max'])-v['min'])/5,.01)
        real_blocker=box(mid-r,mid+r)
        blocked=any(c.overlap(p,s)[0] for p in [*shapes.values(),c.shape(real_blocker)])
        off=real_blocker+np.array([20,0,0]);clear_again=not any(c.overlap(p,s)[0] for p in [*shapes.values(),c.shape(off)])
        rows.append(dict(volume=v,intersecting_parts=blockers,blocker_detected=blocked,removed_blocker_green=clear_again,passed=not blockers and blocked and clear_again))
    return rows

def evaluate(model,spec):
    data,parts,mirrored=reader.load(model)
    m={k:v[0][:,:,[0,2,1]]*np.array([1,-1,1]) for k,v in parts.items()}
    nominal={k:triangles(v['vertices'],v['faces']) for k,v in spec['parts'].items()}
    errors=[];proofs={};shapes={}
    if set(m)!=set(nominal):errors.append('semantic parts mismatch')
    for k,t in m.items():
        try:proofs[k]=surface_proof(t,nominal[k]);shapes[k]=c.shape(t)
        except Exception as e:proofs[k]=dict(passed=False,error=str(e))
    if not proofs or not all(p['passed'] for p in proofs.values()):errors.append('nominal convex surface proof')
    normals={k:reader.normal_stats(*v) for k,v in parts.items()}
    if mirrored or not all(v['passed'] for v in normals.values()):errors.append('normals or mirrored transforms')
    overlap=[];cp=[];pairs=0
    for a,b in itertools.combinations(sorted(shapes),2):
        pairs+=1
        if c.overlap(shapes[a],shapes[b])[0]:overlap.append([a,b])
        # Existing clipping uses perimeter-scaled FLOAT tolerance, not an arbitrary area exemption.
        hits=c.coplanar(m[a],m[b])
        if hits:cp.append(dict(parts=[a,b],areas_m2=hits))
    if overlap:errors.append('positive volume intersections')
    if cp:errors.append('same-facing exterior coplanar overlap')
    jobs=nominal_jobs(nominal);interfaces=[];controls=[]
    reached=set(spec['ground_parts'])
    edges=[]
    for j in jobs:
        r=contact(m,j);interfaces.append(dict(part=j['part'],support=j['support'],normal=j['normal'],**r))
        if r['passed']:edges.append((j['part'],j['support']))
        controls.append(interface_controls(m,j)) if j['part'] in m and j['support'] in m else controls.append(dict(passed=False))
    if not jobs or not all(r['passed'] for r in interfaces):errors.append('nominal mating interfaces')
    if not all(r['passed'] for r in controls):errors.append('interface negative controls')
    required={frozenset((r['part'],r['support'])) for r in spec['required_interfaces']}
    actual={frozenset((r['part'],r['support'])) for r in jobs}
    if not required or not required<=actual:errors.append('required supporting interfaces absent from specification geometry')
    while True:
        nr=reached|{a for a,b in edges if b in reached}|{b for a,b in edges if a in reached}
        if nr==reached:break
        reached=nr
    if reached!=set(m):errors.append('no area-contact path to ground: '+str(sorted(set(m)-reached)))
    ground={}
    for name in spec['ground_parts']:
        t=m[name];f,h=c.face(t,np.array([0,0,-1.]));area=sum(np.linalg.norm(np.cross(tri[1]-tri[0],tri[2]-tri[0]))/2 for tri in f)
        ground[name]=dict(z_m=-h,area_m2=area,passed=abs(h)<=T and area>T,raised_red=abs(h-.002)>T,buried_red=abs(h+.002)>T)
    if not ground or not all(r['passed'] and r['raised_red'] and r['buried_red'] for r in ground.values()):errors.append('absolute ground datum')
    volumes=clearance(m,spec['opening_volumes'])
    if not volumes or not all(v['passed'] for v in volumes):errors.append('Prescribed dry open-basin cavity subvolumes')
    directional=[]
    for req in spec['required_interfaces']:
        n=np.asarray(req['normal'],float);ok=False
        for j in jobs:
            aligned=j['part']==req['part'] and j['support']==req['support'] and n@j['normal']>1-1e-6
            reverse=j['part']==req['support'] and j['support']==req['part'] and -n@j['normal']>1-1e-6
            if aligned or reverse:
                ok=contact(m,j)['passed'];break
        directional.append(dict(**req,passed=bool(ok)))
    if not directional or not all(v['passed'] for v in directional):errors.append('Directional required supporting interfaces')
    if len(m)!=19:errors.append('Expected floor + sixteen wall segments + central support + beam')
    def grounded(mm):return all(abs(float(mm[k][:,:,2].min()))<=T for k in spec['ground_parts'])
    datum_controls={label:not grounded({k:t+np.array([0,0,d]) for k,t in m.items()}) for label,d in [('whole_raised_2mm',.002),('whole_buried_2mm',-.002)]}
    if not all(datum_controls.values()):errors.append('Whole assembly datum controls')
    observer={}
    for k in list(shapes)[:2]:
        t=m[k];observer[k]=dict(duplicate_sat=c.overlap(shapes[k],shapes[k])[0],duplicate_coplanar=bool(c.coplanar(t,t)),separated_green=not c.overlap(shapes[k],c.shape(t+np.array([20,0,0])))[0],inverted_outward_red=not surface_proof(t[:,[0,2,1]],nominal[k])['passed'])
    if not observer or not all(all(v.values()) for v in observer.values()):errors.append('observer controls')
    pts=np.concatenate(list(m.values())).reshape(-1,3)
    return dict(passed=not errors,errors=errors,sha256=hashlib.sha256(data).hexdigest(),meshes=len(m),triangles=sum(map(len,m.values())),bounds_z_up=[pts.min(0),pts.max(0)],nominal_surface_proofs=proofs,normals=normals,distinct_pairs=pairs,volume_overlaps=overlap,exterior_coplanar=cp,interfaces=interfaces,interface_controls=controls,ground=ground,opening_volumes=volumes,ground_reachable=sorted(reached),directional_supports=directional,whole_assembly_ground_controls=datum_controls,observer_controls=observer,limitations=['Dry open polygonal basin; narrow visual beam is not a certified accessible walkway.','Complete convex nominal surfaces and planar contacts plus specified conservative cavity subvolumes; no hydraulics, loads, treatment process, collision or engine acceptance.','Independent nominal dimensions are revisable artistic proposals; human appearance approval remains pending.'])

def dependencies():
    paths=[SOURCE/'acceptance.py',ROOT/'ferramentas/small_concrete_casemate/audit.py',SOURCE/'specification.json',SOURCE/'ownership.json',ROOT/'ferramentas/ground_solar_panel_array/qa_convex_coverage.py',ROOT/'ferramentas/industrial_pipe_rack/geometry.py',ROOT/'ferramentas/rural_livestock_loading_ramp/geometry.py']
    return {p.relative_to(ROOT).as_posix():sha(p) for p in paths}

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--model',required=True,type=Path);ap.add_argument('--report',required=True,type=Path);args=ap.parse_args()
    claim=guard();model=args.model.resolve();report=args.report.resolve()
    for p in (model,report):
        if not p.is_relative_to(OUT.resolve()) or p.is_symlink():raise ValueError('Outside owned staging')
    if report.exists():raise FileExistsError(report)
    before=dependencies();h=sha(model);spec=json.loads((SOURCE/'specification.json').read_text(encoding='utf8'))
    result=evaluate(model,spec)
    assert dependencies()==before and sha(model)==h and guard()==claim,'Inputs changed'
    result.update(dependencies=before,tolerance_m=T,sat_tolerance_m=c.TOL)
    with report.open('x',encoding='utf8') as f:json.dump(result,f,indent=2,allow_nan=False,default=encode)
    reread=json.loads(report.read_text(encoding='utf8'));assert isinstance(reread['passed'],bool) and reread['sha256']==h
    print(json.dumps({k:result[k] for k in ('passed','errors','sha256','meshes','triangles')},default=encode));return 0 if result['passed'] else 1
if __name__=='__main__':sys.exit(main())