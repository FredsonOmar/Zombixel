"""Independent nominal geometry, planar contacts and true handle clearance for a fictional prop."""
from pathlib import Path
import hashlib,importlib.util,itertools,json,math,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

g=load('container_triangles',ROOT/'ferramentas/rural_fence_stile/geometry_common.py')
old=sys.modules.get('geometry_common');sys.modules['geometry_common']=g
try:common=load('container_contacts',ROOT/'ferramentas/rural_fence_stile/contact_common.py')
finally:
    if old is None:del sys.modules['geometry_common']
    else:sys.modules['geometry_common']=old
flat=load('container_planar',ROOT/'ferramentas/rural_fence_stile/planar_common.py')
EPS=1e-5
FOOT=[(-.135,-.11),(.135,-.11),(.16,-.085),(.16,.085),(.135,.11),(-.135,.11),(-.16,.085),(-.16,-.085)]

def nominal():
    shapes={'body':(np.array([(x,y,z) for z in (0,.42) for x,y in FOOT]),28)}
    for name,lo,hi in (('handle_left',[-.0825,-.018,.42],[-.0575,.018,.49]),('handle_right',[.0575,-.018,.42],[.0825,.018,.49]),('handle_bridge',[-.0825,-.018,.49],[.0825,.018,.515])):
        shapes[name]=(np.array(list(itertools.product(*zip(lo,hi)))),12)
    for name,r,z0,z1 in (('neck',.035,.42,.445),('lid',.039,.445,.465)):
        shapes[name]=(np.array([(.10+r*math.cos(a),-.065+r*math.sin(a),z) for z in (z0,z1) for a in np.arange(32)*2*math.pi/32]),124)
    return shapes

def shape(name,faces):
    expected,count=nominal()[name];p=np.unique(faces.reshape(-1,3),axis=0)
    good=len(p)==len(expected) and len(faces)==count and np.all(np.min(np.linalg.norm(expected[:,None,:]-p[None,:,:],axis=2),axis=1)<EPS)
    return {'node':name,'passed':bool(good),'vertices':len(p),'expected_vertices':len(expected),'triangles':len(faces),'expected_triangles':count}

def relations():
    disk=.5*32*.035**2*math.sin(2*math.pi/32)
    return [(name,'body',2,-1,.025*.036) for name in ('handle_left','handle_right')]+[(name,'handle_bridge',2,1,.025*.036) for name in ('handle_left','handle_right')]+[('neck','body',2,-1,disk),('neck','lid',2,1,disk)]

def interface(a,b,axis,sign,target,by,sat):
    if a not in by or b not in by:return {'passed':False}
    p=flat.coverage(by[a],by[b],axis,sign,sat);p['nominal_area_m2']=target;tol=p.get('area_tolerance_m2',0)
    p['passed']=p['passed'] and abs(p['required_area_m2']-target)<=tol and abs(p['covered_area_m2']-target)<=tol
    return p

def box(lo,hi):
    v=np.array(list(itertools.product(*zip(lo,hi))));idx=[[0,1,3],[0,3,2],[4,6,7],[4,7,5],[0,4,5],[0,5,1],[2,3,7],[2,7,6],[0,2,6],[0,6,4],[1,5,7],[1,7,3]]
    return v[idx]

def opening_volume(nodes,sat):
    lo=[-.0575,-.018,.42];hi=[.0575,.018,.49];probe=box(lo,hi)
    blockers=[name for name,f in nodes if sat.positive_volume(probe,f)]
    return {'passed':not blockers,'blockers':blockers,'min':lo,'max':hi,'tolerance_m':EPS,'scope':'Whole declared handle clearance prism against convex exported parts; not ergonomics/load certification'}

def opening_rays(faces):
    rows=[]
    for x,z in itertools.product((-.045,-.0225,0,.0225,.045),(.432,.444,.455,.466,.478)):
        hits=g.heights(faces[:,:,[0,2,1]],x,z);rows.append({'x':x,'z':z,'passed':not any(-.018-EPS<=y<=.018+EPS for y in hits)})
    return rows

