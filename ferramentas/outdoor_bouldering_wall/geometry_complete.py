"""World-transformed indexed GLB contact/SAT/coplanar/ray inspection; offline only."""
from pathlib import Path
import hashlib, importlib.util, json
import numpy as np
ROOT=Path(__file__).resolve().parents[2]; OUT=ROOT/'output/outdoor-bouldering-wall'; T=2e-5

def load(n,p):
    s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
reader=load('wall_reader',ROOT/'ferramentas/rural_livestock_loading_ramp/geometry.py')
c=load('wall_convex',ROOT/'ferramentas/ground_solar_panel_array/qa_convex_coverage.py')
X,Y,Z=np.eye(3)

def guard():
    p=ROOT/'ferramentas/outdoor_bouldering_wall/ownership.json';d=json.loads(p.read_text(encoding='utf8'))
    if d.get('id')!='outdoor_bouldering_wall' or d.get('owner')!='fountain-follow-on-bouldering-wall':raise ValueError('Ownership mismatch')
    if OUT.is_symlink() or OUT.resolve().parent!=(ROOT/'output').resolve():raise ValueError('Unsafe staging')
    return p

def safe_file(n):
    guard();p=OUT/n
    if p.is_symlink() or p.resolve().parent!=OUT.resolve():raise ValueError('Unsafe file')
    return p

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def jobs():
    out=[]
    def add(k,a,b,n,w,h):out.append(dict(kind=k,part=a,support=b,direction=n.tolist(),width_m=w,height_m=h,target_area_m2=w*h,area_budget_m2=2*(w+h)*T))
    for s in ('left','right'):
        add('post_foot','post_'+s,'foot_'+s,Y,.18,.18)
        add('brace_foot','brace_'+s,'foot_'+s,Y,.14,.21)
        # Actual vertical brace end at source y=.14, not its AABB.
        add('brace_post','brace_'+s,'post_'+s,-Z,.14,.24)
    for rail in ('rail_0.45','rail_2.35'):
        for s,n in (('left',X),('right',-X)):add('rail_post_end',rail,'post_'+s,n,.16,.15)
        for i,w in ((0,1.368),(1,1.38)):add('panel_rail_strip','panel_'+str(i),rail,Z,w,.15)
    for i in range(16):
        p=0 if i in (0,1,2,8,9,10,11,15) else 1
        add('hold_panel_full_back','hold_%02d'%i,'panel_'+str(p),Z,2*(.11+.015*(i%3)),2*(.085+.012*(i%4)))
    return out
JOBS=jobs()
EXPECTED=({k+'_'+s for k in ('foot','post','brace') for s in ('left','right')}|{'rail_0.45','rail_2.35','panel_0','panel_1'}|{'hold_%02d'%i for i in range(16)})

def contact(meshes,j):
    a,b=j['part'],j['support'];n=np.array(j['direction'])
    if a not in meshes or b not in meshes:return dict(passed=False,reason='part or support removed')
    try:u,uh=c.face(meshes[a],-n);v,vh=c.face(meshes[b],n)
    except ValueError as e:return dict(passed=False,reason=str(e))
    gap=-uh-vh;axis=np.eye(3)[np.argmin(abs(n))];x=c.unit(np.cross(n,axis));y=np.cross(n,x)
    project=lambda t:np.stack((t@x,t@y),axis=-1)
    ut,vt=project(u),project(v);covered=sum(c.area(c.clip(f,g)) for f in ut for g in vt)
    target,budget=j['target_area_m2'],j['area_budget_m2'];actual=sum(c.area(f) for f in ut);full=j['kind']!='panel_rail_strip'
    ok=abs(gap)<=T and abs(covered-target)<=budget and (not full or abs(actual-target)<=budget)
    return dict(passed=bool(ok),signed_gap_m=float(gap),covered_area_m2=float(covered),target_area_m2=target,residue_m2=max(0.,target-covered),area_budget_m2=budget,part_face_area_m2=float(actual),full_part_face_required=full)

def interface_controls(meshes,j):
    a,b=j['part'],j['support'];n=np.array(j['direction']);ta,tb=meshes[a],meshes[b]
    tan=c.unit(np.cross(n,np.eye(3)[np.argmin(abs(n))]));span=float(np.ptp(ta.reshape(-1,3)@tan)+np.ptp(tb.reshape(-1,3)@tan)+1)
    cases={'removed_support':{k:t for k,t in meshes.items() if k!=b},'separated_2mm':{**meshes,a:ta+n*.002},'buried_2mm':{**meshes,a:ta-n*.002},'lateral_contact_loss':{**meshes,a:ta+tan*span}}
    if j['kind']=='panel_rail_strip':
        mid=tb.reshape(-1,3).mean(0)
        cases['half_height_support']={**meshes,b:tb-.5*((tb-mid)@Y)[...,None]*Y}
        delta=float((tb[:,:,1].min()+tb[:,:,1].max())/2-ta[:,:,1].max())
        cases['partial_panel_contact_loss']={**meshes,a:ta+Y*delta}
        ns=np.cross(tb[:,1]-tb[:,0],tb[:,2]-tb[:,0]);ns/=np.linalg.norm(ns,axis=1)[:,None];choices=[]
        for i in np.where(ns@n>1-1e-6)[0]:
            damaged={**meshes,b:np.delete(tb,int(i),axis=0)};choices.append((contact(damaged,j).get('covered_area_m2',0),damaged))
        cases['contact_face_triangle_removed']=min(choices,key=lambda p:p[0])[1]
    results={}
    for name,m in cases.items():
        r=contact(m,j);ok=not r['passed']
        if name in ('half_height_support','partial_panel_contact_loss'):ok &= 0<r.get('covered_area_m2',0)<j['target_area_m2']-j['area_budget_m2']
        results[name]=dict(rejected=bool(ok),measurement=r)
    return dict(kind=j['kind'],part=a,support=b,cases=results,passed=all(r['rejected'] for r in results.values()))

