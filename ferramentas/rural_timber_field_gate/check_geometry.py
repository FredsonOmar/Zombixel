"""Explicit exported gate geometry: mandatory interfaces, convex pairs and clear gaps."""
from pathlib import Path
import hashlib,importlib.util,json,sys,types
import numpy as np
ROOT=Path(__file__).resolve().parents[2]

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module

g=load('fieldgate_export_reader',ROOT/'ferramentas/rural_fence_stile/geometry_common.py')
old=sys.modules.get('geometry_common');sys.modules['geometry_common']=g
try:common=load('fieldgate_convex_contacts',ROOT/'ferramentas/rural_fence_stile/contact_common.py')
finally:
    if old is None:del sys.modules['geometry_common']
    else:sys.modules['geometry_common']=old
planar=load('fieldgate_planar_coverage',ROOT/'ferramentas/rural_fence_stile/planar_common.py')
EPS=1e-5
ROLES=('footing','outer_post','inner_stile','outer_stile','bottom_frame','top_frame','rail_1','rail_2','rail_3','rear_diagonal','cosmetic_hinge_1','cosmetic_hinge_2')

def expected_names():
    return {role+'_'+side for side in ('l','r') for role in ROLES if not role.startswith('cosmetic_hinge')}|{'cosmetic_hinge_'+side+'_'+str(i) for side in ('l','r') for i in (1,2)}

def relations():
    rows=[]
    for side,sign in (('l',-1),('r',1)):
        rows.append(('outer_post_'+side,'footing_'+side,2,-1))
        for i in (1,2):
            hinge='cosmetic_hinge_'+side+'_'+str(i)
            rows.extend(((hinge,'outer_post_'+side,0,sign),(hinge,'outer_stile_'+side,0,-sign)))
        for role in ('bottom_frame','top_frame','rail_1','rail_2','rail_3'):
            rows.extend(((role+'_'+side,'inner_stile_'+side,0,-sign),(role+'_'+side,'outer_stile_'+side,0,sign)))
    return rows

def patch_area(diagonal,rail,sat):
    if not len(diagonal) or not len(rail):return 0.
    _,nd,_=sat.data(diagonal);_,nr,_=sat.data(rail)
    aa=[t for t,n in zip(diagonal,nd) if n[1]<-1+1e-6 and np.max(abs(t[:,1]-.05))<EPS]
    bb=[t for t,n in zip(rail,nr) if n[1]>1-1e-6 and np.max(abs(t[:,1]-.05))<EPS]
    return sum(sat.intersection_area(a[:,[0,2]],b[:,[0,2]]) for a in aa for b in bb)

def nominal_diagonal_band_area(index,sat):
    # Contract independent of candidate: parallelogram face clipped by declared
    # full rail band. Both leaves are mirrored copies with the same patch area.
    d=np.array([[.125,.33],[.125,.44],[1.35,1.30],[1.35,1.19]])
    lo,hi=((.48,.56),(.76,.84),(1.04,1.12))[index-1]
    r=np.array([[.125,lo],[1.35,lo],[1.35,hi],[.125,hi]])
    return sum(sat.intersection_area(d[list(a)],r[list(b)]) for a in ((0,1,2),(0,2,3)) for b in ((0,1,2),(0,2,3)))

def ray_hits_y(faces,x,z):
    return g.heights(faces[:,:,[0,2,1]],x,z)