def inspect(nodes):
    by=dict(nodes);sat=common.helper();errors=[]
    if len(nodes)!=6 or set(by)!=set(nominal()):return {'passed':False,'errors':['Expected exact body/two-handle-post/bridge/neck/lid inventory'],'interfaces':[]}
    shapes=[shape(n,f) for n,f in nodes]
    if not all(row['passed'] for row in shapes):errors.append('Nominal complete prism geometry differs')
    shells=[]
    for name,f in nodes:
        bad,volume=common.shell(f);sat.data(f);shells.append({'node':name,'bad_edges':bad,'volume':volume})
        if bad or volume<=1e-10:errors.append('Invalid closed outward convex shell '+name)
    pairs=sat.inspect(nodes)
    if not pairs['passed']:errors.append('Positive volume or same-facing coplanar exterior overlap')
    interfaces=[]
    for a,b,axis,sign,target in relations():
        p=interface(a,b,axis,sign,target,by,sat);interfaces.append(dict(node=a,support=b,**p))
        if not p['passed']:errors.append('Incomplete supported face '+a+' -> '+b)
    f=by['body'];corners=np.unique(f.reshape(-1,3),axis=0);corners=corners[abs(corners[:,2])<EPS];datum=[]
    for x,y in [(float(p[0]),float(p[1])) for p in corners]+[(0.,0.)]:
        hits=g.heights(f,x,y);z=float(min(hits)) if len(hits) else None;datum.append({'x':x,'y':y,'z':z})
        if z is None or abs(z)>EPS:errors.append('Wrong body datum')
    if len(datum)!=9:errors.append('Expected eight nominal base vertices plus center datum')
    clearance=opening_volume(nodes,sat);rays=opening_rays(np.concatenate([f for _,f in nodes]))
    if not clearance['passed'] or not all(r['passed'] for r in rays):errors.append('Declared handle opening blocked')
    return {'passed':not errors,'errors':errors,'shapes':shapes,'shells':shells,'interfaces':interfaces,'datum':datum,'opening_volume':clearance,'opening_rays':rays,'pairwise':pairs,'tolerance_m':EPS,'limitations':['One original fictional closed visual prop with solid body/neck/lid, no simulated cavity or contents.','No volume/capacity/liter claim, use instructions or engineering/storage/fire/load/safety certification.','Six nominal planar contacts, whole declared handle clearance and finite rays; no ergonomics/collision/Godot/integration certification.','Materials and silhouette are artistic proposals; human appearance approval pending.']}

def controls(nodes):
    by=dict(nodes);sat=common.helper();empty=np.empty((0,3,3));mut=[]
    if set(by)!=set(nominal()):return {'passed':False,'errors':['Inventory mismatch: controls not run'],'interfaces':[]}
    for a,b,axis,sign,target in relations():
        d=np.zeros(3);d[axis]=sign*.002;l=np.zeros(3);l[(axis+1)%3]=1.;row={'node':a,'support':b}
        for key,value in (('removed',empty),('separated',by[b]+d),('penetrated',by[b]-d),('lateral_loss',by[b]+l)):
            changed=dict(by);changed[b]=value;row[key]=not interface(a,b,axis,sign,target,changed,sat)['passed']
        mut.append(row)
    block=('handle_blocker',box([-.05,-.015,.43],[.05,.015,.48]));small=('off_ray_blocker',box([.008,-.01,.45],[.012,.01,.452]));duplicate=sat.inspect(nodes+[('duplicate',by['lid'].copy())])
    checks={'raised_all':not inspect([(n,f+[0,0,.002]) for n,f in nodes])['passed'],'buried_all':not inspect([(n,f-[0,0,.002]) for n,f in nodes])['passed'],'duplicate':not duplicate['passed'] and bool(duplicate['same_facing_coplanar_overlaps']),'opening_blocker':not opening_volume(nodes+[block],sat)['passed'] and any(not r['passed'] for r in opening_rays(np.concatenate([f for _,f in nodes+[block]]))),'off_ray_blocker':not opening_volume(nodes+[small],sat)['passed'] and all(r['passed'] for r in opening_rays(np.concatenate([f for _,f in nodes+[small]]))),'blocker_removed':opening_volume(nodes,sat)['passed'],'sat_controls':sat.controls()==8}
    return {'passed':all(all(row[k] for k in ('removed','separated','penetrated','lateral_loss')) for row in mut) and all(checks.values()),'interfaces':mut,'global':checks}

def main():
    path=Path(sys.argv[1]);nodes=g.collect(path);r=inspect(nodes);r['negative_controls']=controls(nodes);r['passed']=r['passed'] and r['negative_controls']['passed'];r['sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
    print(json.dumps(r,allow_nan=False,default=lambda v:v.item() if isinstance(v,np.generic) else (_ for _ in ()).throw(TypeError(type(v).__name__))))
    return 0 if r['passed'] else 1
if __name__=='__main__':sys.exit(main())
