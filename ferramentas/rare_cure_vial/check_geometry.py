"""Fictional opaque vial: independent nominal 24-gon surfaces and planar joints.
All dimensions are artistic, not medicine capacity/safety or physical manufacture.
"""
from pathlib import Path
import hashlib,importlib.util,json,math,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
EPS=1e-5

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

g=load('vial_triangles',ROOT/'ferramentas/rural_fence_stile/geometry_common.py')
old=sys.modules.get('geometry_common');sys.modules['geometry_common']=g
try:common=load('vial_contacts',ROOT/'ferramentas/rural_fence_stile/contact_common.py')
finally:
    if old is None:del sys.modules['geometry_common']
    else:sys.modules['geometry_common']=old
flat=load('vial_planar',ROOT/'ferramentas/rural_fence_stile/planar_common.py')

PROFILES={'body_shoulder':[(0,.022),(.054,.022),(.068,.012)],'neck':[(.068,.012),(.076,.012)],'cap':[(.076,.016),(.091,.016)]}

def nominal(name):
    profile=PROFILES[name];angles=np.arange(24)*2*np.pi/24
    v=np.asarray([(r*np.cos(a),r*np.sin(a),z) for z,r in profile for a in angles]);faces=[]
    faces.append(list(range(23,-1,-1)));faces.append(list(range((len(profile)-1)*24,len(profile)*24)))
    for ring in range(len(profile)-1):
        for j in range(24):
            a=ring*24+j;b=ring*24+(j+1)%24;faces.append([a,b,b+24,a+24])
    return v,[v[row] for row in faces]

def fixture():
    return [(n,np.asarray([poly[[0,i,i+1]] for poly in nominal(n)[1] for i in range(1,len(poly)-1)])) for n in PROFILES]

def shape(name,faces,sat):
    v,polys=nominal(name);actual=np.unique(faces.reshape(-1,3),axis=0);dist=np.linalg.norm(actual[:,None,:]-v[None,:,:],axis=2)
    ok=len(actual)==len(v) and np.all(np.min(dist,axis=0)<EPS) and np.all(np.min(dist,axis=1)<EPS)
    expected_triangles=sum(len(p)-2 for p in polys);ok=ok and len(faces)==expected_triangles
    normals=np.cross(faces[:,1]-faces[:,0],faces[:,2]-faces[:,0]);lengths=np.linalg.norm(normals,axis=1)
    if np.any(lengths<1e-14):return {'passed':False,'errors':['Degenerate geometry']}
    normals/=lengths[:,None];covered=np.zeros(len(faces));patches=[]
    for index,poly in enumerate(polys):
        normal=np.cross(poly[1]-poly[0],poly[2]-poly[0]);normal/=np.linalg.norm(normal);drop=int(np.argmax(abs(normal)));axes=[i for i in range(3) if i!=drop]
        tris=[poly[[0,i,i+1]] for i in range(1,len(poly)-1)];required=sum(np.linalg.norm(np.cross(t[1]-t[0],t[2]-t[0]))*.5 for t in tris)
        perimeter=sum(np.linalg.norm(b-a) for a,b in zip(poly,np.roll(poly,-1,axis=0)));tol=perimeter*EPS
        selected=np.flatnonzero((normals@normal>1-1e-6)&(np.max(abs((faces-poly[0])@normal),axis=1)<EPS));amount=0.
        for i in selected:
            area=sum(sat.intersection_area(faces[i][:,axes],t[:,axes])/abs(normal[drop]) for t in tris);amount+=area;covered[i]+=area
        passed=abs(amount-required)<=tol;ok=ok and passed;patches.append({'index':index,'passed':bool(passed),'nominal_area_m2':float(required),'covered_area_m2':float(amount),'tolerance_m2':float(tol)})
    own_ok=np.all(abs(covered-lengths*.5)<=np.maximum(1e-12,3*EPS*np.sqrt(lengths*.5)));bad,volume=common.shell(faces)
    ok=ok and own_ok and bad==0 and volume>1e-12
    return {'node':name,'passed':bool(ok),'vertices':len(actual),'expected_vertices':len(v),'triangles':len(faces),'expected_triangles':expected_triangles,'bad_oriented_edges':bad,'volume_m3':volume,'all_actual_surfaces_covered':bool(own_ok),'patches':patches}

def relations():
    area=24*.012**2*np.sin(2*np.pi/24)/2
    return [('neck','body_shoulder',2,-1,float(area)),('neck','cap',2,1,float(area))]

