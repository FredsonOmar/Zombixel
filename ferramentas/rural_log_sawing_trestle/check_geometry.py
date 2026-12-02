"""Explicit six-piece sawbuck: grounded prism legs, X patches, tie ends and V gaps."""
from pathlib import Path
import hashlib,importlib.util,json,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module

g=load('sawbuck_export_reader',ROOT/'ferramentas/rural_fence_stile/geometry_common.py')
old=sys.modules.get('geometry_common');sys.modules['geometry_common']=g
try:common=load('sawbuck_convex_contacts',ROOT/'ferramentas/rural_fence_stile/contact_common.py')
finally:
    if old is None:del sys.modules['geometry_common']
    else:sys.modules['geometry_common']=old
planar=load('sawbuck_coverage',ROOT/'ferramentas/rural_fence_stile/planar_common.py')
EPS=1e-5
NAMES={f'leg_{side}_{i}' for side in ('left','right') for i in (1,2)}|{'longitudinal_tie_1','longitudinal_tie_2'}

# These fixed footprint targets follow the chosen artistic design, not a load standard.
def spec_bounds():
    d={}
    for side,spans in (('left',((-.75,-.65),(-.65,-.55))),('right',((.65,.75),(.55,.65)))):
        for i,(a,b) in enumerate(spans,1):d[f'leg_{side}_{i}']=(np.array([a,-.355,0]),np.array([b,.355,1.05]))
    for i,(a,b) in enumerate(((-.65,.65),(-.55,.55)),1):
        c=(1 if i==1 else -1)*(-.3+.6*.3/1.05)
        d[f'longitudinal_tie_{i}']=(np.array([a,c-.02,.27]),np.array([b,c+.02,.33]))
    return d

def ties():
    return [(f'longitudinal_tie_{i}',f'leg_{side}_{i}',-1 if side=='left' else 1) for i in (1,2) for side in ('left','right')]

def crossing_area(a,b,plane,sign,sat):
    if not len(a) or not len(b):return 0.
    _,na,_=sat.data(a);_,nb,_=sat.data(b)
    aa=[t for t,n in zip(a,na) if sign*n[0]>.99999 and np.max(abs(t[:,0]-plane))<EPS]
    bb=[t for t,n in zip(b,nb) if sign*n[0]<-.99999 and np.max(abs(t[:,0]-plane))<EPS]
    return sum(sat.intersection_area(t[:,[1,2]],u[:,[1,2]]) for t in aa for u in bb)

def crossing_target(sat):
    a=np.array([[-.355,0],[-.245,0],[.355,1.05],[.245,1.05]])
    b=np.array([[.245,0],[.355,0],[-.245,1.05],[-.355,1.05]])
    return sum(sat.intersection_area(a[list(i)],b[list(j)]) for i in ((0,1,2),(0,2,3)) for j in ((0,1,2),(0,2,3)))

def rays_x(faces,y,z):return g.heights(faces[:,:,[1,2,0]],y,z)

