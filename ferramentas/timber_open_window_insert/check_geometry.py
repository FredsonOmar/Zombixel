"""Static folded-open window: nominal boxes, real contacts and clear aperture, not engineering."""
from pathlib import Path
import hashlib,importlib.util,itertools,json,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

g=load('open_window_triangles',ROOT/'ferramentas/rural_fence_stile/geometry_common.py')
old=sys.modules.get('geometry_common');sys.modules['geometry_common']=g
try:common=load('open_window_contacts',ROOT/'ferramentas/rural_fence_stile/contact_common.py')
finally:
    if old is None:del sys.modules['geometry_common']
    else:sys.modules['geometry_common']=old
flat=load('open_window_planar',ROOT/'ferramentas/rural_fence_stile/planar_common.py')
EPS=1e-5

def nominal():
    boxes={'jamb_left':([-.71,-.06,.12],[-.59,.06,1.60]),'jamb_right':([.59,-.06,.12],[.71,.06,1.60]),'sill':([-.71,-.06,0],[.71,.06,.12]),'lintel':([-.71,-.06,1.60],[.71,.06,1.72]),'leaf_left':([-1.30,-.18,.06],[-.65,-.14,1.66]),'leaf_right':([.65,-.18,.06],[1.30,-.14,1.66])}
    for side,(x0,x1) in {'left':(-1.26,-.67),'right':(.67,1.26)}.items():
        for level,z in (('lower',.36),('upper',1.24)):boxes[f'batten_{side}_{level}']=([x0,-.14,z],[x1,-.10,z+.12])
    for side,(x0,x1) in {'left':(-.71,-.65),'right':(.65,.71)}.items():
        for level,z in (('lower',.62),('upper',1.00)):boxes[f'mount_{side}_{level}']=([x0,-.14,z],[x1,-.06,z+.12])
    return boxes

def relations():
    rows=[('jamb_'+s,part,2,sign,.12*.12) for s in ('left','right') for part,sign in (('sill',-1),('lintel',1))]
    for s in ('left','right'):
        for level in ('lower','upper'):
            spacer=f'mount_{s}_{level}'
            rows.extend(((spacer,'jamb_'+s,1,1,.06*.12),(spacer,'leaf_'+s,1,-1,.06*.12),(f'batten_{s}_{level}','leaf_'+s,1,-1,.59*.12)))
    return rows

def interface(a,b,axis,sign,target,by,sat):
    if a not in by or b not in by:return {'passed':False}
    p=flat.coverage(by[a],by[b],axis,sign,sat);p['nominal_area_m2']=target;tol=p.get('area_tolerance_m2',0)
    p['passed']=p['passed'] and abs(p['required_area_m2']-target)<=tol and abs(p['covered_area_m2']-target)<=tol
    return p

def box(lo,hi):
    v=np.array(list(itertools.product(*zip(lo,hi))));idx=[[0,1,3],[0,3,2],[4,6,7],[4,7,5],[0,4,5],[0,5,1],[2,3,7],[2,7,6],[0,2,6],[0,6,4],[1,5,7],[1,7,3]]
    return v[idx]

def aperture_volume(nodes,sat):
    lo=[-.59,-.24,.12];hi=[.59,.12,1.60];probe=box(lo,hi)
    blockers=[name for name,f in nodes if sat.positive_volume(probe,f)]
    return {'passed':not blockers,'blockers':blockers,'min':lo,'max':hi,'tolerance_m':EPS,'scope':'Convex actual-piece intersection against entire declared aperture prism, not pedestrian clearance/engine collision'}

def aperture_rays(faces):
    rows=[]
    for x,z in itertools.product((-.45,-.225,0,.225,.45),(.25,.55,.85,1.15,1.45)):
        hits=g.heights(faces[:,:,[0,2,1]],x,z);good=not any(-.24-EPS<=y<=.12+EPS for y in hits)
        rows.append({'x':x,'z':z,'passed':bool(good)})
    return rows

def leaf_rays(faces):
    rows=[]
    for x,z in itertools.product((-1.15,-.90,.90,1.15),(.22,.55,.85,1.16,1.53)):
        hits=g.heights(faces[:,:,[0,2,1]],x,z);good=any(abs(y+.18)<=EPS for y in hits) and any(abs(y+.14)<=EPS for y in hits)
        rows.append({'x':x,'z':z,'passed':bool(good)})
    return rows

def batten_rays(faces):
    rows=[]
    for x,z in itertools.product((-1.10,-.80,.80,1.10),(.42,1.30)):
        hits=g.heights(faces[:,:,[0,2,1]],x,z);good=any(abs(y+.10)<=EPS for y in hits)
        rows.append({'x':x,'z':z,'passed':bool(good)})
    return rows

