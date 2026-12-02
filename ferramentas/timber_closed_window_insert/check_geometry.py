"""Original closed opaque window: nominal surfaces, contacts and sampled closure, not engineering."""
from pathlib import Path
import hashlib,importlib.util,itertools,json,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

g=load('closed_window_triangles',ROOT/'ferramentas/rural_fence_stile/geometry_common.py')
old=sys.modules.get('geometry_common');sys.modules['geometry_common']=g
try:common=load('closed_window_contacts',ROOT/'ferramentas/rural_fence_stile/contact_common.py')
finally:
    if old is None:del sys.modules['geometry_common']
    else:sys.modules['geometry_common']=old
flat=load('closed_window_planar',ROOT/'ferramentas/rural_fence_stile/planar_common.py')
clipper=load('closed_window_clipping',ROOT/'ferramentas/boarded_window_insert/check_geometry.py')
EPS=1e-5

def nominal():
    boxes={'jamb_left':([-.71,-.06,.12],[-.59,.06,1.60]),'jamb_right':([.59,-.06,.12],[.71,.06,1.60]),'sill':([-.71,-.06,0],[.71,.06,.12]),'lintel':([-.71,-.06,1.60],[.71,.06,1.72]),'leaf_left':([-.65,-.10,.06],[0,-.06,1.66]),'leaf_right':([0,-.10,.06],[.65,-.06,1.66])}
    for side,(x0,x1) in {'left':(-.63,-.04),'right':(.04,.63)}.items():
        for level,z in (('lower',.36),('upper',1.24)):boxes[f'batten_{side}_{level}']=([x0,-.14,z],[x1,-.10,z+.12])
    return boxes

def relations():
    rows=[('jamb_'+s,part,2,sign,.12*.12) for s in ('left','right') for part,sign in (('sill',-1),('lintel',1))]
    rows += [('leaf_'+s,'jamb_'+s,1,1,.06*1.48) for s in ('left','right')]
    rows += [('leaf_'+s,part,1,1,.65*.06) for s in ('left','right') for part in ('sill','lintel')]
    rows += [(f'batten_{s}_{level}','leaf_'+s,1,1,.59*.12) for s in ('left','right') for level in ('lower','upper')]
    rows.append(('leaf_left','leaf_right',0,1,.04*1.60))
    return rows

def patch(a,b,plane,bounds,sat):
    x0,x1,z0,z1=bounds;boundary=[np.array(p) for p in ((x0,z0),(x1,z0),(x1,z1),(x0,z1))]
    def faces(mesh,sign):
        if not len(mesh):return []
        normals=sat.data(mesh)[1]
        return [t[:,[0,2]] for t,n in zip(mesh,normals) if n[1]*sign>1-1e-6 and np.max(abs(t[:,1]-plane))<=EPS]
    aa=[clipper.clip(list(t),boundary) for t in faces(a,1)];aa=[p for p in aa if clipper.area(p)>1e-12]
    bb=[clipper.clip(list(t),boundary) for t in faces(b,-1)];bb=[p for p in bb if clipper.area(p)>1e-12]
    required=(x1-x0)*(z1-z0);tol=2*((x1-x0)+(z1-z0))*EPS
    own=sum(clipper.area(p) for p in aa);support=sum(clipper.area(p) for p in bb);covered=sum(clipper.area(clipper.clip(p,q)) for p in aa for q in bb)
    good=all(abs(v-required)<=tol for v in (own,support,covered))
    return {'passed':bool(good),'nominal_area_m2':required,'required_area_m2':required,'piece_patch_area_m2':own,'support_patch_area_m2':support,'covered_area_m2':covered,'area_tolerance_m2':tol,'nominal_patch_xz':[p.tolist() for p in boundary],'axis':1,'sign':1,'plane':plane,'scope':'Independent fixed leaf/frame mounting patch, not full-width frame support'}

def interface(a,b,axis,sign,target,by,sat):
    if a not in by or b not in by:return {'passed':False}
    if a.startswith('leaf_') and not b.startswith('leaf_'):
        left=a=='leaf_left';x0,x1=(-.65,0) if left else (0,.65)
        if b.startswith('jamb_'):
            x0,x1=(-.65,-.59) if left else (.59,.65);z0,z1=.12,1.60
        elif b=='sill':z0,z1=.06,.12
        else:z0,z1=1.60,1.66
        return patch(by[a],by[b],-.06,(x0,x1,z0,z1),sat)
    p=flat.coverage(by[a],by[b],axis,sign,sat);p['nominal_area_m2']=target;tol=p.get('area_tolerance_m2',0)
    p['passed']=p['passed'] and abs(p['required_area_m2']-target)<=tol and abs(p['covered_area_m2']-target)<=tol
    return p