def inspect(nodes):
    sat=common.helper();by=dict(nodes);errors=[]
    if len(nodes)!=24 or set(by)!=expected_names():
        return {'passed':False,'errors':['Wrong exact named assembly inventory'],'interfaces':[],'diagonal_interfaces':[],'ground':[],'gaps':[]}
    shells=[]
    for name,faces in nodes:
        bad,volume=common.shell(faces)
        sat.data(faces)
        shells.append({'node':name,'bad_edges':bad,'volume':volume})
        if bad or volume<=1e-9:errors.append('Invalid oriented shell '+name)
    pairwise=sat.inspect(nodes)
    if not pairwise['passed']:errors.append('Positive volume or same-facing exterior overlap')
    interfaces=[]
    for a,b,axis,sign in relations():
        proof=planar.coverage(by[a],by[b],axis,sign,sat)
        interfaces.append(dict(node=a,support=b,**proof))
        if not proof['passed']:errors.append('Incomplete interface '+a+' -> '+b)
    diagonals=[]
    for side in ('l','r'):
        for i in (1,2,3):
            d='rear_diagonal_'+side;r='rail_'+str(i)+'_'+side
            area=patch_area(by[d],by[r],sat);required=nominal_diagonal_band_area(i,sat)
            tolerance=1e-5 # declared fixed band perimeter is under 1 m; conservative 1 m*EPS
            passed=area>1e-8 and abs(area-required)<=tolerance
            diagonals.append({'node':d,'support':r,'required_area_m2':required,'area_m2':area,'tolerance_m2':tolerance,'passed':passed})
            if not passed:errors.append('Rear diagonal patch lost '+d+' -> '+r)
    ground=[]
    for side in ('l','r'):
        f=by['footing_'+side];lo=f.min(axis=(0,1));hi=f.max(axis=(0,1))
        for x in (lo[0],hi[0]):
            for y in (lo[1],hi[1]):
                h=g.heights(f,x,y);z=float(min(h)) if len(h) else None
                ground.append({'node':'footing_'+side,'z':z})
                if z is None or abs(z)>EPS:errors.append('Footing not on ground')
    allfaces=np.concatenate([f for _,f in nodes]);gaps=[]
    # Full central separation, the ground clearance, and open portions of all
    # four rail bays (avoid the actual rear diagonal rather than ignoring it).
    points=[(0.,z) for z in np.linspace(.25,1.4,7)]
    points += [(x,.12) for x in np.linspace(-1.4,1.4,9)]
    for sign in (-1,1):
        for z in (.40,.65,.94,1.22):
            points.append((sign*(1.15 if z<.8 else .30),z))
    for x,z in points:
        hits=ray_hits_y(allfaces,float(x),float(z));clear=not any(-.15<y<.15 for y in hits)
        gaps.append({'x':float(x),'z':float(z),'passed':clear})
        if not clear:errors.append('Promised open gap blocked')
    positives=[]
    for side,sign in (('l',-1),('r',1)):
        for i,z in ((1,.52),(2,.80),(3,1.08)):
            hits=ray_hits_y(allfaces,sign*.75,z);good=any(abs(y+.05)<EPS for y in hits) and any(abs(y-.05)<EPS for y in hits)
            positives.append({'node':'rail_'+str(i)+'_'+side,'passed':good})
            if not good:errors.append('Infill rail missing at declared band')
    return {'passed':not errors,'errors':errors,'shells':shells,'interfaces':interfaces,'diagonal_interfaces':diagonals,'ground':ground,'gaps':gaps,'positive_rail_hits':positives,'pairwise':pairwise,'tolerance_m':EPS,'limitations':['Diagonal bears at three rear-face rail patches, endpoints alone are not full-width structural joints.','Hinge blocks are static geometric connectors with both terminal interfaces; no mechanism/load/containment certification.','Finite gap sampling, convex external-pair checks; not physics, engine import or human aesthetic acceptance.']}

def controls(nodes):
    sat=common.helper();by=dict(nodes);empty=np.empty((0,3,3));rows=[]
    for a,b,axis,sign in relations():
        delta=np.zeros(3);delta[axis]=sign*.002;lateral=np.zeros(3);lateral[(axis+1)%3]=4
        rows.append({'node':a,'support':b,'removed':not planar.coverage(by[a],empty,axis,sign,sat)['passed'],'separated':not planar.coverage(by[a]+delta,by[b],axis,sign,sat)['passed'],'penetrated':not planar.coverage(by[a]-delta,by[b],axis,sign,sat)['passed'],'lateral_loss':not planar.coverage(by[a]+lateral,by[b],axis,sign,sat)['passed']})
    diag=[]
    for side in ('l','r'):
        d=by['rear_diagonal_'+side]
        for i in (1,2,3):
            r=by['rail_'+str(i)+'_'+side]
            diag.append({'side':side,'rail':i,'removed':patch_area(d,empty,sat)==0,'separated':patch_area(d+[0,.002,0],r,sat)==0,'penetrated':patch_area(d-[0,.002,0],r,sat)==0,'lateral_loss':patch_area(d+[3,0,0],r,sat)==0})
    duplicate=sat.inspect(nodes+[('synthetic_duplicate',nodes[0][1].copy())])
    global_controls={'raised_all':not inspect([(n,f+[0,0,.02]) for n,f in nodes])['passed'],'buried_all':not inspect([(n,f-[0,0,.02]) for n,f in nodes])['passed'],'removed_post_l':not inspect([(n,f) for n,f in nodes if n!='outer_post_l'])['passed'],'duplicate':not duplicate['passed'] and bool(duplicate['same_facing_coplanar_overlaps']),'synthetic_convex_controls':sat.controls()==8}
    return {'passed':all(all(row[k] for k in ('removed','separated','penetrated','lateral_loss')) for row in rows+diag) and all(global_controls.values()),'flat_interfaces':rows,'diagonal_interfaces':diag,'global':global_controls}

def main():
    path=Path(sys.argv[1]);nodes=g.collect(path);r=inspect(nodes);r['sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
    r['negative_controls']=controls(nodes)
    r['passed']=r['passed'] and r['negative_controls']['passed']
    print(json.dumps(r,allow_nan=False,default=lambda value:value.item() if isinstance(value,np.generic) else (_ for _ in ()).throw(TypeError(type(value).__name__))))
    return 0 if r['passed'] else 1

if __name__=='__main__':sys.exit(main())
