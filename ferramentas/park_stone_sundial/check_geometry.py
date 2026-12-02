"""Actual exported ornamental sundial: all fifteen support interfaces and radial marks."""
from pathlib import Path
import hashlib,importlib.util,itertools,json,math,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

g=load('sundial_triangles',ROOT/'ferramentas/rural_fence_stile/geometry_common.py')
old=sys.modules.get('geometry_common');sys.modules['geometry_common']=g
try:common=load('sundial_contacts',ROOT/'ferramentas/rural_fence_stile/contact_common.py')
finally:
    if old is None:del sys.modules['geometry_common']
    else:sys.modules['geometry_common']=old
flat=load('sundial_planar',ROOT/'ferramentas/rural_fence_stile/planar_common.py')
EPS=1e-5
NAMES={'square_footing','tapered_octagonal_pedestal','circular_dial_plate','triangular_bronze_gnomon'}|{f'radial_marker_{i:02d}' for i in range(1,13)}

def relations():
    return [('tapered_octagonal_pedestal','square_footing',-1,.5*8*.39**2*math.sin(math.pi/4)),('tapered_octagonal_pedestal','circular_dial_plate',1,.5*8*.29**2*math.sin(math.pi/4)),('triangular_bronze_gnomon','circular_dial_plate',-1,.4*.07)]+[(f'radial_marker_{i:02d}','circular_dial_plate',-1,.07*.028) for i in range(1,13)]

def interface(a,b,sign,target,by,sat):
    if a not in by or b not in by:return {'passed':False}
    p=flat.coverage(by[a],by[b],2,sign,sat);p['nominal_area_m2']=target
    tol=p.get('area_tolerance_m2',0)
    p['passed']=p['passed'] and abs(p['required_area_m2']-target)<=tol and abs(p['covered_area_m2']-target)<=tol
    return p

def inspect(nodes):
    by=dict(nodes);errors=[];sat=common.helper()
    if len(nodes)!=16 or set(by)!=NAMES:return {'passed':False,'errors':['Expected exact sixteen-piece sundial inventory'],'interfaces':[]}
    shells=[]
    for name,f in nodes:
        bad,volume=common.shell(f);sat.data(f);shells.append({'node':name,'bad_edges':bad,'volume':volume})
        if bad or volume<=1e-10:errors.append('Invalid closed convex shell '+name)
    pairs=sat.inspect(nodes)
    if not pairs['passed']:errors.append('Positive volume or same-facing exterior overlap')
    interfaces=[]
    for a,b,sign,target in relations():
        p=interface(a,b,sign,target,by,sat);interfaces.append(dict(node=a,support=b,**p))
        if not p['passed']:errors.append('Incomplete supported footprint '+a+' -> '+b)
    foot=by['square_footing'];lo=foot.min(axis=(0,1));hi=foot.max(axis=(0,1));ground=[]
    if np.any(abs(lo-[-.525,-.525,0])>EPS) or np.any(abs(hi-[.525,.525,.16])>EPS):errors.append('Nominal foundation bounds changed')
    for x,y in itertools.product((lo[0],hi[0]),(lo[1],hi[1])):
        hits=g.heights(foot,float(x),float(y));z=float(min(hits)) if len(hits) else None;ground.append({'x':float(x),'y':float(y),'z':z})
        if z is None or abs(z)>EPS:errors.append('Foundation not on ground')
    markers=[]
    for i in range(1,13):
        angle=2*math.pi*(i-1)/12;u=np.array([math.cos(angle),math.sin(angle)]);v=np.array([-u[1],u[0]])
        f=by[f'radial_marker_{i:02d}'];pts=np.unique(f.reshape(-1,3),axis=0);r=pts[:,:2]@u;t=pts[:,:2]@v
        passed=len(pts)==8 and abs(r.min()-.36)<EPS and abs(r.max()-.43)<EPS and abs(t.min()+.014)<EPS and abs(t.max()-.014)<EPS and abs(pts[:,2].min()-1.16)<EPS and abs(pts[:,2].max()-1.172)<EPS
        markers.append({'node':f'radial_marker_{i:02d}','angle_artistic_degrees':(i-1)*30,'passed':bool(passed)})
        if not passed:errors.append('Wrong radial marker footprint/orientation')
    faces=np.concatenate([f for _,f in nodes]);hits=[];gaps=[]
    for i in range(12):
        a=2*math.pi*i/12;x=.395*math.cos(a);y=.395*math.sin(a);zs=g.heights(faces,x,y)
        good=len(zs)>0 and abs(max(zs)-1.172)<EPS;hits.append({'x':x,'y':y,'passed':bool(good)})
        if not good:errors.append('Declared raised marker missing')
        a+=math.pi/12;x=.395*math.cos(a);y=.395*math.sin(a);zs=g.heights(faces,x,y)
        good=len(zs)>0 and abs(max(zs)-1.16)<EPS;gaps.append({'x':x,'y':y,'passed':bool(good)})
        if not good:errors.append('Expected bare dial between markers blocked')
    return {'passed':not errors,'errors':errors,'shells':shells,'interfaces':interfaces,'ground':ground,'radial_markers':markers,'marker_rays':hits,'dial_gap_rays':gaps,'pairwise':pairs,'tolerance_m':EPS,'limitations':['Dial overhang intentional: whole pedestal top supported by plate underside, not whole plate supported from below.','Twelve geometric marks and triangular wedge are purely ornamental, not calibrated solar time/latitude/direction.','Convex external-pair/contact and finite ray checks, not load/engineering/engine or human appearance approval.']}

def controls(nodes):
    by=dict(nodes);sat=common.helper();empty=np.empty((0,3,3));mut=[]
    for a,b,sign,target in relations():
        d=np.array([0,0,sign*.002]);l=np.array([2,0,0]);row={'node':a,'support':b}
        for key,value in (('removed',empty),('separated',by[b]+d),('penetrated',by[b]-d),('lateral_loss',by[b]+l)):
            changed=dict(by);changed[b]=value;row[key]=not interface(a,b,sign,target,changed,sat)['passed']
        mut.append(row)
    duplicate=sat.inspect(nodes+[('synthetic_duplicate',nodes[0][1].copy())])
    global_checks={'raised_all':not inspect([(n,f+[0,0,.002]) for n,f in nodes])['passed'],'buried_all':not inspect([(n,f-[0,0,.002]) for n,f in nodes])['passed'],'missing_marker':not inspect([(n,f) for n,f in nodes if n!='radial_marker_07'])['passed'],'duplicate':not duplicate['passed'] and bool(duplicate['same_facing_coplanar_overlaps']),'sat_controls':sat.controls()==8}
    return {'passed':all(all(row[k] for k in ('removed','separated','penetrated','lateral_loss')) for row in mut) and all(global_checks.values()),'interfaces':mut,'global':global_checks}

def main():
    path=Path(sys.argv[1]);nodes=g.collect(path);r=inspect(nodes);r['negative_controls']=controls(nodes);r['passed']=r['passed'] and r['negative_controls']['passed'];r['sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
    print(json.dumps(r,allow_nan=False,default=lambda v:v.item() if isinstance(v,np.generic) else (_ for _ in ()).throw(TypeError(type(v).__name__))))
    return 0 if r['passed'] else 1

if __name__=='__main__':sys.exit(main())