def inspect(nodes):
    by=dict(nodes);errors=[];sat=common.helper();expected=nominal()
    if len(nodes)!=14 or set(by)!=set(expected):return {'passed':False,'errors':['Expected exact four-frame/two-open-leaf/four-batten/four-spacer inventory'],'interfaces':[]}
    shells=[];boxes=[]
    for name,f in nodes:
        bad,volume=common.shell(f);sat.data(f);shells.append({'node':name,'bad_edges':bad,'volume':volume})
        if bad or volume<=1e-10:errors.append('Invalid closed oriented box '+name)
        lo,hi=expected[name];p=np.unique(f.reshape(-1,3),axis=0);corners=np.array(list(itertools.product(*zip(lo,hi))))
        good=len(p)==8 and np.all(np.min(np.linalg.norm(corners[:,None,:]-p[None,:,:],axis=2),axis=1)<EPS) and len(f)==12
        boxes.append({'node':name,'passed':bool(good),'nominal_min':lo,'nominal_max':hi})
        if not good:errors.append('Nominal complete-box geometry differs '+name)
    pairs=sat.inspect(nodes)
    if not pairs['passed']:errors.append('Positive volume or same-facing exterior overlap')
    interfaces=[]
    for a,b,axis,sign,target in relations():
        p=interface(a,b,axis,sign,target,by,sat);interfaces.append(dict(node=a,support=b,**p))
        if not p['passed']:errors.append('Incomplete supported face '+a+' -> '+b)
    datum=[];f=by['sill'];lo=f.min(axis=(0,1));hi=f.max(axis=(0,1))
    for x,y in itertools.product((lo[0],hi[0]),(lo[1],hi[1])):
        hits=g.heights(f,float(x),float(y));z=float(min(hits)) if len(hits) else None;datum.append({'piece':'sill','z':z})
        if z is None or abs(z)>EPS:errors.append('Wrong authoring datum')
    faces=np.concatenate([f for _,f in nodes]);opening=aperture_rays(faces);leaves=leaf_rays(faces);battens=batten_rays(faces);volume=aperture_volume(nodes,sat)
    if not volume['passed'] or not all(r['passed'] for r in opening):errors.append('Declared through-aperture blocked')
    if not all(r['passed'] for r in leaves):errors.append('Open side-leaf face missing')
    if not all(r['passed'] for r in battens):errors.append('Required rear batten face missing')
    return {'passed':not errors,'errors':errors,'shells':shells,'boxes':boxes,'interfaces':interfaces,'datum':datum,'aperture_volume':volume,'aperture_rays':opening,'leaf_rays':leaves,'batten_rays':battens,'pairwise':pairs,'tolerance_m':EPS,'limitations':['One static folded-open timber window state: no glass/backing/central leaves/working hinges.','Four simplified dark mounting blocks connect frame and side leaves; pose does not prove mechanism or valid motion path.','Whole declared aperture prism checked against convex exported pieces; sampled rays remain separate evidence, not pedestrian/collision/accessibility/engineering certification.','Authoring datum is not wall installation or freestanding support; human aesthetics/Godot/load/security/weather/fit/integration pending.']}

def controls(nodes):
    by=dict(nodes);sat=common.helper();empty=np.empty((0,3,3));mut=[]
    if set(by)!=set(nominal()):return {'passed':False,'errors':['Inventory mismatch: controls not run'],'interfaces':[]}
    for a,b,axis,sign,target in relations():
        d=np.zeros(3);d[axis]=sign*.002;l=np.zeros(3);l[(axis+1)%3]=4;row={'node':a,'support':b}
        for key,value in (('removed',empty),('separated',by[b]+d),('penetrated',by[b]-d),('lateral_loss',by[b]+l)):
            changed=dict(by);changed[b]=value;row[key]=not interface(a,b,axis,sign,target,changed,sat)['passed']
        mut.append(row)
    duplicate=sat.inspect(nodes+[('synthetic_duplicate',by['leaf_left'].copy())]);block=('synthetic_blocker',box([-.50,-.12,.20],[.50,-.08,1.50]));small=('off_ray_blocker',box([.07,-.12,.35],[.09,-.08,.37]))
    global_checks={'raised_all':not inspect([(n,f+[0,0,.002]) for n,f in nodes])['passed'],'buried_all':not inspect([(n,f-[0,0,.002]) for n,f in nodes])['passed'],'missing_sill':not inspect([(n,f) for n,f in nodes if n!='sill'])['passed'],'duplicate':not duplicate['passed'] and bool(duplicate['same_facing_coplanar_overlaps']),'aperture_blocker':not aperture_volume(nodes+[block],sat)['passed'] and any(not r['passed'] for r in aperture_rays(np.concatenate([f for _,f in nodes+[block]]))),'off_ray_blocker':not aperture_volume(nodes+[small],sat)['passed'] and all(r['passed'] for r in aperture_rays(np.concatenate([f for _,f in nodes+[small]]))),'aperture_blocker_removed':aperture_volume(nodes,sat)['passed'],'sat_controls':sat.controls()==8}
    return {'passed':all(all(row[k] for k in ('removed','separated','penetrated','lateral_loss')) for row in mut) and all(global_checks.values()),'interfaces':mut,'global':global_checks}

def main():
    path=Path(sys.argv[1]);nodes=g.collect(path);r=inspect(nodes);r['negative_controls']=controls(nodes);r['passed']=r['passed'] and r['negative_controls']['passed'];r['sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
    print(json.dumps(r,allow_nan=False,default=lambda v:v.item() if isinstance(v,np.generic) else (_ for _ in ()).throw(TypeError(type(v).__name__))))
    return 0 if r['passed'] else 1
if __name__=='__main__':sys.exit(main())