def inspect(nodes):
    by=dict(nodes);errors=[];sat=common.helper()
    if len(nodes)!=6 or set(by)!=NAMES:return {'passed':False,'errors':['Expected four legs and two ties'],'interfaces':[],'crossings':[],'ground':[],'clearance':[]}
    shells=[]
    for name,f in nodes:
        bad,vol=common.shell(f);sat.data(f);lo=f.min(axis=(0,1));hi=f.max(axis=(0,1));expected=spec_bounds()[name]
        shells.append({'node':name,'bad_edges':bad,'volume':vol})
        if bad or vol<=1e-9:errors.append('Invalid shell '+name)
        if np.any(abs(lo-expected[0])>EPS) or np.any(abs(hi-expected[1])>EPS):errors.append('Nominal bounds differ '+name)
    pair=sat.inspect(nodes)
    if not pair['passed']:errors.append('Positive volume or same-facing exterior overlap')
    interfaces=[]
    for rail,leg,sign in ties():
        p=planar.coverage(by[rail],by[leg],0,sign,sat)
        interfaces.append(dict(rail=rail,leg=leg,**p))
        if not p['passed']:errors.append('Incomplete tie terminal '+rail+' -> '+leg)
    crossing=[];target=crossing_target(sat)
    for side,plane,sign in (('left',-.65,1),('right',.65,-1)):
        area=crossing_area(by[f'leg_{side}_1'],by[f'leg_{side}_2'],plane,sign,sat)
        passed=area>1e-8 and abs(area-target)<1e-5
        crossing.append({'side':side,'area_m2':area,'required_area_m2':target,'passed':passed})
        if not passed:errors.append('X crossover patch missing '+side)
    ground=[]
    for name,f in nodes:
        if not name.startswith('leg_'):continue
        n=np.cross(f[:,1]-f[:,0],f[:,2]-f[:,0]);bottom=f[(n[:,2]<-1e-10)&(np.max(abs(f[:,:,2]),axis=1)<EPS)]
        vertices=np.unique(bottom.reshape(-1,3),axis=0) if len(bottom) else np.empty((0,3))
        passed=len(vertices)==4 and all(abs(float(p[2]))<EPS for p in vertices)
        ground.append({'node':name,'flat_ground_vertices':len(vertices),'passed':passed})
        if not passed:errors.append('Missing flat grounded end '+name)
    allfaces=np.concatenate([f for _,f in nodes]);clear=[]
    # Upper V interior and central workspace below the crossover, query all pieces.
    for y,z in [(y,z) for z in (.70,.85,1.02) for y in (-.02,0,.02)]+[(0.,.10),(0.,.22)]:
        hits=rays_x(allfaces,y,z);passed=not any(-.8<x<.8 for x in hits)
        clear.append({'y':y,'z':z,'passed':passed})
        if not passed:errors.append('Open V/workspace sample blocked')
    positives=[]
    for y,z in ((-.3,1.0),(.3,1.0)):
        hits=rays_x(allfaces,y,z);passed=bool(any(x<-.5 for x in hits) and any(x>.5 for x in hits))
        positives.append({'y':y,'z':z,'passed':passed})
        if not passed:errors.append('Upper fork legs missing')
    return {'passed':not errors,'errors':errors,'shells':shells,'interfaces':interfaces,'crossings':crossing,'ground':ground,'clearance':clear,'fork_positive_hits':positives,'pairwise':pair,'tolerance_m':EPS,'limitations':['Fixed empty sawbuck, geometric contacts not fasteners/load/cutting safety certification.','Four flat lower ends, two broad crossover patches and both ends of each tie; finite V/workspace rays.','No log, tool, folding mechanism, collision, engine or aesthetic acceptance.']}

def controls(nodes):
    by=dict(nodes);sat=common.helper();empty=np.empty((0,3,3));flat=[];cross=[]
    for rail,leg,sign in ties():
        d=np.array([sign*.002,0,0]);lateral=np.array([0,2,0])
        flat.append({'rail':rail,'leg':leg,'removed':not planar.coverage(by[rail],empty,0,sign,sat)['passed'],'separated':not planar.coverage(by[rail]+d,by[leg],0,sign,sat)['passed'],'penetrated':not planar.coverage(by[rail]-d,by[leg],0,sign,sat)['passed'],'lateral_loss':not planar.coverage(by[rail]+lateral,by[leg],0,sign,sat)['passed']})
    for side,plane,sign in (('left',-.65,1),('right',.65,-1)):
        a=by[f'leg_{side}_1'];b=by[f'leg_{side}_2'];d=np.array([sign*.002,0,0])
        cross.append({'side':side,'removed':crossing_area(a,empty,plane,sign,sat)==0,'separated':crossing_area(a+d,b,plane,sign,sat)==0,'penetrated':crossing_area(a-d,b,plane,sign,sat)==0,'lateral_loss':crossing_area(a+[0,2,0],b,plane,sign,sat)==0})
    duplicate=sat.inspect(nodes+[('synthetic_duplicate',nodes[0][1].copy())])
    globals={'raised_all':not inspect([(n,f+[0,0,.002]) for n,f in nodes])['passed'],'buried_all':not inspect([(n,f-[0,0,.002]) for n,f in nodes])['passed'],'missing_leg':not inspect([(n,f) for n,f in nodes if n!='leg_left_1'])['passed'],'duplicate':not duplicate['passed'] and bool(duplicate['same_facing_coplanar_overlaps']),'sat_controls':sat.controls()==8}
    return {'passed':all(all(row[k] for k in ('removed','separated','penetrated','lateral_loss')) for row in flat+cross) and all(globals.values()),'tie_interfaces':flat,'crossings':cross,'global':globals}

def main():
    path=Path(sys.argv[1]);nodes=g.collect(path);r=inspect(nodes);r['negative_controls']=controls(nodes)
    r['passed']=r['passed'] and r['negative_controls']['passed'];r['sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
    print(json.dumps(r,allow_nan=False,default=lambda v:v.item() if isinstance(v,np.generic) else (_ for _ in ()).throw(TypeError(type(v).__name__))))
    return 0 if r['passed'] else 1

if __name__=='__main__':sys.exit(main())