def leaf_rays(faces):
    rows=[]
    for x,z in itertools.product((-.50,-.35,-.16,.16,.35,.50),(.22,.67,.85,1.10,1.50)):
        hits=g.heights(faces[:,:,[0,2,1]],x,z);good=any(abs(y+.06)<=EPS for y in hits) and any(abs(y+.10)<=EPS for y in hits)
        rows.append({'x':x,'z':z,'passed':bool(good)})
    return rows

def batten_rays(faces):
    rows=[]
    for x,z in itertools.product((-.50,-.30,-.10,.10,.30,.50),(.42,1.30)):
        hits=g.heights(faces[:,:,[0,2,1]],x,z);good=any(abs(y+.14)<=EPS for y in hits)
        rows.append({'x':x,'z':z,'passed':bool(good)})
    return rows

def inspect(nodes):
    by=dict(nodes);errors=[];sat=common.helper();expected=nominal()
    if len(nodes)!=10 or set(by)!=set(expected):return {'passed':False,'errors':['Expected exact four-frame/two-leaf/four-batten inventory'],'interfaces':[]}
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
    faces=np.concatenate([f for _,f in nodes]);closed=leaf_rays(faces);battens=batten_rays(faces)
    if not all(row['passed'] for row in closed):errors.append('Opaque two-leaf closure missing')
    if not all(row['passed'] for row in battens):errors.append('Required batten face missing')
    return {'passed':not errors,'errors':errors,'shells':shells,'boxes':boxes,'interfaces':interfaces,'datum':datum,'leaf_rays':closed,'batten_rays':battens,'pairwise':pairs,'tolerance_m':EPS,'limitations':['Static closed opaque two-leaf timber window/shutter, no glass/operable hardware/barricade.','Each leaf overlaps three independent fixed frame patches; center seam contact does not prove joinery/weather seal/security.','Finite rays and authoring datum do not certify wall installation/engineering/load/safety/collision/Godot integration.']}

def controls(nodes):
    by=dict(nodes);sat=common.helper();empty=np.empty((0,3,3));mut=[]
    if set(by)!=set(nominal()):return {'passed':False,'errors':['Inventory mismatch: controls not run'],'interfaces':[]}
    for a,b,axis,sign,target in relations():
        d=np.zeros(3);d[axis]=sign*.002;l=np.zeros(3);l[(axis+1)%3]=4;row={'node':a,'support':b}
        for key,value in (('removed',empty),('separated',by[b]+d),('penetrated',by[b]-d),('lateral_loss',by[b]+l)):
            changed=dict(by);changed[b]=value;row[key]=not interface(a,b,axis,sign,target,changed,sat)['passed']
        mut.append(row)
    duplicate=sat.inspect(nodes+[('synthetic_duplicate',by['leaf_left'].copy())])
    global_checks={'raised_all':not inspect([(n,f+[0,0,.002]) for n,f in nodes])['passed'],'buried_all':not inspect([(n,f-[0,0,.002]) for n,f in nodes])['passed'],'missing_sill':not inspect([(n,f) for n,f in nodes if n!='sill'])['passed'],'duplicate':not duplicate['passed'] and bool(duplicate['same_facing_coplanar_overlaps']),'left_leaf_removed':any(not r['passed'] for r in leaf_rays(np.concatenate([f for n,f in nodes if n!='leaf_left']))),'right_leaf_removed':any(not r['passed'] for r in leaf_rays(np.concatenate([f for n,f in nodes if n!='leaf_right']))),'sat_controls':sat.controls()==8}
    return {'passed':all(all(row[k] for k in ('removed','separated','penetrated','lateral_loss')) for row in mut) and all(global_checks.values()),'interfaces':mut,'global':global_checks}

def main():
    path=Path(sys.argv[1]);nodes=g.collect(path);r=inspect(nodes);r['negative_controls']=controls(nodes);r['passed']=r['passed'] and r['negative_controls']['passed'];r['sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
    print(json.dumps(r,allow_nan=False,default=lambda v:v.item() if isinstance(v,np.generic) else (_ for _ in ()).throw(TypeError(type(v).__name__))))
    return 0 if r['passed'] else 1
if __name__=='__main__':sys.exit(main())