def ground(meshes):
    records=[]
    for side in ('left','right'):
        name='foot_'+side
        if name not in meshes:return dict(passed=False,reason='missing '+name)
        try:
            f,h=c.face(meshes[name],-Y);area=sum(np.linalg.norm(np.cross(t[1]-t[0],t[2]-t[0]))/2 for t in f)
            ok=abs(h)<=T and abs(area-.18*1.8)<=2*(.18+1.8)*T
            records.append(dict(part=name,bottom_y_m=-h,bottom_area_m2=float(area),passed=bool(ok)))
        except ValueError as e:records.append(dict(part=name,passed=False,reason=str(e)))
    return dict(passed=all(r['passed'] for r in records),feet=records)

def inventory(m):return dict(passed=set(m)==EXPECTED,missing=sorted(EXPECTED-set(m)),extra=sorted(set(m)-EXPECTED))

def rays(meshes):
    all_tri=np.concatenate(list(meshes.values()));result=[]
    for name in sorted(n for n in meshes if n.startswith('hold_')):
        t=meshes[name];mid=t.reshape(-1,3).mean(0);o=np.array([mid[0],mid[1],.6]);n=-Z;length=.6
        hits=c.ray_hits(t,o,n,length);lost=c.ray_hits(t+X*10,o,n,length)==0;allhits=c.ray_hits(all_tri,o,n,length)
        result.append(dict(kind='positive_hold',part=name,origin_m=o.tolist(),direction=n.tolist(),length_m=length,target_hits=hits,assembly_hits=allhits,separated_target_rejected=lost,passed=bool(hits>0 and allhits>0 and lost)))
    for i,x in ((0,-.9),(1,.9)):
        name='panel_'+str(i);o=np.array([x,.4,.6]);n=-Z;length=.65
        hits=c.ray_hits(meshes[name],o,n,length);allhits=c.ray_hits(all_tri,o,n,length)
        result.append(dict(kind='positive_panel',part=name,origin_m=o.tolist(),direction=n.tolist(),length_m=length,target_hits=hits,assembly_hits=allhits,passed=bool(hits>0 and allhits>0)))
    samples=[]
    for x in (-1.,0.,1.):
        for y in (.9,1.4,2.1):samples.append(('rear_open',np.array([x,y,-.25]),-Z,.85))
        for y in (.20,.28):samples.append(('underframe_open',np.array([x,y,.30]),-Z,1.45))
    for region,o,n,length in samples:
        hits=c.ray_hits(all_tri,o,n,length);mid=o+n*length/2;a=c.unit(np.cross(n,X));b=np.cross(n,a);r=.01
        blocker=np.array([[mid+a*r+b*r,mid-a*r+b*r,mid-b*r]])
        blocked=c.ray_hits(np.concatenate((all_tri,blocker)),o,n,length)>0
        result.append(dict(kind=region,origin_m=o.tolist(),direction=n.tolist(),length_m=length,assembly_hits=hits,synthetic_blocker_detected=blocked,passed=bool(hits==0 and blocked)))
    return result