def interface(a,b,axis,sign,target,by,sat):
    if a not in by or b not in by or not len(by[a]):return {'passed':False}
    p=flat.coverage(by[a],by[b],axis,sign,sat);p['nominal_area_m2']=target;tol=p['area_tolerance_m2'];p['passed']=bool(p['passed'] and abs(p['required_area_m2']-target)<=tol and abs(p['covered_area_m2']-target)<=tol)
    p['scope']='Entire nominal neck end disk. Cap overhang is intentional; cap underside outside this patch is not claimed supported.'
    return p

def inspect(nodes):
    by=dict(nodes);errors=[];sat=common.helper()
    if len(nodes)!=3 or set(by)!=set(PROFILES):return {'passed':False,'errors':['Expected body_shoulder/neck/cap exact inventory'],'interfaces':[]}
    shapes=[shape(n,f,sat) for n,f in nodes]
    if not all(r['passed'] for r in shapes):errors.append('Nominal outward surface/topology differs')
    pairs=sat.inspect(nodes)
    if not pairs['passed']:errors.append('Positive-volume or exterior coplanar overlap')
    interfaces=[]
    for a,b,axis,sign,target in relations():
        r=interface(a,b,axis,sign,target,by,sat);interfaces.append(dict(node=a,support=b,**r))
        if not r['passed']:errors.append('Incomplete neck disk contact '+a+' -> '+b)
    f=by['body_shoulder'];points=np.unique(f.reshape(-1,3),axis=0);bottom=points[abs(points[:,2])<EPS];datum=[]
    for x,y in [(float(p[0]),float(p[1])) for p in bottom]+[(0.,0.)]:
        hits=g.heights(f,x,y);z=float(min(hits)) if len(hits) else None;datum.append({'x':x,'y':y,'z':z,'passed':z is not None and abs(z)<EPS})
    if len(datum)!=25 or not all(r['passed'] for r in datum):errors.append('Wrong body ground datum')
    allf=np.concatenate([f for _,f in nodes]);span=allf.max(axis=(0,1))-allf.min(axis=(0,1))
    if not np.allclose(span,[.044,.044,.091],atol=EPS,rtol=0):errors.append('Artist envelope differs')
    return {'passed':not errors,'errors':errors,'shapes':shapes,'interfaces':interfaces,'pairwise':pairs,'datum':datum,'dimensions':span.tolist(),'tolerance_m':EPS,'limitations':['One original fictional sealed opaque game vial visual only, no medical content/identity/instructions/efficacy/sterility/safety claims.','Closed solid representations, not usable hollow container, dose volume or functional closure.','Full polygon contact patches and finite datum checks are geometry evidence, not physical stability/handling/engineering proof.','Human appearance/icon/loot/Godot/collision/LODs/gameplay/integration pending.']}

def controls(nodes):
    by=dict(nodes);sat=common.helper();rows=[];empty=np.empty((0,3,3))
    if len(nodes)!=3 or set(by)!=set(PROFILES):return {'passed':False,'interfaces':[],'global':{'inventory':False}}
    for a,b,axis,sign,target in relations():
        d=np.zeros(3);d[axis]=sign*.002;row={'node':a,'support':b}
        for key,value in (('removed',empty),('separated',by[b]+d),('penetrated',by[b]-d),('lateral_loss',by[b]+[.10,0,0])):
            changed=dict(by);changed[b]=value;row[key]=not interface(a,b,axis,sign,target,changed,sat)['passed']
        rows.append(row)
    dup=sat.inspect(nodes+[('duplicate',by['cap'].copy())]);checks={'raised_all':not inspect([(n,f+[0,0,.002]) for n,f in nodes])['passed'],'buried_all':not inspect([(n,f-[0,0,.002]) for n,f in nodes])['passed'],'body_removed':not inspect([(n,f) for n,f in nodes if n!='body_shoulder'])['passed'],'duplicate_cap':not dup['passed'] and bool(dup['same_facing_coplanar_overlaps'])}
    return {'passed':bool(all(all(r[k] for k in ('removed','separated','penetrated','lateral_loss')) for r in rows) and all(checks.values())),'interfaces':rows,'global':checks}

def main():
    path=Path(sys.argv[1]);nodes=g.collect(path);r=inspect(nodes);r['negative_controls']=controls(nodes);r['passed']=r['passed'] and r['negative_controls']['passed'];r['sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
    print(json.dumps(r,allow_nan=False,default=lambda v:v.item() if isinstance(v,np.generic) else (_ for _ in ()).throw(TypeError(type(v).__name__))))
    return 0 if r['passed'] else 1
if __name__=='__main__':sys.exit(main())
