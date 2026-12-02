"""Closed generic supply carton: original nominal boxes, actual mounting surfaces.
Visual packaging only, no contents, medicine identity or functional approval.
"""
from pathlib import Path
import hashlib,importlib.util,itertools,json,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
EPS=1e-5

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

g=load('carton_triangles',ROOT/'ferramentas/rural_fence_stile/geometry_common.py')
old=sys.modules.get('geometry_common');sys.modules['geometry_common']=g
try:common=load('carton_contacts',ROOT/'ferramentas/rural_fence_stile/contact_common.py')
finally:
    if old is None:del sys.modules['geometry_common']
    else:sys.modules['geometry_common']=old
flat=load('carton_planar',ROOT/'ferramentas/rural_fence_stile/planar_common.py')
queries=load('carton_fixture_box',ROOT/'ferramentas/transfer_hose_prop/check_geometry.py')

def nominal():
    return {'body':([-.060,-.0225,0],[.060,.0225,.075]),'top_flap':([-.058,-.0215,.075],[.058,.0215,.0762]),'blue_panel':([-.052,-.0229,.010],[-.034,-.0225,.065])}

def fixture():
    return [(n,queries.box(lo,hi)) for n,(lo,hi) in nominal().items()]

def relations():
    return [('top_flap','body',2,-1,.116*.043),('blue_panel','body',1,1,.018*.055)]

def interface(a,b,axis,sign,target,by,sat):
    if a not in by or b not in by or not len(by[a]):return {'passed':False}
    p=flat.coverage(by[a],by[b],axis,sign,sat);p['nominal_area_m2']=target;tol=p['area_tolerance_m2']
    p['passed']=bool(p['passed'] and abs(p['required_area_m2']-target)<=tol and abs(p['covered_area_m2']-target)<=tol)
    p['scope']='Full independently declared flap-bottom or panel-rear face, opposite body surface, not a center-contact assertion.'
    return p

def shape(name,faces,sat):
    lo,hi=nominal()[name];lo,hi=np.asarray(lo),np.asarray(hi);p=np.unique(faces.reshape(-1,3),axis=0);corners=np.asarray(list(itertools.product(*zip(lo,hi))));bad,vol=common.shell(faces)
    ok=len(p)==8 and len(faces)==12 and bad==0 and vol>1e-12
    ok=ok and np.all(np.min(np.linalg.norm(corners[:,None,:]-p[None,:,:],axis=2),axis=1)<EPS)
    normals=np.cross(faces[:,1]-faces[:,0],faces[:,2]-faces[:,0]);areas=np.linalg.norm(normals,axis=1)*.5
    if np.any(areas<1e-14):return {'passed':False,'errors':['Degenerate box surface']}
    normals/=2*areas[:,None];center=(lo+hi)/2;outward=np.einsum('ij,ij->i',normals,faces.mean(axis=1)-center)>0
    ok=ok and np.all(outward);patches=[]
    for axis in range(3):
        axes=[i for i in range(3) if i!=axis];required=float(np.prod((hi-lo)[axes]));tol=float(2*np.sum((hi-lo)[axes])*EPS)
        for sign in (-1,1):
            plane=(hi if sign>0 else lo)[axis];mask=(normals[:,axis]*sign>1-1e-6)&(np.max(abs(faces[:,:,axis]-plane),axis=1)<EPS)
            amount=float(areas[mask].sum());passed=abs(amount-required)<=tol;ok=ok and passed
            patches.append({'axis':axis,'sign':sign,'passed':bool(passed),'nominal_area_m2':required,'actual_area_m2':amount,'tolerance_m2':tol})
    return {'node':name,'passed':bool(ok),'bad_oriented_edges':bad,'volume_m3':vol,'triangles':len(faces),'vertices':len(p),'nominal_min':lo.tolist(),'nominal_max':hi.tolist(),'outward':bool(np.all(outward)),'patches':patches}

def body_rays(faces):
    rows=[]
    for x,z in itertools.product((-.04,0,.04),(.015,.040,.065)):
        hits=g.heights(faces[:,:,[0,2,1]],x,z)
        passed=any(abs(y+.0225)<EPS for y in hits) and any(abs(y-.0225)<EPS for y in hits)
        rows.append({'x':x,'z':z,'passed':bool(passed)})
    return rows

