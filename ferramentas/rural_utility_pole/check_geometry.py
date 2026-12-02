"""Explicit pole contacts, ground datum and external-pair bounds; no electrical checks."""
from pathlib import Path
import hashlib,importlib.util,itertools,json,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

g=load('pole_triangles',ROOT/'ferramentas/rural_fence_stile/geometry_common.py')
old=sys.modules.get('geometry_common');sys.modules['geometry_common']=g
try:common=load('pole_contacts',ROOT/'ferramentas/rural_fence_stile/contact_common.py')
finally:
    if old is None:del sys.modules['geometry_common']
    else:sys.modules['geometry_common']=old
flat=load('pole_planar_cover',ROOT/'ferramentas/rural_fence_stile/planar_common.py')
EPS=1e-5

class SurfaceMath:
    EPS=EPS
    AREA_EPS=1e-8
    intersection_area=staticmethod(common.helper().intersection_area)
    @staticmethod
    def data(f):
        v=np.unique(f.reshape(-1,3),axis=0)
        n=np.cross(f[:,1]-f[:,0],f[:,2]-f[:,0]);length=np.linalg.norm(n,axis=1)
        if np.any(length<1e-10):raise ValueError('Degenerate triangle')
        n/=length[:,None]
        return v,n,np.empty((0,3))

MATH=SurfaceMath()

def relations():
    rows=[('square_timber_pole','footing',2,-1),('square_timber_pole','crossarm',1,-1)]
    # Pole-to-arm uses only the actual intersection strip, not whole tall pole.
    for i in (1,2,3):
        rows.extend(((f'dark_stem_{i}','crossarm',2,-1),(f'dark_stem_{i}',f'ceramic_{i}',2,1)))
    return rows

def arm_patch(pole,arm):
    if not len(pole) or not len(arm):return {'passed':False,'required_area_m2':.24*.18,'covered_area_m2':0.}
    _,na,_=MATH.data(pole);_,nb,_=MATH.data(arm)
    aa=[t for t,n in zip(pole,na) if n[1]<-.9999 and np.max(abs(t[:,1]+.12))<EPS]
    bb=[t for t,n in zip(arm,nb) if n[1]>.9999 and np.max(abs(t[:,1]+.12))<EPS]
    area=sum(MATH.intersection_area(t[:,[0,2]],u[:,[0,2]]) for t in aa for u in bb)
    expected=.24*.18
    return {'passed':abs(area-expected)<(.24+.18)*2*EPS,'required_area_m2':expected,'covered_area_m2':area}

def check_interface(a,b,axis,sign,by):
    if a not in by or b not in by:return {'passed':False}
    if a=='square_timber_pole' and b=='crossarm':return arm_patch(by[a],by[b])
    proof=flat.coverage(by[a],by[b],axis,sign,MATH)
    nominal=.06*.06 if a.startswith('dark_stem_') else .24*.24
    proof['nominal_area_m2']=nominal
    proof['passed']=proof['passed'] and abs(proof['required_area_m2']-nominal)<=1e-5 and abs(proof['covered_area_m2']-nominal)<=1e-5
    return proof

def exterior_overlap(a,b):
    _,na,_=MATH.data(a);_,nb,_=MATH.data(b);area=0.
    for i,tri in enumerate(a):
        candidates=np.flatnonzero(nb@na[i]>.999999)
        for j in candidates:
            other=b[j]
            if np.max(abs((other-tri[0])@na[i]))>EPS:continue
            drop=int(np.argmax(abs(na[i])));axes=[k for k in range(3) if k!=drop]
            area+=MATH.intersection_area(tri[:,axes],other[:,axes])/abs(na[i,drop])
    return area