def audit(meshes):
    errors=[];inv=inventory(meshes)
    if not inv['passed']:errors.append('semantic inventory mismatch')
    shapes={};invalid={}
    for name,t in meshes.items():
        try:shapes[name]=c.shape(t)
        except Exception as e:invalid[name]=str(e)
    if invalid:errors.append('invalid/nonclosed/nonconvex meshes')
    overlaps=[];coplanars=[];tested=0;names=sorted(shapes)
    for i,a in enumerate(names):
        for b in names[i+1:]:
            tested+=1;pa,pb=shapes[a][0],shapes[b][0]
            if np.any(np.minimum(pa.max(0),pb.max(0))-np.maximum(pa.min(0),pb.min(0)) < -T):continue
            hit,depth=c.overlap(shapes[a],shapes[b])
            if hit:overlaps.append(dict(a=a,b=b,minimum_sat_depth_m=depth))
            cp=c.coplanar(meshes[a],meshes[b])
            if cp:coplanars.append(dict(a=a,b=b,overlap_areas_m2=cp))
    if overlaps:errors.append('positive convex-volume intersections')
    if coplanars:errors.append('same-facing exterior coplanar overlaps')
    contacts=[];controls=[]
    for j in JOBS:
        r=contact(meshes,j);contacts.append({**j,**r})
        if not r['passed']:errors.append('interface '+j['part']+' / '+j['support'])
        if j['part'] in meshes and j['support'] in meshes:
            nc=interface_controls(meshes,j);controls.append(nc)
            if not nc['passed']:errors.append('negative control '+j['part']+' / '+j['support'])
    g=ground(meshes)
    if not g['passed']:errors.append('absolute foot datum')
    gc={}
    for side in ('left','right'):
        name='foot_'+side
        if name in meshes:
            for label,delta in (('raised_2mm',.002),('buried_2mm',-.002)):gc[name+'_'+label]=not ground({**meshes,name:meshes[name]+Y*delta})['passed']
    for label,delta in (('whole_assembly_raised_2mm',.002),('whole_assembly_buried_2mm',-.002)):gc[label]=not ground({n:t+Y*delta for n,t in meshes.items()})['passed']
    if not gc or not all(gc.values()):errors.append('ground negative control')
    observers=[]
    for name in ('foot_left','hold_00'):
        if name in shapes:
            t=meshes[name];sat=c.overlap(shapes[name],shapes[name])[0];cp=bool(c.coplanar(t,t));sep=not c.overlap(shapes[name],c.shape(t+X*10))[0]
            observers.append(dict(kind='duplicate_convex',part=name,sat_detected=sat,coplanar_detected=cp,separated_rejected=sep,passed=bool(sat and cp and sep)))
    if 'panel_0' in meshes:
        t=meshes['panel_0'];f,_=c.face(t,Z);dup=bool(c.coplanar(t,f[:1]));partial=bool(c.coplanar(t,t+X*.25))
        observers.append(dict(kind='duplicate_and_partial_face',duplicate_face_detected=dup,partial_coplanar_detected=partial,passed=bool(dup and partial)))
        removed={n:t for n,t in meshes.items() if n!='panel_0'};targets=[j for j in JOBS if j['part']=='panel_0' or j['support']=='panel_0']
        rejected=not inventory(removed)['passed'] and all(not contact(removed,j)['passed'] for j in targets)
        observers.append(dict(kind='panel_missing',dependent_interfaces=len(targets),all_dependents_rejected=rejected,passed=bool(rejected)))
    if len(observers)!=4 or not all(o['passed'] for o in observers):errors.append('global observer controls')
    samples=rays(meshes)
    if len(samples)!=33 or not all(r['passed'] for r in samples):errors.append('finite rays or blocker control')
    points=np.concatenate(list(meshes.values())).reshape(-1,3)
    return dict(passed=not errors,errors=errors,inventory=inv,mesh_count=len(meshes),triangle_count=sum(len(t) for t in meshes.values()),world_bounds_m=dict(min=points.min(0).tolist(),max=points.max(0).tolist(),size=np.ptp(points,axis=0).tolist()),convex_count=len(shapes),invalid_shapes=invalid,distinct_component_pairs_reconciled=tested,positive_volume_intersections=overlaps,same_facing_exterior_coplanars=coplanars,interfaces=contacts,interface_negative_controls=controls,ground_datum=g,ground_negative_controls=gc,observer_controls=observers,finite_ray_samples=samples)

def recipe_hashes():
    paths=[Path(__file__),ROOT/'ferramentas/outdoor_bouldering_wall/exported_checks.py',ROOT/'ferramentas/outdoor_bouldering_wall/build.py',guard(),ROOT/'ferramentas/rural_livestock_loading_ramp/geometry.py',ROOT/'ferramentas/fuel_station/validate.py',ROOT/'ferramentas/neighborhood_garage_row/audit_export.py',ROOT/'ferramentas/ground_solar_panel_array/qa_convex_coverage.py',ROOT/'ferramentas/industrial_pipe_rack/geometry.py']
    return {str(p.relative_to(ROOT)):sha(p) for p in paths}

def main():
    path=safe_file('climb_a.glb');target=safe_file('geometry-report.json');hashes=recipe_hashes();h=sha(path)
    result=audit(reader.load_triangles(path))
    if sha(path)!=h or recipe_hashes()!=hashes:raise RuntimeError('Audit inputs changed')
    result.update(model=str(path.resolve()),sha256=h,model_sha256=h,recipe_hashes=hashes,tolerance_m=T,convex_sat_tolerance_m=c.TOL,coplanar_tolerance_m=c.TOL,axes='glTF Y-up; source (x,y,z) -> (x,z,-y)',limitations=['Opposed planned contacts individually enumerated; no components exempted from volume/coplanar checks.','Finite rays only; not exhaustive clearance, engine integration, collision, structural/load/safety or climbing-route certification.','Normal closure/orientation audit is a separate reimport receipt. Source box tests are not export proof.'])
    guard();target.write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf8')
    print(json.dumps(dict(passed=result['passed'],sha256=h,interfaces=len(result['interfaces']),ray_samples=len(result['finite_ray_samples']),errors=result['errors']),indent=2))
    return 0 if result['passed'] else 1
