"""Actual L-corner: three foundations/posts, six rails, all fifteen required contacts."""
from pathlib import Path
import hashlib,importlib.util,itertools,json,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

g=load('corner_triangles',ROOT/'ferramentas/rural_fence_stile/geometry_common.py')
old=sys.modules.get('geometry_common');sys.modules['geometry_common']=g
try:common=load('corner_contacts',ROOT/'ferramentas/rural_fence_stile/contact_common.py')
finally:
    if old is None:del sys.modules['geometry_common']
    else:sys.modules['geometry_common']=old
flat=load('corner_planar',ROOT/'ferramentas/rural_fence_stile/planar_common.py')
EPS=1e-5
POSTS={'corner':(0,0),'end_x':(2,0),'end_y':(0,2)}

def nominal():
    boxes={}
    for name,(x,y) in POSTS.items():
        boxes['footing_'+name]=([x-.17,y-.17,0],[x+.17,y+.17,.10])
        boxes['post_'+name]=([x-.08,y-.08,.10],[x+.08,y+.08,1.45])
    for i,z in enumerate((.35,.75,1.15),1):
        boxes[f'x_rail_{i}']=([.08,-.0325,z],[1.92,.0325,z+.10])
        boxes[f'y_rail_{i}']=([-.0325,.08,z],[.0325,1.92,z+.10])
    return boxes

def relations():
    rows=[('post_'+s,'footing_'+s,2,-1,.16*.16) for s in POSTS]
    for i in (1,2,3):rows.extend([(f'x_rail_{i}','post_corner',0,-1,.065*.10),(f'x_rail_{i}','post_end_x',0,1,.065*.10),(f'y_rail_{i}','post_corner',1,-1,.065*.10),(f'y_rail_{i}','post_end_y',1,1,.065*.10)])
    return rows

def interface(a,b,axis,sign,target,by,sat):
    if a not in by or b not in by:return {'passed':False}
    p=flat.coverage(by[a],by[b],axis,sign,sat);p['nominal_area_m2']=target;tol=p.get('area_tolerance_m2',0)
    p['passed']=p['passed'] and abs(p['required_area_m2']-target)<=tol and abs(p['covered_area_m2']-target)<=tol
    return p

def axis_hits(faces,axis,a,b):
    remaining=[i for i in range(3) if i!=axis]
    return g.heights(faces[:,:,[*remaining,axis]],a,b)

def inspect(nodes):
    by=dict(nodes);errors=[];sat=common.helper();expected=nominal()
    if len(nodes)!=12 or set(by)!=set(expected):return {'passed':False,'errors':['Expected exact three-foundation/three-post/six-rail L-corner inventory'],'interfaces':[]}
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
    ground=[]
    for name in POSTS:
        f=by['footing_'+name];lo=f.min(axis=(0,1));hi=f.max(axis=(0,1))
        for x,y in itertools.product((lo[0],hi[0]),(lo[1],hi[1])):
            hits=g.heights(f,float(x),float(y));z=float(min(hits)) if len(hits) else None;ground.append({'footing':name,'z':z})
            if z is None or abs(z)>EPS:errors.append('Footing not flat on ground')
    faces=np.concatenate([f for _,f in nodes]);gaps=[];positive=[]
    for axis in (0,1):
        for d in (.4,1.,1.6):
            for z in (.2,.6,1.0,1.38):
                good=not any(-.05<v<.05 for v in axis_hits(faces,axis,d,z));gaps.append({'axis':axis,'distance':d,'z':z,'passed':bool(good)})
                if not good:errors.append('Fence bay gap blocked')
            for z in (.4,.8,1.2):
                good=any(abs(v)<.04 for v in axis_hits(faces,axis,d,z));positive.append({'axis':axis,'distance':d,'z':z,'passed':bool(good)})
                if not good:errors.append('Declared rail missing')
    interior=[]
    for x,y in itertools.product(np.linspace(.3,1.7,5),repeat=2):
        good=len(g.heights(faces,float(x),float(y)))==0;interior.append({'x':float(x),'y':float(y),'passed':bool(good)})
        if not good:errors.append('Open L-corner interior blocked')
    return {'passed':not errors,'errors':errors,'shells':shells,'boxes':boxes,'interfaces':interfaces,'ground':ground,'gap_rays':gaps,'positive_rail_rays':positive,'interior_rays':interior,'pairwise':pairs,'tolerance_m':EPS,'limitations':['One intact static L-corner visual module; not map placement/grid snap, collision or integration.','Finite ray, convex-pair and contact checks, not livestock containment/load/engineering/safety certification.','Three rails in each of two perpendicular bays, not a closed pen or gate; foundations have intentional lateral overhang.']}

def controls(nodes):
    by=dict(nodes);sat=common.helper();empty=np.empty((0,3,3));mut=[]
    for a,b,axis,sign,target in relations():
        d=np.zeros(3);d[axis]=sign*.002;l=np.zeros(3);l[(axis+1)%3]=3;row={'node':a,'support':b}
        for key,value in (('removed',empty),('separated',by[b]+d),('penetrated',by[b]-d),('lateral_loss',by[b]+l)):
            changed=dict(by);changed[b]=value;row[key]=not interface(a,b,axis,sign,target,changed,sat)['passed']
        mut.append(row)
    duplicate=sat.inspect(nodes+[('synthetic_duplicate',by['post_corner'].copy())])
    global_checks={'raised_all':not inspect([(n,f+[0,0,.002]) for n,f in nodes])['passed'],'buried_all':not inspect([(n,f-[0,0,.002]) for n,f in nodes])['passed'],'missing_corner':not inspect([(n,f) for n,f in nodes if n!='post_corner'])['passed'],'duplicate':not duplicate['passed'] and bool(duplicate['same_facing_coplanar_overlaps']),'sat_controls':sat.controls()==8}
    return {'passed':all(all(row[k] for k in ('removed','separated','penetrated','lateral_loss')) for row in mut) and all(global_checks.values()),'interfaces':mut,'global':global_checks}

def main():
    path=Path(sys.argv[1]);nodes=g.collect(path);r=inspect(nodes);r['negative_controls']=controls(nodes);r['passed']=r['passed'] and r['negative_controls']['passed'];r['sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
    print(json.dumps(r,allow_nan=False,default=lambda v:v.item() if isinstance(v,np.generic) else (_ for _ in ()).throw(TypeError(type(v).__name__))))
    return 0 if r['passed'] else 1

if __name__=='__main__':sys.exit(main())