def inspect(nodes):
    by=dict(nodes);errors=[]
    expected={'footing','square_timber_pole','crossarm'}|{f'{role}_{i}' for i in (1,2,3) for role in ('dark_stem','ceramic')}
    if len(nodes)!=9 or set(by)!=expected:return {'passed':False,'errors':['Expected exact nine-piece assembly'],'interfaces':[]}
    shells=[]
    for name,f in nodes:
        bad,volume=common.shell(f);shells.append({'node':name,'bad_edges':bad,'volume':volume})
        if bad or volume<=1e-9:errors.append('Invalid oriented shell '+name)
    interfaces=[]
    for a,b,axis,sign in relations():
        proof=check_interface(a,b,axis,sign,by);interfaces.append(dict(node=a,support=b,**proof))
        if not proof['passed']:errors.append('Uncovered interface '+a+' -> '+b)
    ground=[];f=by['footing'];lo=f.min(axis=(0,1));hi=f.max(axis=(0,1))
    for x,y in itertools.product((lo[0],hi[0]),(lo[1],hi[1])):
        hits=g.heights(f,x,y);z=float(min(hits)) if len(hits) else None;ground.append({'x':float(x),'y':float(y),'z':z})
        if z is None or abs(z)>EPS:errors.append('Footing not grounded')
    pairwise=[]
    for (a,f),(b,h) in itertools.combinations(nodes,2):
        low=np.maximum(f.min(axis=(0,1)),h.min(axis=(0,1)));high=np.minimum(f.max(axis=(0,1)),h.max(axis=(0,1)))
        separated=bool(np.any(high-low<=EPS))
        same=exterior_overlap(f,h) if np.all(high>=low-EPS) else 0.
        pairwise.append({'a':a,'b':b,'axis_separated_or_touching':separated,'same_facing_area_m2':same})
        if same>1e-8:errors.append('Same-facing exterior overlap '+a+' / '+b)
        if not separated:errors.append('Pair requires real nonconvex overlap analysis '+a+' / '+b)
    # Individual rounded shells: measure radial profiles in horizontal rings,
    # not a filled-AABB/SAT solid for the concave ribbed silhouette.
    profiles=[]
    for i,x in enumerate((-.7,0,.7),1):
        f=by[f'ceramic_{i}'];v=np.unique(f.reshape(-1,3),axis=0);z=np.unique(np.round(v[:,2],5));radii=[]
        for height in z:
            ring=v[abs(v[:,2]-height)<EPS]
            radius=np.linalg.norm(ring[:,:2]-[x,-.24],axis=1)
            radii.append({'z':float(height),'vertices':len(ring),'min_radius':float(min(radius)),'max_radius':float(max(radius))})
        passed=len(radii)==16 and all(row['vertices']==24 and row['max_radius']-row['min_radius']<EPS for row in radii)
        profiles.append({'node':f'ceramic_{i}','rings':radii,'passed':passed})
        if not passed:errors.append('Wrong ceramic ring profile')
    return {'passed':not errors,'errors':errors,'shells':shells,'interfaces':interfaces,'ground':ground,'external_pairs':pairwise,'ceramic_profiles':profiles,'tolerance_m':EPS,'limitations':['Ceramic ribbed shells are nonconvex; external pairs checked by a separating/touching axis and required contact faces, not convex SAT.','Finite authored ring/profile and contact checks, not exhaustive internal self-intersection/electrical/load/safety certification.']}

def controls(nodes):
    by=dict(nodes);empty=np.empty((0,3,3));mutations=[]
    for a,b,axis,sign in relations():
        delta=np.zeros(3);delta[axis]=sign*.002
        lateral=np.zeros(3);lateral[(axis+1)%3]=2
        row={'node':a,'support':b}
        for label,value in (('removed',empty),('separated',by[b]+delta),('penetrated',by[b]-delta),('lateral_loss',by[b]+lateral)):
            changed=dict(by);changed[b]=value
            row[label]=not check_interface(a,b,axis,sign,changed)['passed']
        mutations.append(row)
    globals={'raised_all':not inspect([(n,f+[0,0,.002]) for n,f in nodes])['passed'],'buried_all':not inspect([(n,f-[0,0,.002]) for n,f in nodes])['passed'],'missing_ceramic':not inspect([(n,f) for n,f in nodes if n!='ceramic_2'])['passed']}
    return {'passed':all(all(row[k] for k in ('removed','separated','penetrated','lateral_loss')) for row in mutations) and all(globals.values()),'interfaces':mutations,'global':globals}

def main():
    path=Path(sys.argv[1]);nodes=g.collect(path);r=inspect(nodes);r['negative_controls']=controls(nodes);r['passed']=r['passed'] and r['negative_controls']['passed'];r['sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
    print(json.dumps(r,allow_nan=False,default=lambda v:v.item() if isinstance(v,np.generic) else (_ for _ in ()).throw(TypeError(type(v).__name__))))
    return 0 if r['passed'] else 1

if __name__=='__main__':sys.exit(main())