def inspect(nodes):
    by=dict(nodes);sat=common.helper();expected=nominal();errors=[]
    if len(nodes)!=3 or set(by)!=set(expected):return {'passed':False,'errors':['Expected exactly body/top_flap/blue_panel'], 'interfaces':[]}
    shapes=[shape(n,f,sat) for n,f in nodes]
    if not all(r['passed'] for r in shapes):errors.append('Nominal closed outward complete-box surfaces differ')
    pairs=sat.inspect(nodes)
    if not pairs['passed']:errors.append('Positive-volume interpenetration or same-facing exterior overlap')
    interfaces=[]
    for a,b,axis,sign,target in relations():
        p=interface(a,b,axis,sign,target,by,sat);interfaces.append(dict(node=a,support=b,**p))
        if not p['passed']:errors.append('Incomplete mounting face '+a+' -> '+b)
    f=by['body'];low=f.min(axis=(0,1));high=f.max(axis=(0,1));datum=[]
    for x,y in itertools.product((low[0],high[0]),(low[1],high[1])):
        hits=g.heights(f,float(x),float(y));z=float(min(hits)) if len(hits) else None;datum.append({'piece':'body','x':float(x),'y':float(y),'z':z,'passed':z is not None and abs(z)<EPS})
    if not all(r['passed'] for r in datum):errors.append('Body authoring datum differs')
    closed=body_rays(by['body'])
    if not all(r['passed'] for r in closed):errors.append('Solid closed body front/rear surfaces missing')
    allf=np.concatenate([f for _,f in nodes]);span=allf.max(axis=(0,1))-allf.min(axis=(0,1))
    if not np.allclose(span,[.12,.0454,.0762],atol=EPS,rtol=0):errors.append('Artist envelope differs')
    return {'passed':not errors,'errors':errors,'boxes':shapes,'interfaces':interfaces,'datum':datum,'body_rays':closed,'pairwise':pairs,'dimensions':span.tolist(),'tolerance_m':EPS,'limitations':['One closed common-supply carton visual, three connected box pieces, not three functional inventory items.','Body is a solid cosmetic closed representation, not an empty opening/storage cavity or rare cure.','Full mounting-patch surfaces and finite datum/rays do not certify physical manufacture/load/handling/medical efficacy/sterility/safety.','Human aesthetic approval/icon/loot/Godot/collision/LODs/gameplay/integration pending.']}

def controls(nodes):
    by=dict(nodes);sat=common.helper();empty=np.empty((0,3,3));rows=[]
    if len(nodes)!=3 or set(by)!=set(nominal()):return {'passed':False,'interfaces':[],'global':{'inventory':False}}
    for a,b,axis,sign,target in relations():
        d=np.zeros(3);d[axis]=sign*.002;l=np.zeros(3);l[(axis+1)%3]=.25;row={'node':a,'support':b}
        for key,value in (('removed',empty),('separated',by[b]+d),('penetrated',by[b]-d),('lateral_loss',by[b]+l)):
            changed=dict(by);changed[b]=value;row[key]=not interface(a,b,axis,sign,target,changed,sat)['passed']
        rows.append(row)
    duplicate=sat.inspect(nodes+[('synthetic_duplicate',by['body'].copy())]);global_checks={'raised_all':not inspect([(n,f+[0,0,.002]) for n,f in nodes])['passed'],'buried_all':not inspect([(n,f-[0,0,.002]) for n,f in nodes])['passed'],'body_removed':not inspect([(n,f) for n,f in nodes if n!='body'])['passed'],'duplicate_body':not duplicate['passed'] and bool(duplicate['same_facing_coplanar_overlaps'])}
    return {'passed':bool(all(all(row[k] for k in ('removed','separated','penetrated','lateral_loss')) for row in rows) and all(global_checks.values())),'interfaces':rows,'global':global_checks}

def main():
    path=Path(sys.argv[1]);nodes=g.collect(path);r=inspect(nodes);r['negative_controls']=controls(nodes);r['passed']=r['passed'] and r['negative_controls']['passed'];r['sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
    print(json.dumps(r,allow_nan=False,default=lambda v:v.item() if isinstance(v,np.generic) else (_ for _ in ()).throw(TypeError(type(v).__name__))))
    return 0 if r['passed'] else 1
if __name__=='__main__':sys.exit(main())
